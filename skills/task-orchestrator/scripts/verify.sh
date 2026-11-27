#!/usr/bin/env bash
# Run a check once per code state, and record it in the run's checks.tsv.
# If the same command already passed in the same directory on the same code state,
# skip it and print where the earlier log is. Failures are never skipped.
#
# Usage: verify.sh <run-dir> <task-id> [--force "reason"] -- <command...>
#   --force   re-run even if it already passed; a reason is required and is logged.
# Exit code: the command's exit code (0 when skipped).
set -u
here="$(cd "$(dirname "$0")" && pwd)"
run="$1"; task="$2"; shift 2
force=""
if [ "${1:-}" = "--force" ]; then force="${2:-}"; shift 2
  [ -n "$force" ] || { echo "verify.sh: --force needs a reason" >&2; exit 64; }
fi
[ "${1:-}" = "--" ] && shift
[ $# -gt 0 ] || { echo "verify.sh: no command given" >&2; exit 64; }
[ -d "$run" ] || { echo "verify.sh: run dir not found: $run" >&2; exit 66; }

hash_cmd() { if command -v sha1sum >/dev/null 2>&1; then sha1sum; else shasum -a 1; fi; }
cmd="$*"
cmd_flat=$(printf '%s' "$cmd" | tr '\t\n' '  ')
wd=$(pwd)
key=$(printf '%s\n%s' "$wd" "$cmd" | hash_cmd | cut -c1-12)
state=$("$here/state.sh" "$wd")
ledger="$run/checks.tsv"

if [ -z "$force" ]; then
  prev=$(awk -F'\t' -v k="$key" -v s="$state" '$3==s && $5==k && $4=="0" {line=$0} END {print line}' "$ledger")
  if [ -n "$prev" ]; then
    when=$(printf '%s' "$prev" | cut -f1); who=$(printf '%s' "$prev" | cut -f2); log=$(printf '%s' "$prev" | cut -f6)
    echo "SKIPPED: already passed on this code state ($state) at $when by $who. Log: $log"
    exit 0
  fi
fi

n=$(( $(wc -l < "$ledger") + 1 ))
log="$run/logs/$(printf '%04d' "$n")-${task}.log"
{
  echo "# task: $task"
  echo "# dir: $wd"
  echo "# state: $state"
  echo "# command: $cmd"
  [ -n "$force" ] && echo "# forced: $force"
  echo
} > "$log"
"$@" 2>&1 | tee -a "$log"
code=${PIPESTATUS[0]}
echo "# exit: $code" >> "$log"
# Re-read the state: if the command changed files, record the state it ended on.
end_state=$("$here/state.sh" "$wd")
[ "$end_state" != "$state" ] && echo "# note: files changed during the run; recorded state is the end state" >> "$log"
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
  "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$task" "$end_state" "$code" "$key" "$log" "$cmd_flat" >> "$ledger"
echo "RECORDED: exit $code on state $end_state. Log: $log"
exit "$code"
