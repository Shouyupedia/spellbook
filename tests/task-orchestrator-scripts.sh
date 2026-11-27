#!/usr/bin/env bash
# Regression cases for the task-orchestrator scripts: init-run.sh, state.sh and verify.sh.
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

exit "$failed"
