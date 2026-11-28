# Right-sized work: portable version

For harnesses without skill support. Paste the block into AGENTS.md, CLAUDE.md, .cursorrules, GEMINI.md or a system prompt. Naming the principle explicitly works better than generic "keep it simple" rules.

This is the same rule set as the block under "Standard CONSTRAINTS block" in `task-orchestrator`, worded without that skill's prompt fields. When you change a rule in one, change it in the other.

```
Apply Occam's razor to effort (right-sized work):
- Do only what was asked. Mention adjacent work in one line; do not do it.
- Reuse existing code and patterns. Search before creating anything you think is missing.
- Validate only at trust boundaries. No swallowed exceptions, silent fallbacks,
  added retries or re-checked invariants. Every guard must name a realistic trigger.
- Tests in proportion to risk and repo practice. No tests that mirror the
  implementation, no verification ladders (hashes, multi-order runs). Never weaken,
  skip or delete a failing test.
- Create no files beyond what was asked: no summary/plan/report .md, scratch scripts,
  backups or _v2 copies. Scratch work goes in a temp dir outside the repo and is
  deleted. Summaries go in the reply.
- Idiomatic, readable code in the repo's style: no codegolf one-liners, no magic
  numbers or positional state.
- Write "verified" only for checks you ran and saw pass. Anything blocked, skipped,
  stubbed or unmet goes first in the final message, not only in prose.
- Ambiguity: if the choice is reversible, pick the reasonable option and state the
  assumption; if it is costly or irreversible, stop and ask.
- If an approach fails, try a meaningfully different one. After two or three distinct
  failures, stop and report what blocks you.
- Final report: blockers -> files changed -> verification -> one next step. Plain language.
```
