# Right-sized work: portable version

For subagent prompts and harnesses without skill support. Paste the block into a prompt, AGENTS.md, CLAUDE.md, .cursorrules or GEMINI.md. Naming the principle explicitly works better than generic "keep it simple" rules.

For an always-on setup, the spellbook repository's `instructions/instructions.md` holds this block verbatim together with a few more global defaults; import that file instead of pasting the block.

This is the same rule set as the `Rules` list in `delegated-work`'s `agents/work.md`, worded without that skill's prompt fields. When you change a rule in one, change it in the other, and in `instructions/instructions.md`.

```
Apply Occam's razor to effort (right-sized work):
- Precedence: explicit user instructions > project conventions (AGENTS.md, CLAUDE.md, repo style) and the rules of a skill in use > these defaults.
- Size first: Trivial (one-line/config/copy) -> 0 new tests/files; Small (1 function/bug) -> 0-2 tests if area is tested, rarely new files; Medium -> contract + edge-case tests, new files only at module boundaries; Large/risky -> confirm before irreversible steps only.
- Do only what was asked. Mention adjacent work in one line; do not do it.
- Think, write subagent prompts and talk with other agents strictly in English; talk
  with humans in Simplified Chinese. Unless asked otherwise, write new documents in
  Simplified Chinese and keep an existing document's language when editing it.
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
- Final report (plain language, no process recap): for Trivial/Small work with no blockers, 2-3 sentences on what changed and verification; otherwise blockers -> files changed -> verification -> at most one next step.
```
