#!/usr/bin/env bash
# Regression cases for the task-orchestrator scripts: init-run.sh, state.sh, verify.sh
# and prune-runs.sh. Against the repository default it also checks that duplicated
# rule text and agent bodies stay in sync.
# Every case runs in a throwaway git repository under a temp directory.
#
# Usage: bash tests/task-orchestrator-scripts.sh [scripts-dir]
#   scripts-dir  the scripts to test; defaults to skills/task-orchestrator/scripts.
# Prints one ok or FAIL line per check, and exits 1 if any check failed.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
scripts="$(cd "${1:-$here/../skills/task-orchestrator/scripts}" && pwd)" || exit 1
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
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

# verify_with <scripts-dir> <verify.sh arguments...>: run verify.sh in the current
# directory, keep its output in $tmp/out and print its exit code.
verify_with() {
  local dir="$1"
  shift
  bash "$dir/verify.sh" "$run" "$@" > "$tmp/out" 2>&1
  echo $?
}

verify() {
  verify_with "$scripts" "$@"
}

# Print yes when the output of the last verify call contains the word.
output_has() {
  if grep -q "$1" "$tmp/out"; then echo yes; else echo no; fi
}

# Create a git repository and make it the current directory.
new_repo() {
  mkdir -p "$1"
  cd "$1" || exit 1
  git init -q
  git config user.name test
  git config user.email test@example.invalid
  git config core.autocrlf false
  git config commit.gpgsign false
}

file_hash() {
  if command -v sha1sum > /dev/null 2>&1; then sha1sum; else shasum -a 1; fi | cut -c1-12
}

new_repo "$tmp/project"
mkdir src config
git commit -q --allow-empty -m init
run=$(TASK_ORCHESTRATOR_HOME="$tmp/runs" bash "$scripts/init-run.sh" "$PWD")
check "init-run.sh creates baselines/" "$([ -d "$run/baselines" ] && echo yes)" yes

# A pass is reused on the same code state, but not once the code changes.
printf 'x' > input.txt
check "first run passes" "$(verify a -- test -f input.txt)" 0
check "same state: exit 0" "$(verify a2 -- test -f input.txt)" 0
check "same state: SKIPPED" "$(output_has SKIPPED)" yes
rm input.txt
check "changed state: runs and fails" "$(verify b -- test -f input.txt)" 1
check "changed state: not SKIPPED" "$(output_has SKIPPED)" no

# Arguments keep their boundaries in the cache key.
check "test 'abc = xyz' passes" "$(verify c -- test 'abc = xyz')" 0
check "test abc = xyz is not served from that pass" "$(verify d -- test abc = xyz)" 1

# A later failure, here a forced one, replaces an earlier pass.
env_check='test -z "${CHECK_FAILURE:-}"'
check "environment check passes" "$(verify e -- bash -c "$env_check")" 0
check "forced rerun fails" \
  "$(CHECK_FAILURE=1 verify f --force 'environment changed' -- bash -c "$env_check")" 1
check "plain rerun after the forced failure runs" \
  "$(CHECK_FAILURE=1 verify g -- bash -c "$env_check")" 1
check "plain rerun: not SKIPPED" "$(output_has SKIPPED)" no

# A check that changes files while it runs counts for no code state.
printf 'good\n' > rewritten.txt
self_modifying='read -r v < rewritten.txt && test "$v" = good && printf "bad\n" > rewritten.txt'
check "self-modifying check exits 0" "$(verify h -- bash -c "$self_modifying")" 0
check "self-modifying check: UNSTABLE" "$(output_has UNSTABLE)" yes
check "self-modifying check: ledger state is unstable-*" \
  "$(tail -n 1 "$run/checks.tsv" | cut -f3 | cut -c1-9)" unstable-
check "rerun is not skipped and fails" "$(verify i -- bash -c "$self_modifying")" 1

# A fingerprint taken in a subdirectory covers the whole work tree.
printf '1\n' > config/value
before=$(bash "$scripts/state.sh" src)
printf '2\n' > config/value
after=$(bash "$scripts/state.sh" src)
check "edit outside the subdirectory changes its fingerprint" \
  "$([ "$before" != "$after" ] && echo yes)" yes
check "subdirectory fingerprint equals the root's" "$after" "$(bash "$scripts/state.sh" .)"

# Without a fingerprint, verify.sh stops before running the command.
mkdir "$tmp/no-state"
cp "$scripts/verify.sh" "$tmp/no-state/"
check "missing state.sh: exit 70" "$(verify_with "$tmp/no-state" k -- touch "$tmp/ran")" 70
check "missing state.sh: command not run" "$([ -e "$tmp/ran" ] && echo ran || echo not-run)" not-run

# Outside git a run is recorded and never reported as UNSTABLE.
mkdir "$tmp/plain"
cd "$tmp/plain" || exit 1
check "outside git: exit 0" "$(verify m -- true)" 0
check "outside git: RECORDED" "$(output_has RECORDED)" yes
check "outside git: not UNSTABLE" "$(output_has UNSTABLE)" no
bash "$scripts/state.sh" --paths . > /dev/null 2>&1
check "outside git: state.sh --paths fails" "$?" 1
cd "$tmp/project" || exit 1

# The --paths baseline shows the paths changed since it was taken: edited, new and staged.
printf 'user\n' > dirty.txt
git add dirty.txt
git commit -q -m dirty
printf 'user edit\n' >> dirty.txt
bash "$scripts/state.sh" --paths . > "$run/baselines/T1.txt"
printf 'worker\n' >> dirty.txt
printf 'new\n' > src/new_file.py
printf 'staged\n' > staged.py
git add staged.py
changed=$(bash "$scripts/state.sh" --paths src \
  | diff "$run/baselines/T1.txt" - \
  | sed -n 's/^> //p' | cut -f2 | LC_ALL=C sort | tr '\n' ' ')
check "paths changed since the baseline" "$changed" "dirty.txt src/new_file.py staged.py "

check "every ledger line has 7 fields" \
  "$(awk -F'\t' 'NF != 7' "$run/checks.tsv" | wc -l | tr -d ' ')" 0

# A staged rename lists the removed path as well as the new one.
new_repo "$tmp/rename"
printf 'a\n' > old.txt
git add old.txt
git commit -q -m init
git mv old.txt new.txt
check "staged rename lists both paths" \
  "$(bash "$scripts/state.sh" --paths . | LC_ALL=C sort -k2 | tr '\t\n' ': ')" \
  "$(printf 'a\n' | file_hash):new.txt deleted:old.txt "

# A textconv filter or an external diff driver cannot hide a real change.
new_repo "$tmp/textconv"
printf '*.nb diff=strip\n' > .gitattributes
printf 'keep\nOUT:1\n' > a.nb
git add .
git commit -q -m init
git config diff.strip.textconv 'grep -v ^OUT:'
printf 'keep\nOUT:2\n' > a.nb
before=$(bash "$scripts/state.sh" .)
printf 'keep\nOUT:3\n' > a.nb
after=$(bash "$scripts/state.sh" .)
check "change hidden by a textconv filter changes the fingerprint" \
  "$([ "$before" != "$after" ] && echo yes)" yes
before=$(GIT_EXTERNAL_DIFF=true bash "$scripts/state.sh" .)
printf 'keep\nOUT:4\n' > a.nb
after=$(GIT_EXTERNAL_DIFF=true bash "$scripts/state.sh" .)
check "change hidden by an external diff changes the fingerprint" \
  "$([ "$before" != "$after" ] && echo yes)" yes

# The executable bit of an untracked file is part of the state. Skipped where
# chmod cannot clear the bit, as in Git Bash on Windows.
printf '#!/bin/sh\n' > tool.sh
chmod 644 tool.sh
if [ ! -x tool.sh ]; then
  before=$(bash "$scripts/state.sh" .)
  chmod 755 tool.sh
  after=$(bash "$scripts/state.sh" .)
  check "chmod +x on an untracked file changes the fingerprint" \
    "$([ "$before" != "$after" ] && echo yes)" yes
fi

# "--" is the separator, not a reason for --force.
check "--force without a reason: exit 64" "$(verify n --force -- test 1 = 1)" 64

# A task id with a slash still gets a log file, and the ledger keeps the id as given.
check "task id with a slash: exit 0" "$(verify 'T9/impl' -- test 2 = 2)" 0
check "task id with a slash: ledger keeps the id" \
  "$(tail -n 1 "$run/checks.tsv" | cut -f2)" "T9/impl"
check "task id with a slash: log exists" \
  "$([ -f "$(tail -n 1 "$run/checks.tsv" | cut -f6)" ] && echo yes)" yes

# Without a log file there is no evidence: the command is not run or recorded.
good_run=$run
run="$tmp/run-without-logs"
mkdir "$run"
: > "$run/checks.tsv"
check "missing logs/: exit 73" "$(verify p -- touch "$tmp/ran-without-log")" 73
check "missing logs/: command not run" \
  "$([ -e "$tmp/ran-without-log" ] && echo ran || echo not-run)" not-run
check "missing logs/: nothing recorded" "$(wc -l < "$run/checks.tsv" | tr -d ' ')" 0
run=$good_run

# init-run.sh stops on a missing repository, and resolves a relative home.
TASK_ORCHESTRATOR_HOME="$tmp/runs" bash "$scripts/init-run.sh" "$tmp/no-such-repo" > /dev/null 2>&1
check "init-run.sh: missing repository fails" "$([ "$?" -ne 0 ] && echo yes)" yes
relative_run=$(TASK_ORCHESTRATOR_HOME=../runs-relative bash "$scripts/init-run.sh" .)
check "init-run.sh: relative home prints an absolute path" \
  "$(case "$relative_run" in /*) [ -d "$relative_run/logs" ] && echo yes ;; esac)" yes

# prune-runs.sh lists old run directories, and deletes them only with --apply.
# age <days> <path>: set the path's modification time to that many days ago.
# A symlink is aged itself (touch -h), not the directory it points to.
age() {
  local when=$(( $(date +%s) - $1 * 86400 )) stamp
  stamp=$(date -d "@$when" +%Y%m%d%H%M.%S 2> /dev/null || date -r "$when" +%Y%m%d%H%M.%S)
  if [ -L "$2" ]; then touch -h -t "$stamp" "$2"; else touch -t "$stamp" "$2"; fi
}
# prune <prune-runs.sh arguments...>: run it on $home, keep its output in $tmp/out
# and print its exit code.
prune() {
  TASK_ORCHESTRATOR_HOME="$home" bash "$scripts/prune-runs.sh" "$@" > "$tmp/out" 2>&1
  echo $?
}
listed() { if grep -qxF "$1" "$tmp/out"; then echo yes; else echo no; fi; }
exists() { if [ -e "$1" ]; then echo yes; else echo no; fi; }

home="$tmp/no runs yet"
check "prune: missing home exits 0" "$(prune --apply)" 0
check "prune: missing home is not created" "$(exists "$home")" no
mkdir "$home"
check "prune: empty home exits 0" "$(prune --apply)" 0
check "prune: empty home lists nothing" "$(wc -l < "$tmp/out" | tr -d ' ')" 0
home="$tmp/runs home is a file"
: > "$home"
check "prune: home that is a file: exit 66" "$(prune --apply)" 66

# Spaces in both the home and the repository name.
home="$tmp/run home"
new_repo "$tmp/my project"
old=$(TASK_ORCHESTRATOR_HOME="$home" bash "$scripts/init-run.sh" .)
recent=$(TASK_ORCHESTRATOR_HOME="$home" bash "$scripts/init-run.sh" .)
mid=$(TASK_ORCHESTRATOR_HOME="$home" bash "$scripts/init-run.sh" .)
# The process id keeps two runs in the same second apart; make sure of it.
check "prune: init-run.sh made three runs" "$(ls "$home" | wc -l | tr -d ' ')" 3
age 40 "$old"
age 10 "$mid"
# Old directories that are not runs: wrong name, no checks.tsv, a symlink, a file.
mkdir "$home/notes" "$home/my project-20200101-000000-1"
: > "$home/notes/checks.tsv"
: > "$home/my project-20200101-000001-2"
for stray in "$home/notes" "$home/my project-20200101-000000-1" "$home/my project-20200101-000001-2"; do
  age 40 "$stray"
done
# An old symlink to an old run elsewhere. Skipped where ln -s copies instead of
# linking, as in Git Bash on Windows by default.
elsewhere=$(TASK_ORCHESTRATOR_HOME="$tmp/elsewhere" bash "$scripts/init-run.sh" .)
age 40 "$elsewhere"
link="$home/link-20200101-000000-3"
ln -s "$elsewhere" "$tmp/link-probe" 2> /dev/null
if [ -L "$tmp/link-probe" ]; then
  ln -s "$elsewhere" "$link"
  age 40 "$link"
fi

check "prune: dry run exits 0" "$(prune)" 0
check "prune: dry run lists the old run" "$(listed "$old")" yes
check "prune: dry run lists only the old run" "$(wc -l < "$tmp/out" | tr -d ' ')" 1
check "prune: dry run deletes nothing" "$(exists "$old")" yes
check "prune: --days 7 exits 0" "$(prune --days 7)" 0
check "prune: --days 7 also lists the 10-day-old run" "$(listed "$mid")" yes
check "prune: --days 08 is decimal, not octal" "$(prune --days 08; listed "$mid")" "0
yes"
check "prune: --days 030 keeps the 10-day-old run" "$(prune --days 030; listed "$mid")" "0
no"
check "prune: --days without a number: exit 64" "$(prune --days)" 64
check "prune: --days abc: exit 64" "$(prune --days abc --apply)" 64
check "prune: unknown argument: exit 64" "$(prune --dry-run)" 64
check "prune: bad arguments delete nothing" "$(exists "$old")" yes
check "prune: --apply exits 0" "$(prune --apply)" 0
check "prune: --apply prints the deleted run" "$(listed "$old")" yes
check "prune: --apply deletes the old run" "$(exists "$old")" no
check "prune: --apply keeps the recent run" "$(exists "$recent/checks.tsv")" yes
check "prune: --apply keeps the 10-day-old run" "$(exists "$mid/checks.tsv")" yes
check "prune: keeps a directory with another name" "$(exists "$home/notes/checks.tsv")" yes
check "prune: keeps a run-named directory without checks.tsv" \
  "$(exists "$home/my project-20200101-000000-1")" yes
check "prune: keeps a run-named file" "$(exists "$home/my project-20200101-000001-2")" yes
if [ -L "$tmp/link-probe" ]; then
  check "prune: keeps a run-named symlink" "$([ -L "$link" ] && echo yes)" yes
  check "prune: keeps the run a symlink points to" "$(exists "$elsewhere/checks.tsv")" yes
fi
cd "$tmp/project" || exit 1
check "prune: relative home prints absolute paths" \
  "$(TASK_ORCHESTRATOR_HOME="../run home" bash "$scripts/prune-runs.sh" --days 7 | head -n 1)" "$mid"

# When run against the repository default, verify dual-copy rule sync and heading refs.
if [ "$#" -eq 0 ]; then
  orch_md="$here/../skills/task-orchestrator/SKILL.md"
  port_md="$here/../skills/right-sized-work/references/portable.md"
  orch_block=$(awk '
    /^### Standard CONSTRAINTS block$/ { found=1; next }
    found && /^```/ { if (in_fence) exit; in_fence=1; next }
    in_fence { print }
  ' "$orch_md" | tr '\n' ' ' | tr -s ' ')
  port_block=$(awk '
    /^```/ { if (in_fence) exit; in_fence=1; next }
    in_fence { print }
  ' "$port_md" | tr '\n' ' ' | tr -s ' ')

  check "Standard CONSTRAINTS block extracted" \
    "$([ -n "$orch_block" ] && echo yes || echo no)" yes
  for phrase in \
    "Unless asked otherwise, write new documents in Simplified Chinese and keep an existing document's language when editing it." \
    "Reuse existing code and patterns. Search before creating anything you think is missing." \
    "Validate only at trust boundaries. No swallowed exceptions, silent fallbacks, added retries or re-checked invariants. Every guard must name a realistic trigger." \
    "No tests that mirror the implementation, no verification ladders (hashes, multi-order runs). Never weaken, skip or delete a failing test." \
    "Scratch work goes in a temp dir outside the repo and is deleted." \
    "Idiomatic, readable code in the repo's style: no codegolf one-liners, no magic numbers or positional state." \
    "Write \"verified\" only for checks you ran and saw pass." \
    "Ambiguity: if the choice is reversible, pick the reasonable option" \
    "If an approach fails, try a meaningfully different one. After two or three distinct failures, stop and report what blocks you."
  do
    in_both=yes
    case "$orch_block" in *"$phrase"*) ;; *) in_both="missing-in-orchestrator" ;; esac
    case "$port_block" in *"$phrase"*) ;; *) in_both="${in_both}-missing-in-portable" ;; esac
    short_label=$(printf '%s' "$phrase" | cut -c1-36)
    check "dual-rule sync: $short_label..." "$in_both" yes
  done

  # The Claude Code and opencode agent files share the description and the body;
  # only the other frontmatter fields differ. A --- line inside the body is body text.
  agent_text() {
    grep '^description:' "$1"
    awk 'fences >= 2 { print } /^---$/ { fences++ }' "$1"
  }
  for claude_agent in "$here"/../skills/task-orchestrator/agents/*.md; do
    name=$(basename "$claude_agent")
    opencode_agent="$here/../skills/task-orchestrator/agents-opencode/$name"
    if [ -f "$opencode_agent" ] && [ "$(agent_text "$claude_agent")" = "$(agent_text "$opencode_agent")" ]; then
      same=yes
    else
      same=no
    fi
    check "agent description and body sync: $name" "$same" yes
  done
  check "agents-opencode/ has the same agents" \
    "$(ls "$here/../skills/task-orchestrator/agents-opencode" | tr '\n' ' ')" \
    "$(ls "$here/../skills/task-orchestrator/agents" | grep '\.md$' | tr '\n' ' ')"

  sec_refs=$(grep -rnE '§ ?[0-9]+|[Ss]ection [0-9]+' --include='*.md' \
    "$here/../skills" "$here/../science-coding" "$here/../README.md" | wc -l | tr -d ' ')
  check "no fragile section-number references" "$sec_refs" 0
fi

exit "$failed"
