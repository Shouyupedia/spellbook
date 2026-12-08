#!/usr/bin/env bash
# Checks that text kept in two places for delegated-work stays in sync: the
# Claude Code and opencode agent files, and the agent list in the plugin manifest.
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

# Everything after the frontmatter. A --- line inside the body is body text.
agent_body() {
  awk 'fences >= 2 { print } /^---$/ { fences++ }' "$1"
}

# The description line and the body.
agent_text() {
  grep '^description:' "$1"
  agent_body "$1"
}

# The Claude Code and opencode agent files share the description and the body;
# only the other frontmatter fields differ.
for claude_agent in "$skill"/agents/*.md; do
  name=$(basename "$claude_agent")
  opencode_agent="$skill/agents-opencode/$name"
  if [ -f "$opencode_agent" ] && [ "$(agent_text "$claude_agent")" = "$(agent_text "$opencode_agent")" ]; then
    same=yes
  else
    same=no
  fi
  check "agent description and body sync: $name" "$same" yes
done
check "agents-opencode/ has the same agents" \
  "$(ls "$skill/agents-opencode" | tr '\n' ' ')" \
  "$(ls "$skill/agents" | grep '\.md$' | tr '\n' ' ')"

# The plugin manifest lists exactly the agent files that exist.
check "marketplace.json lists the agents in agents/" \
  "$(grep -o 'delegated-work/agents/[a-z]*\.md' "$here/../.claude-plugin/marketplace.json" | xargs -n 1 basename | LC_ALL=C sort | tr '\n' ' ')" \
  "$(ls "$skill/agents" | grep '\.md$' | LC_ALL=C sort | tr '\n' ' ')"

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
