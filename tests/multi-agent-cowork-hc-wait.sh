#!/usr/bin/env bash
# Regression test for multi-agent-cowork's hc-wait.py. A fake `hc` on PATH
# replays a scenario: each `hc get` prints the next JSON line of the scenario
# file (the last line repeats once the file runs out), a line "gone" makes
# `hc get` fail as it does for a missing terminal, and `hc wait` returns at once.
# Time is faked: the script runs with time.monotonic and time.sleep reading and
# advancing a clock file, and each `hc wait` advances it by its timeout, capped
# at 30 seconds.
#
# Usage: bash tests/multi-agent-cowork-hc-wait.sh
# Prints one ok or FAIL line per check, and exits 1 if any check failed.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
script="$here/../skills/multi-agent-cowork/scripts/hc-wait.py"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
failed=0

# check <name> <actual> <expected>
check() {
  if [ "$2" = "$3" ]; then
    echo "ok   $1"
  else
    echo "FAIL $1: expected [$3], got [$2]"
    failed=1
  fi
}

mkdir "$tmp/bin"
cat > "$tmp/bin/hc" <<'EOF'
#!/usr/bin/env bash
# Fake hc: replays $HC_SCENARIO, keeping the number of `hc get` calls in
# $HC_SCENARIO.calls and the fake clock in $HC_SCENARIO.clock.
set -u
case "$1" in
  get)
    calls=$(cat "$HC_SCENARIO.calls" 2>/dev/null || echo 0)
    echo $((calls + 1)) > "$HC_SCENARIO.calls"
    total=$(wc -l < "$HC_SCENARIO")
    line_no=$((calls + 1 > total ? total : calls + 1))
    line=$(sed -n "${line_no}p" "$HC_SCENARIO")
    if [ "$line" = gone ]; then
      echo "no such terminal: $2" >&2
      exit 1
    fi
    echo "$line"
    ;;
  wait)
    # Called as: hc wait <name> --timeout <seconds>
    clock=$(cat "$HC_SCENARIO.clock" 2>/dev/null || echo 0)
    awk -v c="$clock" -v t="$4" 'BEGIN { print c + (t < 30 ? t : 30) }' > "$HC_SCENARIO.clock"
    ;;
  *)
    echo "fake hc: unexpected command $1" >&2
    exit 2
    ;;
esac
EOF
chmod +x "$tmp/bin/hc"

cat > "$tmp/fake-clock.py" <<'PY'
# Runs the script in argv[1] with its clock read from $HC_SCENARIO.clock.
import os
import runpy
import sys
import time

clock = os.environ["HC_SCENARIO"] + ".clock"


def now():
    try:
        with open(clock) as f:
            return float(f.read())
    except FileNotFoundError:
        return 0.0


def sleep(seconds):
    later = now() + seconds
    with open(clock, "w") as f:
        f.write(str(later))


time.monotonic = now
time.sleep = sleep
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
PY

# run_case <case> <after-turn> <scenario lines...>: runs hc-wait.py against the
# scenario and leaves its exit code in $code and its output in $out.
run_case() {
  local scenario="$tmp/$1.jsonl" after="$2"
  shift 2
  printf '%s\n' "$@" > "$scenario"
  out=$(HC_SCENARIO="$scenario" PATH="$tmp/bin:$PATH" timeout 20 \
    python3 -I "$tmp/fake-clock.py" "$script" worker "$after" 2>/dev/null)
  code=$?
}

# field <key>: one field of the JSON line in $out.
field() {
  printf '%s' "$out" | python3 -I -c 'import json, sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1"
}

run_case first-turn 0 \
  '{"state":"live","status":{"app":"pi","state":"idle"},"turn":0}' \
  '{"state":"live","status":{"app":"pi","state":"working"},"turn":0}' \
  '{"state":"live","status":{"app":"pi","state":"done"},"turn":1}'
check "first turn: exit code" "$code" 0
check "first turn: printed turn" "$(field turn)" 1

run_case fix-round 1 \
  '{"state":"live","status":{"app":"pi","state":"done"},"turn":1}' \
  '{"state":"live","status":{"app":"pi","state":"working"},"turn":1}' \
  '{"state":"live","status":{"app":"pi","state":"done"},"turn":2}'
check "fix round: exit code" "$code" 0
check "fix round: printed turn" "$(field turn)" 2

run_case blocked 0 \
  '{"state":"live","status":{"app":"pi","state":"blocked","msg":"Allow edit of main.py?"},"turn":0}'
check "blocked: exit code" "$code" 2
check "blocked: printed msg" "$(field msg)" "Allow edit of main.py?"

run_case error 0 \
  '{"state":"live","status":{"app":"pi","state":"error"},"turn":0}'
check "status error: exit code" "$code" 3
check "status error: status field" "$(field status)" error

run_case finished 0 \
  '{"state":"finished","status":null,"turn":1}'
check "state finished: exit code" "$code" 3
check "state finished: state field" "$(field state)" finished

run_case gone 0 gone
check "hc get fails: exit code" "$code" 3
check "hc get fails: state field" "$(field state)" gone

working='{"state":"live","status":{"app":"pi","state":"working"},"turn":0}'
silent='{"state":"live","status":null,"turn":0}'

run_case still-working 0 "$working"
check "still working at the limit: exit code" "$code" 4
check "still working at the limit: waited seconds" "$(field waited_s)" 540

run_case silent-start 0 "$silent"
check "no status from the start: exit code" "$code" 5
check "no status from the start: waited seconds" "$(field waited_s)" 90

# Two minutes of work, a minute of silence, then the turn ends: the silence is
# counted from when it began, not from the start of the wait.
run_case silence-after-work 0 "$working" "$working" "$working" "$working" "$silent" "$silent" \
  "$working" '{"state":"live","status":{"app":"pi","state":"done"},"turn":1}'
check "short silence after work: exit code" "$code" 0
check "short silence after work: printed turn" "$(field turn)" 1

run_case bad-after abc \
  '{"state":"live","status":{"app":"pi","state":"idle"},"turn":0}'
check "non-integer after-turn: exit code" "$code" 64

run_case negative-after -1 \
  '{"state":"live","status":{"app":"pi","state":"idle"},"turn":0}'
check "negative after-turn: exit code" "$code" 64

PATH="$tmp/bin:$PATH" timeout 20 python3 -I "$script" worker > /dev/null 2>&1
check "wrong argument count: exit code" "$?" 64

exit "$failed"
