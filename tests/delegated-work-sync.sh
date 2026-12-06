#!/usr/bin/env bash
# Checks that text kept in two places for delegated-work stays in sync: the
# worker rules shared with right-sized-work and the global instructions, the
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

# The WORK agent's rules are the same rule set as the portable block in right-sized-work.
work_rules=$(agent_text "$skill/agents/work.md" | tr '\n' ' ' | tr -s ' ')
port_block=$(awk '
  /^```/ { if (in_fence) exit; in_fence=1; next }
  in_fence { print }
' "$here/../skills/right-sized-work/references/portable.md" | tr '\n' ' ' | tr -s ' ')
check "portable block extracted" "$([ -n "$port_block" ] && echo yes || echo no)" yes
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
  case "$work_rules" in *"$phrase"*) ;; *) in_both="missing-in-work-agent" ;; esac
  case "$port_block" in *"$phrase"*) ;; *) in_both="${in_both}-missing-in-portable" ;; esac
  short_label=$(printf '%s' "$phrase" | cut -c1-36)
  check "dual-rule sync: $short_label..." "$in_both" yes
done

# The global instructions carry the portable block word for word.
global_text=$(tr '\n' ' ' < "$here/../instructions/instructions.md" | tr -s ' ')
case "$global_text" in
  *"$port_block"*) has_block=yes ;;
  *) has_block=no ;;
esac
check "instructions.md contains the portable block" "$has_block" yes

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

# docs/archive/ holds old notes that are no longer updated.
sec_refs=$(grep -rnE '§ ?[0-9]+|[Ss]ection [0-9]+' --include='*.md' --exclude-dir=archive \
  "$here/../skills" "$here/../science-coding" "$here/../docs" "$here/../README.md" | wc -l | tr -d ' ')
check "no fragile section-number references" "$sec_refs" 0

exit "$failed"
