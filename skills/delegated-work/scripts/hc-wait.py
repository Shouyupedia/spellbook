#!/usr/bin/env python3
"""Wait until an hc worker finishes its next turn, or needs a person.

Usage: hc-wait.py <name> <after-turn>
  <after-turn>  the turn the worker was on before this wait: 0 right after
                launch, otherwise the turn the previous wait printed.

hc's own `hc wait` returns at once while an agent sits idle before it starts
its task, and agents count a new turn each time they stop working. This
script keeps waiting until the turn counter passes <after-turn>.

Prints one JSON line with the worker's state, status, question and turn.
Exit codes:
  0  the turn finished: read the report
  2  blocked: a question for a person is on its screen (see "msg")
  3  error, or the program exited
  4  still working after about nine minutes: run this again
  5  no status for 90 seconds in a row and no new turn: read its screen,
     usually a startup question such as Codex's folder trust
"""
import json
import subprocess
import sys
import time

# Stays under a ten-minute tool-call limit.
LIMIT_S = 540
# Codex reports no status while it shows its folder-trust question.
SILENT_LIMIT_S = 90
# A turn has not started yet, so `hc wait` would return at once.
PAUSE_S = 2


def get(name):
    result = subprocess.run(["hc", "get", name, "--json"], capture_output=True, text=True)
    if result.returncode != 0:
        return None
    return json.loads(result.stdout)


def finish(code, name, info, started):
    status = (info or {}).get("status") or {}
    print(json.dumps({
        "name": name,
        "state": (info or {}).get("state", "gone"),
        "status": status.get("state"),
        "msg": status.get("msg"),
        "turn": (info or {}).get("turn"),
        "waited_s": round(time.monotonic() - started),
    }))
    return code


def main():
    usage = "usage: hc-wait.py <name> <after-turn>"
    if len(sys.argv) != 3:
        print(usage, file=sys.stderr)
        return 64
    try:
        after = int(sys.argv[2])
    except ValueError:
        print(usage, file=sys.stderr)
        return 64
    if after < 0:
        print(usage, file=sys.stderr)
        return 64
    name = sys.argv[1]
    started = time.monotonic()
    # When the worker last started showing no status; None while it shows one.
    silent_since = None
    while True:
        info = get(name)
        if info is None or info.get("state") == "finished":
            return finish(3, name, info, started)
        status = (info.get("status") or {}).get("state")
        turn = info.get("turn", 0)
        if status == "blocked":
            return finish(2, name, info, started)
        if status == "error":
            return finish(3, name, info, started)
        if status in ("done", "idle") and turn > after:
            return finish(0, name, info, started)
        now = time.monotonic()
        left = LIMIT_S - (now - started)
        if left <= 0:
            return finish(4, name, info, started)
        if status is None:
            if silent_since is None:
                silent_since = now
            if turn <= after and now - silent_since >= SILENT_LIMIT_S:
                return finish(5, name, info, started)
        else:
            silent_since = None
        if status in ("done", "idle"):
            time.sleep(PAUSE_S)
            continue
        if status == "working":
            timeout = left
        elif status is None:
            timeout = min(left, SILENT_LIMIT_S - (now - silent_since))
        else:
            timeout = min(left, SILENT_LIMIT_S)
        subprocess.run(["hc", "wait", name, "--timeout", str(max(1, int(timeout)))],
                       capture_output=True)


if __name__ == "__main__":
    sys.exit(main())
