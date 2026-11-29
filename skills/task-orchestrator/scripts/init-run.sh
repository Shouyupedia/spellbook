#!/usr/bin/env bash
# Create the run directory for one orchestration run, outside the repository.
# Usage: init-run.sh [repo-dir]    Prints the absolute run directory path.
set -eu
repo="${1:-.}"
# Resolve on a line of its own: inside basename "$(...)" a failed cd would go
# unnoticed, and a missing repository must stop the script.
repo=$(cd "$repo" && pwd)
name=$(basename "$repo")
base="${TASK_ORCHESTRATOR_HOME:-$HOME/.cache/task-orchestrator}"
mkdir -p "$base"
# A relative TASK_ORCHESTRATOR_HOME would print a path that only works from here.
base=$(cd "$base" && pwd)
run="$base/${name}-$(date +%Y%m%d-%H%M%S)-$$"
mkdir -p "$run/tasks" "$run/logs" "$run/baselines"
: > "$run/checks.tsv"
cat > "$run/progress.md" <<'MD'
# Progress

Request: <one line>
Acceptance criteria: <list>

| Task | Type | Status | Gate | Review | State at finish | Report |
|---|---|---|---|---|---|---|

## Reviews
| Review | Scope | Reviewed state | Verdict | Report |
|---|---|---|---|---|

## Blockers and assumptions
| Task | Kind | Entry | Resolved |
|---|---|---|---|

## Final REVIEW
Status: pending
MD
echo "$run"
