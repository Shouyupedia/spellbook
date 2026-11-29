#!/usr/bin/env bash
# Print a fingerprint of the code state in a git work tree:
# HEAD + staged and unstaged changes + untracked (non-ignored) files, always for
# the whole work tree, whichever subdirectory it is given.
# Same fingerprint = same code, so a check that passed on it need not run again.
# Limit: an untracked nested git repository counts by its path only, so a change
# inside it does not change the fingerprint.
#
# Usage: state.sh [--paths] [dir]
#   --paths  print one line per path that differs from HEAD (staged, unstaged or
#            untracked): "<content hash, or deleted><TAB><path>". Diffing two of
#            these lists shows which paths changed in between.
set -u
list_paths=""
if [ "${1:-}" = "--paths" ]; then list_paths=1; shift; fi
dir="${1:-.}"
cd "$dir" || exit 1
if ! top=$(git rev-parse --show-toplevel 2>/dev/null); then
  if [ -n "$list_paths" ]; then echo "state.sh: --paths needs a git work tree" >&2; exit 1; fi
  # Not a git repo: never treat two moments as the same state.
  echo "nogit-$(date +%s)-$$"
  exit 0
fi
# Untracked files are listed relative to the current directory, so work from the top.
cd "$top" || exit 1
hash_cmd() { if command -v sha1sum >/dev/null 2>&1; then sha1sum; else shasum -a 1; fi; }

if [ -n "$list_paths" ]; then
  {
    # --no-renames: a rename lists the removed path as well as the new one.
    git diff --no-renames --name-only -z
    git diff --cached --no-renames --name-only -z
    git ls-files --others --exclude-standard -z
  } | sort -zu | while IFS= read -r -d '' f; do
    if [ -f "$f" ]; then h=$(hash_cmd < "$f" | cut -c1-12)
    elif [ -e "$f" ]; then h=not-a-file
    else h=deleted
    fi
    printf '%s\t%s\n' "$h" "$f"
  done
  exit 0
fi

head=$(git rev-parse --short=12 HEAD 2>/dev/null || echo nohead)
changes=$(
  {
    # --no-ext-diff --no-textconv: hash the real content. A textconv filter or an
    # external diff driver can print the same text, or nothing, for a real change.
    git diff --binary --no-ext-diff --no-textconv
    git diff --cached --binary --no-ext-diff --no-textconv
    git ls-files --others --exclude-standard -z | while IFS= read -r -d '' f; do
      printf '%s\n' "$f"
      # Git records no mode for an untracked file, so add its executable bit here.
      [ -x "$f" ] && echo executable
      [ -f "$f" ] && hash_cmd < "$f"
    done
  } | hash_cmd | cut -c1-12
)
echo "${head}-${changes}"
