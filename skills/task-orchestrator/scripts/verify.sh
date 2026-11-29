#!/usr/bin/env bash
# Run a check once per code state, and record it in the run's checks.tsv.
# If the latest run of the same command in the same directory on the same code
# state passed, skip it and print where its log is. Failures are never skipped,
# and a later failure (forced or not) replaces an earlier pass.
# If files change while the command runs, the line is recorded with the state
# "unstable-<start>-to-<end>", which matches no code state: it is never skipped
# and never counts as a pass.
#
# Usage: verify.sh <run-dir> <task-id> [--force "reason"] -- <command...>
#   --force   re-run even if it already passed; a reason is required and is logged.
# Exit code: the command's exit code (0 when skipped), 70 when the code state
# cannot be fingerprinted, or 73 when the log file cannot be created. In both of
# those cases the command is not run.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
run="$1"; task="$2"; shift 2
force=""
if [ "${1:-}" = "--force" ]; then force="${2:-}"; shift 2
  [ -n "$force" ] || { echo "verify.sh: --force needs a reason" >&2; exit 64; }
  # "--force -- <command>" would take the separator as the reason.
  case "$force" in --*) echo "verify.sh: --force needs a reason before --" >&2; exit 64 ;; esac
fi
[ "${1:-}" = "--" ] && shift
[ $# -gt 0 ] || { echo "verify.sh: no command given" >&2; exit 64; }
[ -d "$run" ] || { echo "verify.sh: run dir not found: $run" >&2; exit 66; }

hash_cmd() { if command -v sha1sum >/dev/null 2>&1; then sha1sum; else shasum -a 1; fi; }
wd=$(pwd)
# Call state.sh through bash: a checkout does not always keep its executable bit.
fingerprint() { bash "$here/state.sh" "$wd"; }

cmd="$*"
cmd_flat=$(printf '%s' "$cmd" | tr '\t\n' '  ')
# Hash the directory and each argument NUL-separated, so that the same text split
# into different arguments gets a different key.
key=$(printf '%s\0' "$wd" "$@" | hash_cmd | cut -c1-12)
if ! state=$(fingerprint) || [ -z "$state" ]; then
  echo "verify.sh: cannot fingerprint the code state in $wd; the check was not run" >&2
  exit 70
fi
ledger="$run/checks.tsv"

if [ -z "$force" ]; then
  prev=$(awk -F'\t' -v k="$key" -v s="$state" '$3==s && $5==k {line=$0} END {print line}' "$ledger")
  if [ -n "$prev" ] && [ "$(printf '%s' "$prev" | cut -f4)" = "0" ]; then
    when=$(printf '%s' "$prev" | cut -f1); who=$(printf '%s' "$prev" | cut -f2); log=$(printf '%s' "$prev" | cut -f6)
    echo "SKIPPED: already passed on this code state ($state) at $when by $who. Log: $log"
    exit 0
  fi
fi

n=$(( $(wc -l < "$ledger") + 1 ))
# The task id becomes part of a file name, so keep only characters that are safe
# there. $$ keeps two concurrent runs, which can read the same line count, apart.
log_task=$(printf '%s' "$task" | tr -c 'A-Za-z0-9._-' '_')
log="$run/logs/$(printf '%04d' "$n")-${log_task}-$$.log"
# A pass without a log has no evidence behind it: stop before running the command.
{
  echo "# task: $task"
  echo "# dir: $wd"
  echo "# state: $state"
  echo "# command: $cmd"
  [ -n "$force" ] && echo "# forced: $force"
  echo
} > "$log" || {
  echo "verify.sh: cannot write the log $log; the check was not run" >&2
  exit 73
}
"$@" 2>&1 | tee -a "$log"
code=${PIPESTATUS[0]}
echo "# exit: $code" >> "$log"

if ! end_state=$(fingerprint) || [ -z "$end_state" ]; then end_state="unknown"; fi
recorded="$end_state"
case "$state" in
  nogit-*) ;;  # Outside git every fingerprint is new; the gate reads the files instead.
  *) [ "$end_state" = "$state" ] || recorded="unstable-${state}-to-${end_state}" ;;
esac
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
  "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$task" "$recorded" "$code" "$key" "$log" "$cmd_flat" >> "$ledger"

if [ "$recorded" = "$end_state" ]; then
  echo "RECORDED: exit $code on state $recorded. Log: $log"
else
  echo "# note: files changed during the run ($state -> $end_state); this result counts for no code state" >> "$log"
  echo "UNSTABLE: exit $code, but files changed during the run ($state -> $end_state)." \
    "The result counts for no code state; run the check again once the files stop changing. Log: $log"
fi
exit "$code"
