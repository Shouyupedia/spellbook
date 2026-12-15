#!/usr/bin/env bash
# Checks the texts that multi-agent-cowork and multi-model-review each keep a copy
# of, so that each skill installs alone (AGENTS.md, "Files kept in sync"):
# hc-wait.py, the path of the saved reviewer set, the harness choices, the
# fix-round limits, the tree fingerprint command, and the shared parts of
# references/herdr.md. tests/multi-agent-cowork-hc-wait.sh tests hc-wait.py itself,
# and tests/skills-layout.py checks the sections one skill cites from the other.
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

if cmp -s "$skills/multi-model-review/scripts/hc-wait.py" "$skills/multi-agent-cowork/scripts/hc-wait.py"; then
  same=yes
else
  same=no
fi
check "hc-wait.py matches multi-agent-cowork's copy" "$same" yes

# multi-agent-cowork offers the saved reviewer set, so both name the same file.
saved_set='$HOME/.cache/multi-model-review/reviewers.json'
for name in multi-model-review multi-agent-cowork; do
  check "$name names the saved reviewer set" \
    "$(grep -qF "$saved_set" "$skills/$name/SKILL.md" && echo yes || echo no)" yes
done

# Both skills offer the same models, efforts and harnesses, and both stop
# autonomous fixing at the same limit. Each line must appear in both files.
while IFS= read -r line; do
  for name in multi-model-review multi-agent-cowork; do
    check "$name has the shared line: ${line:0:44}" \
      "$(grep -cF -- "$line" "$skills/$name/SKILL.md")" 1
  done
done <<'LINES'
Read `$HOME/.cache/multi-model-review/reviewers.json` before offering a saved set. It must be a JSON list of at least two reviewers, each with a nonempty model and effort and a supported harness: `{"model": "<model>", "effort": "<effort>", "harness": "<agy|claude|codex|pi>"}`. Ignore incomplete or invalid sets. Show every model, effort and harness in the option; reuse them only if the user picks it.
Ask separately for the model, reasoning effort and harness. Skip only answers the user already gave. Never infer the harness from the model or copy settings from another role or reviewer.
- Model options: the session's model and candidates from installed tools (`agy models`, Claude Code's `/model` picker or aliases such as `sonnet` and `opus`, `codex debug models`, `pi --list-models`). Allow a custom ID. For Magpie models in agy, list candidates with `magpie agy run models` (see "Model IDs" in [references/herdr.md](references/herdr.md)).
- Effort options: `high`, `low`, `medium`, `xhigh`, or another supported level.
- Harness options: offer installed tools only, explaining their permissions. If only one is installed, ask the user to confirm it.
| `agy` | `--dangerously-skip-permissions` approves all tool requests |
| `claude` | Claude Code uses `--permission-mode auto` to review tool requests; relay any prompts to the user |
| `codex` | `--approve-for-me` routes approval requests to automatic review in the workspace-write sandbox |
| `pi` | Use Pi's own settings |
**Fix autonomously**: fix rounds in a row with no round report between them, under the limit below.
Autonomous fixing runs at most 3 fix rounds in a row.
A new request to fix autonomously starts a new count.
LINES

# Both skills record the commit, the staged tree and the working tree with the
# same command. Only the name of the temporary index differs.
tree_command() {
  awk '/^ *```sh/ { block = ""; in_block = 1; next }
       /^ *```/ { if (in_block && block ~ /write-tree/) printf "%s", block; in_block = 0; next }
       in_block { sub(/^ +/, ""); block = block $0 "\n" }' "$1" |
  sed -e 's/snap[.]index/fp.index/g'
}
ours=$(tree_command "$skills/multi-model-review/SKILL.md")
theirs=$(tree_command "$skills/multi-agent-cowork/SKILL.md")
check "tree fingerprint command found" "$([ "$(printf '%s\n' "$ours" | wc -l)" -ge 3 ] && echo yes || echo no)" yes
check "tree fingerprint command matches multi-agent-cowork's" "$([ "$ours" = "$theirs" ] && echo yes || echo no)" yes

# Both skills keep a references/herdr.md so that each installs alone. This prints
# the text the two must share, with the differences that belong to each skill
# evened out: worker or reviewer, the exchange directory, the report field, the
# first message, and the reviewer mark in the launch environment. The command
# comments and the "Every harness can write the repository" item differ on purpose.
shared_herdr() {
  sed -e 's/ MMR_ROLE=reviewer//' \
      -e 's/Reviewer/Worker/g' -e 's/reviewer/worker/g' \
      -e 's#[$]HOME/[.]cache/multi-model-review#<cache>#g' \
      -e 's#[$]HOME/[.]cache/multi-agent-cowork/herdr#<cache>#g' \
      -e 's#~/[.]cache/multi-model-review#<cache>#g' \
      -e 's#~/[.]cache/multi-agent-cowork/herdr#<cache>#g' \
      -e 's/<repo-root>/<root>/g' \
      -e 's/`UNVERIFIED`/`BLOCKERS`/' "$1" |
  awk '
    /^   ```sh/ { in_commands = 1; next }
    /^   ```/ { in_commands = 0; next }
    in_commands { if ($0 !~ /^ *#/ && $0 !~ /"Read <dir>\//) print; next }
    /^   - `[34]`:/ { print; next }
    /^   Give the tool call that runs a wait/ { print; next }
    /^## / { section = $0; next }
    section == "## Model IDs" || section == "## Blocked workers" { print }
    section == "## Requirements and limits" && !/^- Every harness can write the repository/ { print }
  '
}
ours=$(shared_herdr "$skills/multi-model-review/references/herdr.md")
theirs=$(shared_herdr "$skills/multi-agent-cowork/references/herdr.md")
check "herdr.md has shared text" "$([ "$(printf '%s\n' "$ours" | wc -l)" -ge 20 ] && echo yes || echo no)" yes
if [ "$ours" = "$theirs" ]; then
  same=yes
else
  same=no
  diff <(printf '%s\n' "$theirs") <(printf '%s\n' "$ours") | sed 's/^/     /'
fi
check "herdr.md shared text matches multi-agent-cowork's" "$same" yes

exit "$failed"
