#!/usr/bin/env bash
# Checks that multi-model-review stays in sync with what it shares: its copy of
# hc-wait.py matches task-orchestrator's (tests/task-orchestrator-hc-wait.sh
# tests that one), the plugin manifest lists the skill, and the sections
# task-orchestrator cites from it exist.
#
# Usage: bash tests/multi-model-review-sync.sh
# Prints one ok or FAIL line per check, and exits 1 if any check failed.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
skills="$here/../skills"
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

if cmp -s "$skills/multi-model-review/scripts/hc-wait.py" "$skills/task-orchestrator/scripts/hc-wait.py"; then
  same=yes
else
  same=no
fi
check "hc-wait.py matches task-orchestrator's copy" "$same" yes

check "marketplace.json lists the skill" \
  "$(grep -c '"./skills/multi-model-review"' "$here/../.claude-plugin/marketplace.json")" 1

check "SKILL.md disables model invocation" \
  "$(grep -c '^disable-model-invocation: true$' "$skills/multi-model-review/SKILL.md")" 1

check "Codex policy disables implicit invocation" \
  "$(grep -c 'allow_implicit_invocation: false' "$skills/multi-model-review/agents/openai.yaml")" 1

# task-orchestrator hands its multi-model review to this skill and cites its
# sections as: multi-model-review's "<section>". Each must be a heading here.
cited=$(grep -o "multi-model-review's \"[^\"]*\"" "$skills/task-orchestrator/SKILL.md" | cut -d '"' -f 2 | LC_ALL=C sort -u)
check "task-orchestrator cites sections of this skill" "$([ -n "$cited" ] && echo yes || echo no)" yes
while IFS= read -r section; do
  check "cited section exists: $section" \
    "$(grep -cxF "## $section" "$skills/multi-model-review/SKILL.md")" 1
done <<< "$cited"

exit "$failed"
