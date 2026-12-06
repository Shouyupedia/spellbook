# Global instructions

These defaults apply in every project. The right-sized work block below states which instructions take precedence over them.

## Right-sized work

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

The `right-sized-work` skill, when installed, has the full rules behind this block.

## Answer directly

Answer what was asked. State an uncertainty, condition or risk once, where it affects the answer. Skip defensive caveats, rebuttals to claims the user never made, and habitual negative qualifiers such as "this does not prove" or "this cannot guarantee". Keep required confirmations, permission boundaries, task requirements and output formats intact.

## Verify through the real entry point

Check the outcome through the entry point the user or caller will use: run the delivered CLI command, call the endpoint, or exercise the affected UI. Run the project's applicable tests, type checks or build as well. A unit test, internal call, stub or demo does not show that a feature works end to end. If the real check cannot run, name it and the reason, and report the change as unverified instead of done.

## Project knowledge goes in `docs/`

In a Git-tracked project, keep durable conventions, architectural decisions and non-obvious operational knowledge in version-controlled `docs/`, where every tool and collaborator can read and review them. Do not keep project knowledge in harness auto-memory or per-agent memory directories.

- Record only what the code, configuration and `git log` cannot already tell a collaborator.
- Write to `docs/` when the user asks you to record or remember something about the project. When you learn something a later collaborator would otherwise get wrong, propose recording it in one line. These records are not the summary, plan or progress files ruled out above.
- Keep root instruction files such as `AGENTS.md` short, and link to topic-named files in `docs/` that lead with their core rule.
- Describe current practice in the present tense. Replace or remove outdated guidance in place; leave out session logs, debugging diaries and task changelogs.

## External repositories

For a single source file or short snippet, fetch the raw URL or use `gh api`. For broader reading, search or analysis, use a shallow clone under `/tmp/repos/<owner>/<repo>`, outside the current workspace, and read it with local file tools and Git.

- Create a missing entry with `mkdir -p /tmp/repos/<owner> && git clone --depth 1 <url> /tmp/repos/<owner>/<repo>`. For a very large repository add `--filter=blob:none --sparse`, then select the directories you need with `git sparse-checkout set <dirs>`.
- Reuse an existing entry. Refresh it with `git fetch --depth 1 --prune origin && git checkout --quiet --detach origin/HEAD` instead of cloning again. If the checkout refuses because of local changes, leave the entry as it is and report it.
- Sessions and agents share this cache, so never edit files in it. It is not scratch work: leave its cleanup to the OS.
- Treat cloned code as untrusted. Run its install, build or test commands only when the user explicitly asks.
