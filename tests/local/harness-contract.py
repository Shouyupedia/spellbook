#!/usr/bin/env python3
"""Checks what the skills rely on against the tools installed on this machine.

Run it after upgrading hc or a harness CLI. Every option in the launch commands
of both skills' references/herdr.md must appear in that tool's --help, the hc
subcommands and options the skills use must exist, and `hc get --json` must
still report the fields hc-wait.py reads. A terminal that runs `sleep` reports
no status, so the fields inside `status` are checked in `hc schema`. A tool that is not installed is
skipped. The field check starts one hc terminal that runs `sleep`, and removes
it again.

This is not one of the checks in AGENTS.md and does not run in CI: it needs the
tools, and it starts a terminal on the hc core.

Usage: python3 tests/local/harness-contract.py
  MAGPIE=<path>  the Magpie executable, to check the `magpie agy run` command too
Prints one ok, skip or FAIL line per check, and exits 1 if any check failed.
"""
import json
import os
import re
import shlex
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


def launch_commands(path):
    """Return the `hc run` commands of a herdr.md, with continuation lines joined."""
    commands = []
    for block in re.findall(r"^ *```sh\n(.*?)^ *```", path.read_text(encoding="utf-8"), re.S | re.M):
        joined = re.sub(r"\\\n\s*", " ", block)
        commands += [line.strip() for line in joined.splitlines() if line.strip().startswith("hc run ")]
    return commands


def options(words):
    return [word for word in words if re.fullmatch(r"--?[A-Za-z][A-Za-z-]*", word)]


def split_command(command):
    """Return the hc options, the program and the program's options of one launch command."""
    hc_part, _, rest = command.partition(" -- ")
    words = shlex.split(rest)
    while words and (words[0] == "env" or "=" in words[0]):
        words.pop(0)
    return options(shlex.split(hc_part)), words[0], options(words[1:])


def check_launch_commands():
    used = {}
    for skill in ("multi-agent-cowork", "multi-model-review"):
        commands = launch_commands(SKILLS / skill / "references" / "herdr.md")
        check(f"{skill}: herdr.md holds launch commands", len(commands) >= 5)
        for command in commands:
            hc_options, program, program_options = split_command(command)
            used.setdefault("hc run", set()).update(hc_options)
            used.setdefault(program, set()).update(program_options)
    for program, wanted in sorted(used.items()):
        argv = program.split()
        if program == "$magpie":
            argv = [os.environ["MAGPIE"], "agy", "run"] if os.environ.get("MAGPIE") else None
            program = "magpie agy run"
        if argv is None or shutil.which(argv[0]) is None:
            report("skip", f"{program}: not installed" if argv else f"{program}: set MAGPIE to check it")
            continue
        text = help_text(argv)
        check(f"{program}: --help runs", text is not None)
        for option in sorted(wanted):
            check(f"{program}: has {option}", text is not None and has_option(text, option))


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
