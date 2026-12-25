#!/usr/bin/env python3
"""Launch one worker or reviewer in its own hc terminal, with its task as the first message.

Usage: launch.py <worker|reviewer> --name <name> --dir <dir> --root <root>
                 --harness <agy|claude|codex|pi> --model <model> --effort <effort>
                 [--dangerously-skip-permissions]

  --name     the terminal's name, unique among live terminals
  --dir      the run's exchange directory; its last path component is the run label
  --root     the working tree the agent starts in
  --harness, --model, --effort
             what the user chose, with the model ID as the harness list shows it
  --dangerously-skip-permissions
             required for agy, and only agy takes it: agy then approves every tool
             request itself, and the caller's own permission rules see that here

A worker is told to do the task in <dir>/<name>.prompt.md. A reviewer is told to
do the review in <dir>/brief.md and to write <dir>/<name>.r1.md, and it runs with
MMR_ROLE=reviewer. The file to read must exist before the launch.

Each harness starts with the launch policy that references/settings.md gives for
it. For agy, the saved harness list decides how the model starts: a model under
`agy` is built in, and a model under `magpie` runs through the Magpie executable,
with an effort that the list shows for it.

Prints what `hc run` prints. Exit codes:
  0   the terminal started; the agent can still fail, which hc-wait.py reports
  1   nothing was launched, and this script or hc printed the reason
  2   wrong arguments
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

# Where harnesses.py saves the harness list.
SAVED = Path.home() / ".cache" / "multi-model-review" / "harnesses.json"


def magpie_for(model, effort):
    """Return the Magpie executable when agy runs this model through Magpie, or None for a built-in model."""
    try:
        tools = json.loads(SAVED.read_text(encoding="utf-8"))["tools"]
        if model in tools.get("agy", {}).get("models", {}):
            return None
        models = tools.get("magpie", {}).get("models", {})
        if model in models and effort in models[model]:
            return tools["magpie"]["path"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise SystemExit(f"cannot read the harness list {SAVED}: {error!r}. Run harnesses.py refresh")
    # agy can silently select a built-in model when it does not know the full ID, effort included.
    if model in models:
        raise SystemExit(f"the harness list shows no effort {effort} for the Magpie model {model}. "
                         "Run harnesses.py refresh")
    raise SystemExit(f"the harness list has no agy or Magpie model {model}. Run harnesses.py refresh")


def agent_command(harness, model, effort, exchange, task, magpie=None):
    """Return the command that starts the harness interactively with the task as its first message."""
    if harness == "agy":
        if magpie:
            start = [magpie, "agy", "run", "--model", f"magpie/{model}:{effort}"]
        else:
            start = ["agy", "--model", model, "--effort", effort]
        # The parent directory is the same in every run, unlike the exchange directory.
        return [*start, "--dangerously-skip-permissions", "--add-dir", str(exchange.parent), "-i", task]
    if harness == "claude":
        # `--` ends the --add-dir list before the first message.
        return ["claude", "--model", model, "--effort", effort, "--permission-mode", "auto",
                "--add-dir", str(exchange), "--", task]
    if harness == "codex":
        return ["codex", "--no-daemon", "--model", model, "-c", f"model_reasoning_effort={effort}",
                "--approve-for-me", "--add-dir", str(exchange), task]
    return ["pi", "--model", model, "--thinking", effort, task]


def hc_command(role, name, exchange, root, command):
    """Return the `hc run` command that starts the agent's command in its own terminal."""
    # An hc terminal gets the environment the hc core captured when it started,
    # which can lack tools from the caller's shell setup.
    env = ["env", f"PATH={os.environ['PATH']}"]
    if role == "reviewer":
        env.append("MMR_ROLE=reviewer")
    return ["hc", "run", "--bg", "--no-notify", "--name", name, "--label", f"run={exchange.name}",
            "--cwd", str(root), "--", *env, *command]


def main():
    # A shortened option would slip past a permission rule that matches the full one.
    parser = argparse.ArgumentParser(description="Launch one worker or reviewer in its own hc terminal.",
                                     allow_abbrev=False)
    parser.add_argument("role", choices=("worker", "reviewer"))
    parser.add_argument("--name", required=True)
    parser.add_argument("--dir", required=True, type=Path)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--harness", required=True, choices=("agy", "claude", "codex", "pi"))
    parser.add_argument("--model", required=True)
    parser.add_argument("--effort", required=True)
    parser.add_argument("--dangerously-skip-permissions", action="store_true")
    args = parser.parse_args()
    if args.dangerously_skip_permissions != (args.harness == "agy"):
        parser.error("--dangerously-skip-permissions is required for agy, and only agy takes it")

    exchange, root = args.dir.absolute(), args.root.absolute()
    if args.role == "worker":
        brief = exchange / f"{args.name}.prompt.md"
        task = f"Read {brief} and do the task in it."
    else:
        brief = exchange / "brief.md"
        task = (f"Read {brief} and do the review in it. You are reviewer {args.name}; "
                f"write your report to {exchange / args.name}.r1.md.")
    if not brief.is_file():
        raise SystemExit(f"write {brief} before the launch")

    magpie = magpie_for(args.model, args.effort) if args.harness == "agy" else None
    command = agent_command(args.harness, args.model, args.effort, exchange, task, magpie)
    try:
        launched = subprocess.run(hc_command(args.role, args.name, exchange, root, command))
    except OSError as error:
        raise SystemExit(f"cannot run hc: {error}")
    # hc has more exit codes, such as 6 for a bad name. Each one but 0 means it started nothing.
    return 0 if launched.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
