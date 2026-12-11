#!/usr/bin/env python3
"""Print the harness, model and effort of the agent session that runs this script.

Usage: python3 session-model.py

Run it from the main agent's own shell. It prints one JSON line such as
{"harness": "pi", "model": "<provider>/<id>", "effort": "high"}, with the model
ID and effort as that harness's own command line takes them:
  pi      PI_PROVIDER, PI_MODEL and PI_REASONING_LEVEL, which Pi sets for each command
  claude  requestedModel and effort of the last model reply in the session
          transcript named by CLAUDE_CODE_SESSION_ID; replies Claude Code writes
          itself (model "<synthetic>") and subagent replies are skipped
  codex   model and effort of the last turn_context in the rollout file named
          by CODEX_THREAD_ID

Exits 1 with the reason on stderr when it finds no known harness, finds the
marks of more than one (an agent started from another agent's shell inherits
the outer one's variables), or cannot read the model or effort, including
when the last reply or turn lacks either one.
"""
import glob
import json
import os
import sys


def last_match(path, keep):
    """Return keep() of the last JSON line of a JSONL file it does not return None for."""
    found = None
    with open(path, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict):
                value = keep(entry)
                if value is not None:
                    found = value
    return found


def pi():
    provider, model = os.environ.get("PI_PROVIDER"), os.environ.get("PI_MODEL")
    if not provider or not model:
        return None, None
    return f"{provider}/{model}", os.environ.get("PI_REASONING_LEVEL")


def claude():
    session = os.environ["CLAUDE_CODE_SESSION_ID"]
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    paths = glob.glob(os.path.join(home, "projects", "*", f"{session}.jsonl"))
    if not paths:
        sys.exit(f"no Claude Code transcript for session {session} under {home}/projects")

    def reply(entry):
        if entry.get("type") != "assistant" or entry.get("isSidechain"):
            return None
        message = entry.get("message")
        if isinstance(message, dict) and message.get("model") == "<synthetic>":
            return None
        return entry.get("requestedModel"), entry.get("effort")

    return last_match(max(paths, key=os.path.getmtime), reply) or (None, None)


def codex():
    thread = os.environ["CODEX_THREAD_ID"]
    home = os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex")
    paths = glob.glob(os.path.join(home, "sessions", "**", f"rollout-*{thread}.jsonl"), recursive=True)
    if not paths:
        sys.exit(f"no Codex rollout file for thread {thread} under {home}/sessions")

    def turn(entry):
        if entry.get("type") != "turn_context":
            return None
        payload = entry.get("payload")
        if not isinstance(payload, dict):
            return None, None
        return payload.get("model"), payload.get("effort")

    return last_match(max(paths, key=os.path.getmtime), turn) or (None, None)


HARNESSES = {
    "pi": ("PI_PROVIDER", pi),
    "claude": ("CLAUDE_CODE_SESSION_ID", claude),
    "codex": ("CODEX_THREAD_ID", codex),
}


def main():
    present = [name for name, (mark, _) in HARNESSES.items() if os.environ.get(mark)]
    if not present:
        sys.exit("no known harness: run this from the shell of Pi, Claude Code or Codex")
    if len(present) > 1:
        sys.exit(f"marks of several harnesses ({', '.join(present)}): cannot tell which one runs this")
    harness = present[0]
    try:
        model, effort = HARNESSES[harness][1]()
    except OSError as error:
        sys.exit(f"{harness}: cannot read the session record: {error}")
    if not model or not effort:
        sys.exit(f"{harness}: could not read the model and effort of this session")
    print(json.dumps({"harness": harness, "model": model, "effort": effort}))


if __name__ == "__main__":
    main()
