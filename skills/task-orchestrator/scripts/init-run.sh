#!/usr/bin/env bash
# Create the run directory for one orchestration run, outside the repository.
# Usage: init-run.sh [repo-dir]    Prints the absolute run directory path.
set -eu
repo="${1:-.}"
name=$(basename "$(cd "$repo" && pwd)")
base="${TASK_ORCHESTRATOR_HOME:-$HOME/.cache/task-orchestrator}"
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
