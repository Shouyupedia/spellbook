#!/usr/bin/env bash
# Print a fingerprint of the code state in a git work tree:
# HEAD + staged and unstaged changes + untracked (non-ignored) files.
# Same fingerprint = same code, so a check that passed on it need not run again.
# Usage: state.sh [dir]
set -u
dir="${1:-.}"
cd "$dir" || exit 1
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  # Not a git repo: never treat two moments as the same state.
  echo "nogit-$(date +%s)-$$"
  exit 0
fi
hash_cmd() { if command -v sha1sum >/dev/null 2>&1; then sha1sum; else shasum -a 1; fi; }
head=$(git rev-parse --short=12 HEAD 2>/dev/null || echo nohead)
changes=$(
  {
    git diff --binary
    git diff --cached --binary
    git ls-files --others --exclude-standard -z | while IFS= read -r -d '' f; do
      printf '%s\n' "$f"
      [ -f "$f" ] && hash_cmd < "$f"
    done
  } | hash_cmd | cut -c1-12
)
echo "${head}-${changes}"
