#!/usr/bin/env python3
"""Checks what the skills rely on against the tools installed on this machine.

Run it after upgrading hc or a harness CLI. Every option in the commands that
the skills' scripts/launch.py builds must appear in that tool's --help, the hc
subcommands and options the skills use must exist, and `hc get --json` must
still report the fields hc-wait.py reads. A terminal that runs `sleep` reports
no status, so the fields inside `status` are checked in `hc schema`. A tool that is not installed is
skipped. The field check starts one hc terminal that runs `sleep`, and removes
it again.

This is not one of the checks in AGENTS.md and does not run in CI: it needs the
tools, and it starts a terminal on the hc core.

Usage: python3 tests/local/harness-contract.py
Prints one ok, skip or FAIL line per check, and exits 1 if any check failed.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"
# hc options that the skills and hc-wait.py use outside the launch commands.
HC_OPTIONS = {"get": ["--json"], "wait": ["--timeout"], "read": ["--lines"], "send": [], "keys": [], "kill": [],
              "rm": [], "ls": [], "attach": []}

failed = False


def report(word, name):
    global failed
    print(f"{word:<4} {name}")
    failed = failed or word == "FAIL"


def check(name, passed):
    report("ok" if passed else "FAIL", name)


def help_text(argv):
    """Return what `argv --help` prints, or None when it does not run."""
    try:
        result = subprocess.run([*argv, "--help"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout + result.stderr if result.returncode == 0 else None


def has_option(text, option):
    return re.search(rf"(?<![\w-]){re.escape(option)}(?![\w-])", text) is not None


def load_script(name):
    """Return one of the skills' scripts as a module; both skills hold the same file."""
    spec = importlib.util.spec_from_file_location(name, SKILLS / "multi-agent-cowork" / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def options(words):
    return [word for word in words if re.fullmatch(r"--?[A-Za-z][A-Za-z-]*", word)]


def check_launch_commands():
    launch = load_script("launch")
    exchange = Path("/exchange/run.x")
    magpie = shutil.which("magpie") or load_script("harnesses").MAGPIE_APP
    hc_command = launch.hc_command("reviewer", "name", exchange, Path("/root"), [])
    checks = [("hc run", ["hc", "run"], hc_command[:hc_command.index("--")])]
    for program in ("agy", "claude", "codex", "pi"):
        checks.append((program, [program], launch.agent_command(program, "model", "high", exchange, "task")))
    checks.append(("magpie agy run", [magpie, "agy", "run"],
                   launch.agent_command("agy", "model", "high", exchange, "task", magpie)))
    for name, argv, command in checks:
        # Magpie runs agy, so its command needs both.
        needed = [magpie, "agy"] if argv[0] == magpie else [argv[0]]
        if not all(shutil.which(program) for program in needed):
            report("skip", f"{name}: not installed")
            continue
        text = help_text(argv)
        check(f"{name}: --help runs", text is not None)
        for option in sorted(set(options(command))):
            check(f"{name}: has {option}", text is not None and has_option(text, option))


def check_schema():
    """Check in hc's API schema the fields that hc-wait.py reads from `hc get --json`."""
    result = subprocess.run(["hc", "schema"], capture_output=True, text=True)
    try:
        schemas = json.loads(result.stdout)["components"]["schemas"]
        terminal = schemas["Terminal"]["properties"]
        status = schemas["Status"]["properties"]
    except (ValueError, KeyError, TypeError):
        check("hc schema: describes Terminal and Status", False)
        return
    for field in ("state", "status", "turn"):
        check(f"hc schema: a terminal has {field}", field in terminal)
    check("hc schema: a terminal's status is a Status or null",
          "#/components/schemas/Status" in json.dumps(terminal.get("status")))
    for field in ("state", "msg"):
        check(f"hc schema: a status has {field}", field in status)
    described = status.get("state", {}).get("description", "")
    for word in ("idle", "working", "done", "blocked", "error"):
        check(f"hc schema: a status state can be {word}", has_option(described, word))


def check_hc():
    if shutil.which("hc") is None:
        report("skip", "hc: not installed")
        return
    check_schema()
    for command, wanted in HC_OPTIONS.items():
        text = help_text(["hc", command])
        check(f"hc {command}: exists", text is not None)
        for option in wanted:
            check(f"hc {command}: has {option}", text is not None and has_option(text, option))

    name = f"contract-{os.getpid()}"
    started = subprocess.run(["hc", "run", "--bg", "--no-notify", "--no-parent", "--name", name, "--", "sleep", "30"],
                             capture_output=True, text=True)
    check("hc run: starts a terminal", started.returncode == 0)
    if started.returncode != 0:
        return
    try:
        got = subprocess.run(["hc", "get", name, "--json"], capture_output=True, text=True)
        try:
            info = json.loads(got.stdout)
        except ValueError:
            info = None
        check("hc get --json: prints a JSON object", isinstance(info, dict))
        info = info if isinstance(info, dict) else {}
        for field in ("state", "status", "turn"):
            check(f"hc get --json: reports {field}", field in info)
        check("hc get --json: a running terminal is live", info.get("state") == "live")
        check("hc get --json: turn is a number", isinstance(info.get("turn"), int))
        check("hc get --json: status is an object or null", isinstance(info.get("status"), (dict, type(None))))
    finally:
        subprocess.run(["hc", "kill", name], capture_output=True)
        removed = subprocess.run(["hc", "rm", name], capture_output=True)
    check("hc kill and hc rm: remove the terminal", removed.returncode == 0)
    gone = subprocess.run(["hc", "get", name, "--json"], capture_output=True)
    check("hc get: fails for a removed terminal", gone.returncode != 0)


def main():
    check_launch_commands()
    check_hc()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
