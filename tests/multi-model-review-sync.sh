#!/usr/bin/env bash
# Checks that multi-model-review stays in sync with what it shares: its copy of
# hc-wait.py matches delegated-work's (tests/delegated-work-hc-wait.sh
# tests that one), the plugin manifest lists the skill, and the sections
# delegated-work cites from it exist.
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

if cmp -s "$skills/multi-model-review/scripts/hc-wait.py" "$skills/delegated-work/scripts/hc-wait.py"; then
  same=yes
else
  same=no
fi
check "hc-wait.py matches delegated-work's copy" "$same" yes

check "marketplace.json lists the skill" \
  "$(grep -c '"./skills/multi-model-review"' "$here/../.claude-plugin/marketplace.json")" 1

check "SKILL.md disables model invocation" \
  "$(grep -c '^disable-model-invocation: true$' "$skills/multi-model-review/SKILL.md")" 1

check "Codex policy disables implicit invocation" \
  "$(grep -c 'allow_implicit_invocation: false' "$skills/multi-model-review/agents/openai.yaml")" 1

# delegated-work hands its multi-model review to this skill and cites its
# sections as: multi-model-review's "<section>". Each must be a heading here.
cited=$(grep -o "multi-model-review's \"[^\"]*\"" "$skills/delegated-work/SKILL.md" | cut -d '"' -f 2 | LC_ALL=C sort -u)
check "delegated-work cites sections of this skill" "$([ -n "$cited" ] && echo yes || echo no)" yes
while IFS= read -r section; do
  check "cited section exists: $section" \
    "$(grep -cxF "## $section" "$skills/multi-model-review/SKILL.md")" 1
done <<< "$cited"

# delegated-work offers the saved reviewer set, so both name the same file.
saved_set='$HOME/.cache/multi-model-review/reviewers.json'
for name in multi-model-review delegated-work; do
  check "$name names the saved reviewer set" \
    "$(grep -qF "$saved_set" "$skills/$name/SKILL.md" && echo yes || echo no)" yes
done

# Both skills keep a references/herdr.md so that each installs alone. This prints
# the text the two must share, with the differences that belong to each skill
# evened out: worker or reviewer, the exchange directory, the report field, the
# first message, and the reviewer mark in the launch environment. The command
# comments and the "Every harness can write the repository" item differ on purpose.
shared_herdr() {
  sed -e 's/ MMR_ROLE=reviewer//' \
      -e 's/Reviewer/Worker/g' -e 's/reviewer/worker/g' \
      -e 's#[$]HOME/[.]cache/multi-model-review#<cache>#g' \
      -e 's#[$]HOME/[.]cache/delegated-work/herdr#<cache>#g' \
      -e 's#~/[.]cache/multi-model-review#<cache>#g' \
      -e 's#~/[.]cache/delegated-work/herdr#<cache>#g' \
      -e 's/<repo-root>/<root>/g' \
      -e 's/`UNVERIFIED`/`BLOCKERS`/' \
      -e 's/, or an alias such as `opus`[.]$/./' "$1" |
  awk '
    /^   ```sh/ { in_commands = 1; next }
    /^   ```/ { in_commands = 0; next }
    in_commands { if ($0 !~ /^ *#/ && $0 !~ /"Read <dir>\//) print; next }
    /^   Model IDs:/ || /^   - `[34]`:/ { print; next }
    /^## / { section = $0; next }
    section == "## Blocked workers" { print }
    section == "## Requirements and limits" && !/^- Every harness can write the repository/ { print }
  '
}
ours=$(shared_herdr "$skills/multi-model-review/references/herdr.md")
theirs=$(shared_herdr "$skills/delegated-work/references/herdr.md")
check "herdr.md has shared text" "$([ "$(printf '%s\n' "$ours" | wc -l)" -ge 20 ] && echo yes || echo no)" yes
if [ "$ours" = "$theirs" ]; then
  same=yes
else
  same=no
  diff <(printf '%s\n' "$theirs") <(printf '%s\n' "$ours") | sed 's/^/     /'
fi
check "herdr.md shared text matches delegated-work's" "$same" yes

exit "$failed"
