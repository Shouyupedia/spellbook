#!/usr/bin/env python3
"""Print the harness list: each installed harness and the models it serves.

Usage: harnesses.py [refresh]

The first run asks every installed tool for its models and saves the answers to
~/.cache/multi-model-review/harnesses.json, one file that multi-agent-cowork
and multi-model-review share. Every later run prints the saved list and starts
no tool, so the list can be out of date. `refresh` asks the tools again and
replaces the saved list: run it only after a selection failed, because the list
lacks it or because a launch with it failed.

The models come from:
  agy     `agy models`: each name, without its effort suffix
  magpie  `magpie agy run models`, when agy is installed: each `magpie/<model>`
          entry, as `<model>`. agy runs these through the Magpie executable
  codex   `codex debug models`: each slug
  pi      `pi --list-models`: each `provider/id`
  claude  nothing: Claude Code has no command that lists its models

Prints when the list was fetched and where it is saved, then for each tool its
executable and one line per model: the ID, then the efforts the tool lists for
that model, when it lists any. A tool that gave no models shows the reason in
their place.

Exit codes:
  0   printed the list
  1   no list, with the reason on stderr: none of agy, claude, codex and pi is
      installed, or the list cannot be saved
  64  wrong arguments
"""
import json
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SAVED = Path.home() / ".cache" / "multi-model-review" / "harnesses.json"
HARNESSES = ("agy", "claude", "codex", "pi")
# Where Magpie installs its executable on macOS, for when it is not on PATH.
MAGPIE_APP = "/Applications/magpie.app/Contents/MacOS/magpie"
# A listing command that takes longer has hung, for example on a network
# request. The commands run at the same time, so a fetch takes no longer.
TIMEOUT_S = 60
# `agy models` lists a model once per effort, as `<name>-<effort>`. These are
# the efforts that `agy --effort` takes.
AGY_EFFORT = re.compile(r"-(none|low|medium|high|xhigh|max)$")


def entries(text):
    """Return the first column of the `<entry>\\t<label>` lines that agy prints."""
    return [line.split("\t")[0].strip() for line in text.splitlines() if "\t" in line]


def agy_models(text):
    models = {}
    for entry in entries(text):
        match = AGY_EFFORT.search(entry)
        if match:
            models.setdefault(entry[:match.start()], []).append(match.group(1))
        else:
            models.setdefault(entry, [])
    return models


def magpie_models(text):
    """Magpie lists each of its models as `magpie/<model>`, and again as `magpie/<model>:<effort>` per effort."""
    listed = {entry[len("magpie/"):] for entry in entries(text) if entry.startswith("magpie/")}
    models = {}
    for entry in sorted(listed):
        name, colon, effort = entry.rpartition(":")
        if colon and name in listed:
            models.setdefault(name, []).append(effort)
        else:
            models.setdefault(entry, [])
    return models


def codex_models(text):
    return {model["slug"]: [level["effort"] for level in model["supported_reasoning_levels"]]
            for model in json.loads(text)["models"]}


def pi_models(text):
    """Pi prints a table: a header row, then one row per model that starts with its provider and its ID."""
    rows = [line.split() for line in text.splitlines() if line.strip()]
    if not rows or rows[0][:2] != ["provider", "model"]:
        raise ValueError("not the table of models")
    return {f"{row[0]}/{row[1]}": [] for row in rows[1:] if len(row) >= 2}


# For each tool that lists its models: the arguments that make it do so, and
# the function that reads the models and their efforts from what it prints.
LISTINGS = {
    "agy": (["models"], agy_models),
    "magpie": (["agy", "run", "models"], magpie_models),
    "codex": (["debug", "models"], codex_models),
    "pi": (["--list-models"], pi_models),
}


def listed_models(name, path):
    """Return {"models": ...} as the tool lists them, or {"error": why} when it gave none."""
    arguments, read = LISTINGS[name]
    try:
        result = subprocess.run([path, *arguments], capture_output=True, encoding="utf-8", errors="replace",
                                stdin=subprocess.DEVNULL, timeout=TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return {"error": f"no answer in {TIMEOUT_S} seconds"}
    except OSError as error:
        return {"error": str(error)}
    if result.returncode != 0:
        said = result.stderr.strip().splitlines()
        return {"error": said[-1][:200] if said else f"exit code {result.returncode}"}
    try:
        models = read(result.stdout)
    except (ValueError, KeyError, TypeError):
        models = {}
    return {"models": models} if models else {"error": "its output names no model"}


def fetch():
    """Ask every installed tool for its models. Return the harness list, or None when no harness is installed."""
    paths = {name: shutil.which(name) for name in HARNESSES}
    if paths["agy"]:
        paths["magpie"] = shutil.which("magpie") or shutil.which(MAGPIE_APP)
    paths = {name: paths[name] for name in ("agy", "magpie", "claude", "codex", "pi") if paths.get(name)}
    if not paths:
        return None
    listing = [name for name in paths if name in LISTINGS]
    with ThreadPoolExecutor() as pool:
        answers = dict(zip(listing, pool.map(lambda name: listed_models(name, paths[name]), listing)))
    return {
        "fetched": time.strftime("%Y-%m-%d %H:%M"),
        "tools": {name: {"path": path, **answers.get(name, {})} for name, path in paths.items()},
    }


def render(harnesses):
    """Return the harness list as the text this script prints."""
    lines = [f"Harness list fetched {harnesses['fetched']}, saved in {SAVED}"]
    for name, tool in harnesses["tools"].items():
        lines += ["", f"{name}: {tool['path']}"]
        if "models" in tool:
            lines += [f"  {model}: {' '.join(efforts)}" if efforts else f"  {model}"
                      for model, efforts in tool["models"].items()]
        else:
            lines.append(f"  no model list: {tool.get('error', 'the tool has no command that prints one')}")
    return "\n".join(lines)


def saved_text():
    """Return the saved harness list as text, or None when no list that this script can print is saved."""
    try:
        return render(json.loads(SAVED.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def main():
    arguments = sys.argv[1:]
    if arguments not in ([], ["refresh"]):
        print("usage: harnesses.py [refresh]", file=sys.stderr)
        return 64
    text = None if arguments else saved_text()
    if text is None:
        harnesses = fetch()
        if harnesses is None:
            print("no harness is installed: install agy, claude, codex or pi", file=sys.stderr)
            return 1
        try:
            SAVED.parent.mkdir(parents=True, exist_ok=True)
            SAVED.write_text(json.dumps(harnesses, indent=1) + "\n", encoding="utf-8")
        except OSError as error:
            print(f"cannot save the harness list: {error}", file=sys.stderr)
            return 1
        text = render(harnesses)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
