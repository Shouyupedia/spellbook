#!/usr/bin/env bash
# List, or with --apply delete, run directories that init-run.sh created more
# than <n> days ago. Run it by hand: a final summary cites checks.tsv and log
# paths, so nothing deletes runs automatically.
# Only directories named "<repo>-<YYYYMMDD>-<HHMMSS>-<pid>" that contain a
# checks.tsv are touched, so a TASK_ORCHESTRATOR_HOME that points at the wrong
# place deletes nothing else. Symlinks are never followed.
# Age is the run directory's own modification time, which init-run.sh sets
# when it creates the directory.
#
# Usage: prune-runs.sh [--days <n>] [--apply]
#   --days   age in days, default 30.
#   --apply  delete; without it, only print what would be deleted.
# Prints one run directory path per line. Exit code: 0, 64 on a bad argument,
# 66 when the runs home is not a directory, or 1 when a deletion fails.
set -eu
days=30
apply=""
while [ $# -gt 0 ]; do
  case "$1" in
    --days) days="${2:-}"; shift 2 || shift ;;
    --apply) apply=1; shift ;;
    *) echo "prune-runs.sh: unknown argument: $1" >&2; exit 64 ;;
  esac
done
case "$days" in
  ''|*[!0-9]*) echo "prune-runs.sh: --days needs a whole number of days" >&2; exit 64 ;;
esac

base="${TASK_ORCHESTRATOR_HOME:-$HOME/.cache/task-orchestrator}"
# No runs yet: nothing to prune, and do not create the directory.
[ -e "$base" ] || exit 0
[ -d "$base" ] || { echo "prune-runs.sh: not a directory: $base" >&2; exit 66; }
base=$(cd "$base" && pwd)

if stat -c %Y "$base" > /dev/null 2>&1; then
  mtime() { stat -c %Y "$1"; }
else
  mtime() { stat -f %m "$1"; }
fi
# 10# reads the days in base 10: with a leading 0, bash would read 030 as octal 24.
cutoff=$(( $(date +%s) - 10#$days * 86400 ))
# The name init-run.sh gives: repository name, date, time and process id.
run_name='^.+-[0-9]{8}-[0-9]{6}-[0-9]+$'

status=0
shopt -s nullglob
# No trailing slash on the glob: with one, a symlink to a directory would pass
# the -L test below as the directory it points to.
for dir in "$base"/*; do
  [ -d "$dir" ] && [ ! -L "$dir" ] || continue
  [[ "${dir##*/}" =~ $run_name ]] || continue
  [ -f "$dir/checks.tsv" ] && [ ! -L "$dir/checks.tsv" ] || continue
  [ "$(mtime "$dir")" -le "$cutoff" ] || continue
  printf '%s\n' "$dir"
  if [ -n "$apply" ]; then
    rm -rf -- "$dir" || { echo "prune-runs.sh: could not delete: $dir" >&2; status=1; }
  fi
done
exit "$status"
