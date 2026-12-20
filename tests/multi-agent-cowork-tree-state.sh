#!/usr/bin/env bash
# Regression test for tree-state.py, which multi-agent-cowork and multi-model-review
# each keep a copy of. It runs the script on Git repositories in a temporary
# directory. Git reads no configuration of the user or the system, and stops
# looking for a repository at that directory.
#
# One check records a sparse 1.1 GB file with --large, which takes a few seconds.
#
# Usage: bash tests/multi-agent-cowork-tree-state.sh
# Prints one ok or FAIL line per check, and exits 1 if any check failed.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
script="$here/../skills/multi-agent-cowork/scripts/tree-state.py"
tmp=$(mktemp -d)
trap 'chmod -R u+w "$tmp" 2>/dev/null; rm -rf "$tmp"' EXIT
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

mkdir "$tmp/home"
unset XDG_CONFIG_HOME
export HOME="$tmp/home" GIT_CONFIG_NOSYSTEM=1 GIT_CEILING_DIRECTORIES="$tmp"
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com

# state <arguments...>: runs tree-state.py and leaves its exit code in $code,
# what it printed in $out and its messages in $err.
state() {
  out=$(python3 -I "$script" "$@" 2> "$tmp/stderr")
  code=$?
  err=$(cat "$tmp/stderr")
}

# line <n>: line n of $out.
line() {
  printf '%s\n' "$out" | sed -n "${1}p"
}

# copied <exchange directory>: how many object files records left in it.
copied() {
  find "$1/objects" -type f 2>/dev/null | wc -l | tr -d ' '
}

# digest <repository>: changes when a file in its .git is added, removed or rewritten.
digest() {
  (cd "$1" && find .git -type f -exec cksum {} + | sort | cksum)
}

repo="$tmp/repo"
git init -q "$repo"
mkdir "$tmp/exchange-1"
state record "$repo" "$tmp/exchange-1"
check "no commit yet: exit code" "$code" 0
check "no commit yet: commit line" "$(line 1)" unborn
check "no commit yet: both trees are the empty tree" "$(line 2) $(line 3)" \
  "$(git -C "$repo" hash-object -t tree /dev/null) $(git -C "$repo" hash-object -t tree /dev/null)"

printf 'hello\n' > "$repo/a.txt"
printf '#!/bin/sh\n' > "$repo/run.sh"
printf '*.log\n' > "$repo/.gitignore"
git -C "$repo" add .
git -C "$repo" commit -q -m first
commit=$(git -C "$repo" rev-parse HEAD)
tree=$(git -C "$repo" rev-parse 'HEAD^{tree}')

# A new exchange directory shows what records copy.
dir="$tmp/exchange-2"
mkdir "$dir"
state record "$repo" "$dir"
check "clean tree: the commit, and its tree twice" "$out" "$commit"$'\n'"$tree"$'\n'"$tree"
check "clean tree: no object is copied" "$(copied "$dir")" 0
recorded=$out

state changes "$repo" "$dir" $recorded
check "nothing changed since the record" "$out" unchanged

printf 'changed\n' >> "$repo/a.txt"
chmod +x "$repo/run.sh"
printf 'new\n' > "$repo/新文件.txt"
printf 'noise\n' > "$repo/debug.log"
state changes "$repo" "$dir" $recorded
check "an edit, a mode change, an untracked file and an ignored file" "$out" \
  $'working M\ta.txt\nworking M\trun.sh\nworking A\t新文件.txt'

# The index now holds a change whose tree Git has not written yet.
git -C "$repo" add a.txt
printf 'hello\n' > "$repo/a.txt"
rm "$repo/run.sh"
before=$(digest "$repo")
state changes "$repo" "$dir" $recorded
check "a staged change restored on disk, and a deleted file" "$out" \
  $'staged M\ta.txt\nworking D\trun.sh\nworking A\t新文件.txt'
check "a record leaves the repository's .git as it was" "$(digest "$repo")" "$before"

git -C "$repo" commit -q -m second
state changes "$repo" "$dir" $recorded
check "a new commit: first line" "$(line 1)" "commit $commit -> $(git -C "$repo" rev-parse HEAD)"

chmod -R a-w "$repo/.git"
state record "$repo" "$dir"
chmod -R u+w "$repo/.git"
check "read-only .git: exit code" "$code" 0

# The repository's objects are found through a path that needs quoting.
odd="$tmp/a:b 目录"
mkdir "$odd" "$odd/exchange"
git init -q "$odd/repo"
printf 'hello\n' > "$odd/repo/a.txt"
git -C "$odd/repo" add .
git -C "$odd/repo" commit -q -m first
state record "$odd/repo" "$odd/exchange"
check "path with a colon and a space: exit code" "$code" 0
check "path with a colon and a space: no object is copied" "$(copied "$odd/exchange")" 0

dir="$tmp/exchange-3"
mkdir "$dir"
python3 -I -c 'import sys; open(sys.argv[1], "wb").truncate(1100 * 1000 * 1000)' "$repo/out.nc"
state record "$repo" "$dir"
check "1.1 GB untracked file: exit code" "$code" 3
check "1.1 GB untracked file: no record is printed" "$out" ""
check "1.1 GB untracked file: the message names it" "$(printf '%s\n' "$err" | grep -c ' MB  out\.nc$')" 1
check "1.1 GB untracked file: nothing is copied" "$(ls "$dir" | wc -l | tr -d ' ')" 0
state record "$repo" "$dir" --large
check "1.1 GB untracked file with --large: exit code" "$code" 0
check "1.1 GB untracked file with --large: commit line" "$(line 1)" "$(git -C "$repo" rev-parse HEAD)"

mkdir "$tmp/plain"
state record "$tmp/plain" "$dir"
check "not a repository: exit code" "$code" 1
state record "$repo" "$tmp/missing"
check "exchange directory missing: exit code" "$code" 1
state record "$repo"
check "wrong argument count: exit code" "$code" 64
state changes "$repo" "$dir" unborn not-a-hash "$tree"
check "malformed hash: exit code" "$code" 64

# A filter driver is a program of the repository, such as the one of Git LFS. This
# one notes each run in the repository's .git.
filtered="$tmp/filtered"
dir="$tmp/exchange-5"
mkdir "$dir"
git init -q "$filtered"
printf '#!/bin/sh\necho ran >> "$(git rev-parse --absolute-git-dir)/filter-ran"\ncat\n' > "$tmp/clean.sh"
chmod +x "$tmp/clean.sh"
git -C "$filtered" config filter.demo.clean "$tmp/clean.sh"
git -C "$filtered" config filter.demo.required true
printf '*.bin filter=demo\n' > "$filtered/.gitattributes"
printf 'data\n' > "$filtered/a.bin"
git -C "$filtered" add .
git -C "$filtered" commit -q -m first
rm "$filtered/.git/filter-ran"
before=$(digest "$filtered")
state record "$filtered" "$dir"
recorded=$out
printf 'more\n' >> "$filtered/a.bin"
state changes "$filtered" "$dir" $recorded
check "filter driver: a change to a file it handles is listed" "$out" $'working M\ta.bin'
check "filter driver: it does not run, and .git stays as it was" "$(digest "$filtered")" "$before"

# Git does not look at a file marked assume-unchanged, so it reports no change in it.
dir="$tmp/exchange-6"
mkdir "$dir"
git -C "$repo" add out.nc
git -C "$repo" update-index --assume-unchanged out.nc
state record "$repo" "$dir"
check "1.1 GB file marked assume-unchanged: exit code" "$code" 3
check "1.1 GB file marked assume-unchanged: nothing is copied" "$(ls "$dir" | wc -l | tr -d ' ')" 0

# A branch whose ref is damaged is not a branch without commits.
broken="$tmp/broken"
git init -q "$broken"
printf 'hello\n' > "$broken/a.txt"
git -C "$broken" add .
git -C "$broken" commit -q -m first
printf 'not-a-hash\n' > "$broken/.git/$(git -C "$broken" symbolic-ref HEAD)"
state record "$broken" "$dir"
check "damaged branch ref: exit code, and no record" "$code [$out]" "1 []"

newline="$tmp/ends in a newline
"
git init -q "$newline"
printf 'hello\n' > "$newline/a.txt"
git -C "$newline" add .
git -C "$newline" commit -q -m first
state record "$newline" "$dir"
check "repository path that ends in a newline: exit code" "$code" 0

# direct judges a change against the limit of multi-agent-cowork's direct edit:
# 2 files, 10 added lines and 10 deleted lines.
edit="$tmp/edit"
dir="$tmp/exchange-4"
mkdir "$dir"
git init -q "$edit"
for name in a b c; do
  seq 1 30 > "$edit/$name.txt"
done
git -C "$edit" add .
git -C "$edit" commit -q -m first
state record "$edit" "$dir"
recorded=$out

# rewrite <file> <count>: gives the first <count> lines of a file new text.
rewrite() {
  awk -v n="$2" 'NR <= n { print "changed " NR; next } { print }' "$1" > "$1.new" && mv "$1.new" "$1"
}

# reasons: the indented lines of $out, which say why a change is over the limit.
reasons() {
  printf '%s\n' "$out" | sed -n 's/^  //p' | tr '\n' ';'
}

state direct "$edit" "$dir" $recorded
check "direct, nothing changed: output and exit code" "$out $code" "unchanged 0"

rewrite "$edit/a.txt" 5
rewrite "$edit/b.txt" 5
state direct "$edit" "$dir" $recorded
check "direct, 10 lines rewritten in 2 files: exit code" "$code" 0
check "direct, 10 lines rewritten in 2 files: verdict" "$(line 3)" \
  "within the direct-edit limit (2 files, 10 added lines, 10 deleted lines). This change: files 2, lines +10 -10"
check "direct, within the limit: the patch is printed" "$(printf '%s\n' "$out" | grep -c '^+changed 5$')" 2
limit=$(line 3 | sed 's/^[^(]*(\([^)]*\)).*/\1/')
check "direct-edit.md cites the limit in the script's words" \
  "$(grep -cF "$limit" "$here/../skills/multi-agent-cowork/references/direct-edit.md")" 1

rewrite "$edit/a.txt" 6
state direct "$edit" "$dir" $recorded
check "direct, 11 lines rewritten: exit code" "$code" 4
check "direct, 11 lines rewritten: reasons" "$(reasons)" "11 lines added;11 lines deleted;"
check "direct, over the limit: no patch is printed" "$(printf '%s\n' "$out" | grep -c '^+changed')" 0

git -C "$edit" reset -q --hard
for name in a b c; do
  rewrite "$edit/$name.txt" 1
done
state direct "$edit" "$dir" $recorded
check "direct, 3 files: exit code and reason" "$code $(reasons)" "4 3 files changed;"

git -C "$edit" reset -q --hard
printf 'new\n' > "$edit/new.txt"
rm "$edit/c.txt"
state direct "$edit" "$dir" $recorded
check "direct, a new file and a deleted file: exit code and reasons" "$code $(reasons)" \
  "4 c.txt is deleted;new.txt is new;30 lines deleted;"

git -C "$edit" reset -q --hard
git -C "$edit" clean -q -fd
rewrite "$edit/a.txt" 1
git -C "$edit" add a.txt
state direct "$edit" "$dir" $recorded
check "direct, a staged edit: exit code and reason" "$code $(reasons)" "4 the staged tree changed;"

git -C "$edit" commit -q -m second
state direct "$edit" "$dir" $recorded
check "direct, a commit: exit code and reasons" "$code $(reasons)" "4 the commit moved;the staged tree changed;"

exit "$failed"
