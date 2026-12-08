#!/usr/bin/env bash
# Checks delegated-work's shipped files: its explicit-invocation settings, every
# relative link inside the skill, and that no shipped document cites a section
# by its number.
#
# Usage: bash tests/delegated-work-sync.sh
# Prints one ok or FAIL line per check, and exits 1 if any check failed.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
skill="$here/../skills/delegated-work"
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

# The skill loads only on explicit invocation (AGENTS.md, "Add or remove a skill").
check "marketplace.json lists the skill" \
  "$(grep -c '"./skills/delegated-work"' "$here/../.claude-plugin/marketplace.json")" 1
check "SKILL.md disables model invocation" \
  "$(awk '/^---$/ { n++; next } n == 1' "$skill/SKILL.md" | grep -cx 'disable-model-invocation: true')" 1
check "SKILL.md description starts with Explicit invocation only" \
  "$(grep -c '^description: "Explicit invocation only' "$skill/SKILL.md")" 1
check "Codex policy disables implicit invocation" \
  "$(grep -c 'allow_implicit_invocation: false' "$skill/agents/openai.yaml")" 1

# Every relative link inside the skill resolves from the file that holds it.
# External URLs and same-file anchors are skipped; a fragment or title after
# the path is dropped. The count guards against a pattern that matches nothing.
broken=""
links=0
while IFS= read -r md; do
  dir=$(dirname "$md")
  while IFS= read -r target; do
    target=${target%% *}
    target=${target%%#*}
    case "$target" in ''|*://*|mailto:*) continue ;; esac
    links=$((links + 1))
    [ -e "$dir/$target" ] || broken="$broken $md->$target"
  done < <(grep -oE '\]\([^)]+\)' "$md" | sed 's/^](//; s/)$//')
done < <(find "$skill" -name '*.md')
check "relative links inside the skill resolve" "${broken:-none}" none
check "relative link check found links" "$([ "$links" -gt 0 ] && echo yes || echo no)" yes

# docs/archive/ holds old notes that are no longer updated.
sec_refs=$(grep -rnE '§ ?[0-9]+|[Ss]ection [0-9]+' --include='*.md' --exclude-dir=archive \
  "$here/../skills" "$here/../science-coding" "$here/../docs" "$here/../README.md" | wc -l | tr -d ' ')
check "no fragile section-number references" "$sec_refs" 0

exit "$failed"
