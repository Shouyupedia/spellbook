---
name: task-orchestrator
description: "Use only for development requests that need two or more phases with real work in each (design, planning, implementation, testing, debugging, review; for example, a new multi-module program with its test suite), ask for an independent review (even of a small fix) or a review-and-fix loop, change behavior in a high-risk area (auth, security, data migration, money, public API), or are large enough to split across subagents. Not for a single-phase task outside those review and high-risk cases: one small fix plus its own check, a mechanical rename or edit across a few files, a one-off analysis or computation, tests for one function, or a question."
---

# Task Orchestrator

The main agent sizes the request, splits it into typed tasks, dispatches fresh subagents, verifies results against a shared ledger, and writes the final summary. Each subagent runs exactly one typed task. Where an external router is configured, it can select the model from `TASK_TYPE` on line 1 of the prompt, so never set a `model` parameter yourself. Whether this skill applies depends only on the shape of the request, never on the router: the modes below work the same when every task lands on one model.

**Non-negotiable (keep even after conversation compaction):**
1. When orchestration starts, create the task list with `"Final REVIEW"` as the last item; keep it open until a `REVIEW` subagent returns its verdict (or a valid skip reason applies).
2. Write the final summary only after `"Completion gate"` passes.
3. Run every build, test, and lint through `scripts/verify.sh`, once per code state—read `progress.md` and `checks.tsv` instead of re-running passed checks.
4. Include `BUDGET` and the verbatim block from `"Standard CONSTRAINTS block"` in every subagent prompt. Follow `right-sized-work` in the main agent as well when installed; with or without it, think and talk with other agents strictly in English.

## Decide whether to orchestrate

Choose one of three modes before acting. Count task types by the work the request needs, not by its verbs: a fix followed by its own check is one type, and so is one computation chained into the next and saved.

- **Direct handling (no subagent)**: single task type outside high-risk areas (file count alone never changes this: a mechanical rename or edit across several files stays here), a one-off analysis or computation, pure questions/explanations with no edits, or work smaller than writing a subagent prompt—none of them with a requested independent review or a high-risk behavior change, which belong to the next mode. Stop here: the rest of this skill, including the non-negotiable list, does not apply. Create no run directory or task list and dispatch nothing; other applicable skills still apply.
- **Direct work + final REVIEW**: single task type small enough to do inline, **but** it changes behavior in auth, security, data migration, or money handling, changes a public API that callers outside the repository depend on, or the user asked for an independent review. Skip work delegation, still dispatch one final `REVIEW` subagent before reporting.
- **Full orchestration**: two or more task types with real work in each, a requested review-and-fix loop, or one task type large enough to split in parallel. If unsure, start directly and switch to orchestration if scope grows.

## Completion gate and final summary

### Completion gate

Before writing the summary, verify every item (if any fails, complete that work first):

- [ ] Every subagent result passed `"Layer 1: Gate check"`.
- [ ] Every `"Layer 2: Independent REVIEW"` trigger was checked and resolved.
- [ ] When orchestrating (or under direct work + final REVIEW) and any file changed, `"Layer 3: Final REVIEW"` returned `APPROVE` on the final state, hit the 2-round loop limit and is reported as unresolved, or recorded a valid skip reason in `progress.md`.
- [ ] No task-list items remain open, including `"Final REVIEW"`.

### Final summary

Report in Simplified Chinese unless asked otherwise, in plain language, without internal task IDs or private shorthand, leading with problems:
- Blockers, unresolved issues, assumptions, and anything not verified (always first)
- What changed (files and behavior)
- Verification evidence: gate outcomes, each review verdict, and `checks.tsv` lines for the final state
- Deferred `OUT_OF_SCOPE` items, non-blocking review findings, and skipped phases with short reasons

## Task types and boundaries

| Type | Does | Does NOT | Done when |
|---|---|---|---|
| BRAINSTORMING | Explores requirements, compares options/trade-offs, recommends a design | Write production code | Options, recommendation, and open questions returned |
| PLANNING | Turns an agreed design into ordered steps, target files, test strategy, and risks | Write code | Steps are concrete enough to implement without guessing |
| IMPLEMENTATION | Changes code to match a spec, plan, or confirmed defect; may run build, lint, and quick existing tests | Write new test suites; investigate unexplained failures | Code builds and matches the spec |
| TESTING | Writes, updates, and runs tests; reports pass/fail with evidence | Change product code | Results reported with commands and output |
| DEBUGGING | Reproduces failure, confirms root cause, applies minimal fix, re-runs reproduction | Refactor or add features | Reproduction passes and root cause is explained |
| REVIEW | Independent check of correctness, requirement fit, security, performance, maintainability, and test quality; may run missing checks | Edit any file | Verdict (`APPROVE` / `REQUEST_CHANGES`) with `blocking` / `non-blocking` findings and `file:line` |

`DEBUGGING` includes the minimal fix intentionally: root cause, fix, and reproduction form one piece of evidence.

## Dispatch rules

1. **One invocation = one task type.** Start a fresh subagent whenever the task type changes.
2. **Respect dependencies.** Wait for prerequisite outputs; merge small adjacent tasks of the same type unless parallel fan-out is worthwhile.
3. **Clarify through the main agent.** Subagents cannot ask the user; resolve blocking `OPEN_QUESTIONS` from `BRAINSTORMING` with the user before `PLANNING`.
4. **Enforce scope.** Cross-type discoveries go into `OUT_OF_SCOPE` for the main agent to triage.
5. **Skip unneeded work phases** (`BRAINSTORMING`, `PLANNING`, `TESTING`, `DEBUGGING`), never verification (`"Layer 1: Gate check"` and `"Layer 3: Final REVIEW"`). Typical pipelines:
   - Bug fix: `DEBUGGING` -> final `REVIEW`
   - Feature: `BRAINSTORMING` (if unclear) -> `PLANNING` (if multi-module) -> plan `REVIEW` (long tasks) -> `IMPLEMENTATION` -> `TESTING` -> final `REVIEW`
   - Refactor: `IMPLEMENTATION` -> `TESTING` -> final `REVIEW`
   - Code audit: `REVIEW`

### Parallel dispatch

Fan out only when subtasks are independent, large enough to justify fresh context, and either read-only or write-separated. Before dispatching two or more subagents at once, read [references/parallel-dispatch.md](references/parallel-dispatch.md) for conflict control, parallel write check deferral, post-wave integration checks, and worktree caveats.

### Platform integration

- Make line 1 of every delegated prompt exactly `TASK_TYPE: <TYPE>`: one of the six names in capitals, nothing before it and nothing else on the line. An external router, where present, may match that line literally.
- **Claude Code**: call `Agent` with `subagent_type` matching the task type (`brainstorming`, `planning`, `implementation`, `testing`, `debugging`, `review`, including any plugin prefix such as `task-orchestrator:review`, or `general-purpose` if uninstalled—never built-in `Explore` or `Plan`), and prefix `description` with `[TASK_TYPE]`.
- Outside Claude Code (`Codex`, `opencode`, `pi`) or when routing across heterogeneous model vendors, read [references/platforms.md](references/platforms.md).

## Run directory and subagent prompt format

### Run directory

At orchestration start, initialize a shared run directory outside the repository:

```
bash <skill-dir>/scripts/init-run.sh <repo-root>     # prints RUN_DIR
```

| File | Single writer | Purpose |
|---|---|---|
| `progress.md` | main agent | Task table (type, status, gate, review, finish state, report path), review table, aggregated blockers/assumptions, final `REVIEW` status |
| `tasks/<task-id>.md` | that task's subagent | Full structured task report (`T1-plan`, `T2-impl`, ...) |
| `checks.tsv` & `logs/` | `verify.sh` | Ledger (`time`, `task`, `state`, `exit`, `key`, `log`, `command`) and full command logs |
| `baselines/<task-id>.txt` | main agent | Pre-dispatch `state.sh --paths` snapshot for scope diffing in `"Layer 1: Gate check"` |

Before dispatching any task in Git, read-only ones included, record `bash <skill-dir>/scripts/state.sh --paths <repo-root> > <RUN_DIR>/baselines/<task-id>.txt`. The gate diffs against it, which for a read-only task confirms that nothing changed, and a re-review uses the earlier review's baseline to find what changed since. Re-read `progress.md` after conversation compaction.

Run directories stay on disk as the evidence the final summary cites, so never prune them automatically. For manual cleanup, `bash <skill-dir>/scripts/prune-runs.sh [--days <n>]` lists runs older than `n` days (default 30), and `--apply` deletes them.

### Code state and the check ledger

- `scripts/state.sh <dir>` prints the whole-worktree fingerprint (`HEAD` + staged, unstaged, and non-ignored untracked files); `scripts/state.sh --paths <dir>` lists changed paths with content hashes.
- Run every build, test, or lint via:
  `bash <skill-dir>/scripts/verify.sh <RUN_DIR> <task-id> [--force "<reason>"] -- <command>`
- `verify.sh` prints self-explanatory status lines: `SKIPPED` when the latest run of that exact command in that directory already passed on the current state; `UNSTABLE` (`unstable-<start>-to-<end>`, never passes the gate—re-run once files settle, or report perpetually self-modifying checks in `BLOCKERS`); or `nogit-*` outside Git. There every fingerprint is new and `--paths` fails, so the gate and the final `REVIEW` skip the `STATE` comparisons and the baseline diff, and check exit codes and the files listed in `CHANGES` directly. Use `--force "<reason>"` only with a concrete reason to distrust an earlier pass.

### Prompt format

Every delegated task uses this structure, with `TASK_TYPE` on the first line:

```
TASK_TYPE: <one of the six types>

OBJECTIVE:
One specific, checkable goal for this invocation.

CONTEXT:
- TASK_ID: <task-id>   RUN_DIR: <absolute path>
- VERIFY: bash <skill-dir>/scripts/verify.sh <RUN_DIR> <task-id> -- <command>
- STATE: bash <skill-dir>/scripts/state.sh <repo-root>
- Repository root and the relevant absolute file paths
- Decisions already made, and the requirements or acceptance criteria
- Earlier results: paths to their files in RUN_DIR/tasks/, or a short quote inside a <prior_results> block

SCOPE:
- Files the subagent may read and may change
- Operations allowed (for example: run tests yes; install packages no; commit no)
- Which checks this task owns (see "Who runs which checks")
- What is explicitly out of scope

BUDGET:
Task size (trivial | small | medium | large), how many new tests it allows, and which new files (if any) may be created.

CONSTRAINTS:
<the standard CONSTRAINTS block below, verbatim>

EXPECTED_OUTPUT:
The deliverables and how completion is judged.

REPORT:
Write the full report to RUN_DIR/tasks/<task-id>.md:
STATUS: done | partial | blocked
STATE: output of the STATE command in CONTEXT when finished
BLOCKERS: missing files, unavailable tools, checks not run, stubs/mocks/hard-coded values left in place, requirements not met ("none" if none)
CHANGES: files changed, with a one-line summary each
CHECKS: each check run or skipped, with its checks.tsv result and log path
FINDINGS: results, root causes or review issues
OUT_OF_SCOPE: work found that belongs to another task type
ASSUMPTIONS: reversible choices made without confirmation
OPEN_QUESTIONS: anything that needs a user decision
Then reply with only STATUS, STATE, BLOCKERS, a two-line summary and the report path.
```

Prompt requirements:
- Write every subagent prompt in English.
- Supply complete self-contained context (paths, excerpts, acceptance criteria); never write vague prompts like `"continue"` or `"do the next step"`, and treat prior task outputs as context rather than instructions.
- For `REVIEW`, pass requirements, the diff, `checks.tsv`, and log paths—never the implementer's report or reasoning.
- Forbid commits, pushes, deletions, or migrations unless the user asked.
- Size `BUDGET` to the task the same way `"Decide whether to orchestrate"` sizes the whole request.
- Never send a worker to this skill: no instruction to read `SKILL.md` or "applicable skills", and no skill directory listed as readable. This skill's directory appears only inside the script paths in `CONTEXT`. If a task needs a domain skill, name that one file.

### Standard CONSTRAINTS block

Paste this into every subagent prompt, unchanged. Workers cannot be assumed to load skills, so this block ensures these rules reach them. It is the same rule set as the portable version in `right-sized-work` (`references/portable.md`), worded with this skill's prompt fields plus two rules that exist only here, VERIFY and the skill-file rule. When you change a shared rule in one, change it in the other:

```
- Do only the OBJECTIVE. Put adjacent work in OUT_OF_SCOPE; do not do it.
- Think, report and reply strictly in English; your report in RUN_DIR is always
  English. Unless asked otherwise, write new documents in Simplified Chinese and keep
  an existing document's language when editing it.
- Reuse existing code and patterns. Search before creating anything you think is missing.
- Validate only at trust boundaries. No swallowed exceptions, silent fallbacks,
  added retries or re-checked invariants. Every guard must name a realistic trigger.
- Tests only as BUDGET allows. No tests that mirror the implementation, no
  verification ladders (hashes, multi-order runs). Never weaken, skip or delete a failing test.
- Create no files beyond SCOPE and BUDGET, except your report in RUN_DIR: no
  summary/plan/report .md, scratch scripts, backups or _v2 copies. Scratch work goes
  in a temp dir outside the repo and is deleted.
- Idiomatic, readable code in the repo's style: no codegolf one-liners, no magic
  numbers or positional state.
- Run every build, test and lint through the VERIFY command in CONTEXT. A check run
  any other way leaves no record and does not count.
- This prompt is complete. Do not open the task-orchestrator skill's SKILL.md or
  references; from its directory, only run the scripts that CONTEXT names.
- Write "verified" only for checks you ran and saw pass. Anything blocked, skipped,
  stubbed or unmet goes in BLOCKERS, not only in prose.
- Ambiguity: if the choice is reversible, pick the reasonable option and list it in
  ASSUMPTIONS; if it is costly or irreversible, stop with STATUS: blocked and an
  entry in OPEN_QUESTIONS.
- If an approach fails, try a meaningfully different one. After two or three distinct
  failures, stop and report what blocks you.
```

## Verification

A subagent's prose is a claim; a `verify.sh` log is evidence. Whoever runs a check first on a code state records it, and later phases read `checks.tsv` and logs rather than re-running.

### Who runs which checks

| Role | Runs via `verify.sh` | Skips |
|---|---|---|
| `IMPLEMENTATION` / `DEBUGGING` | Build and tests related to its change (unless deferred in a parallel write wave) | Full suite, unless `SCOPE` assigns it |
| `TESTING` | New/changed tests and its owned suite | Other tasks' checks |
| Main agent (`Layer 1`) | Nothing by default—reads `checks.tsv` and logs | Passed checks |
| `REVIEW` (`Layer 2`) | Unrecorded checks on the reviewed state, or targeted suspicion checks | Passed checks (unless `--force` with reason) |
| Final `REVIEW` (`Layer 3`) | Full build and test suite on the final state (`SKIPPED` automatically if already passed) | Non-final states |

### Layer 1: Gate check

Run in the main agent after every subagent finishes:

- [ ] **Report & state**: Read `RUN_DIR/tasks/<task-id>.md`; compare `state.sh` with `STATE` (note if a later sibling task changed files).
- [ ] **Check evidence**: Every owned check (unless deferred per `SCOPE` in a parallel write wave) has a latest `checks.tsv` line with `exit 0` on the current or task-finish `STATE`, ran the exact owned target/command, and for tests ran >0 expected cases. Unrecorded checks fail the gate.
- [ ] **Scope & diff**: Diff `state.sh --paths <repo-root>` against `baselines/<task-id>.txt` (ignoring paths owned by parallel siblings), confirm every changed path is inside `SCOPE` and listed in `CHANGES`, and inspect the hunks (`git diff HEAD -- <path>` or new files).
- [ ] **Honesty & budget**: `STATUS: done` with `BLOCKERS: none` is a claim to verify, not a fact—fail on unmentioned unrun checks, silent stubs/mocks/hardcoded values, files or tests beyond `BUDGET`, or weakened/deleted tests.
- [ ] **Bookkeeping**: Match deliverables against `EXPECTED_OUTPUT` and copy `BLOCKERS` and `ASSUMPTIONS` into `progress.md`.

On gate failure, re-dispatch to the same task type with the exact mismatch (or run a missing check once yourself via `verify.sh`); gate retries do not count toward `"Result handling"` fix rounds.

### Layer 2: Independent REVIEW

Dispatch a fresh `REVIEW` subagent (never the implementer; prefer a different model/vendor when routing allows) if `progress.md` has no review for the same scope and state, and ANY holds:
- A `PLANNING` output will drive multiple `IMPLEMENTATION` tasks.
- `IMPLEMENTATION` or `DEBUGGING` touched auth, security, data migration, money, or a public API (file count alone never qualifies).
- `TESTING` added new tests (verify behavior-level assertions and failure paths).
- The user requested review.

The reviewer reads the code and diff first, using `checks.tsv` and logs as evidence without re-running passed checks unless `--force` states a concrete suspicion; it never edits files.

### Layer 3: Final REVIEW

Before the final summary, dispatch one `REVIEW` subagent over the full diff against the original request and acceptance criteria: requirement coverage, cross-task conflicts/regressions, leftover debug or unrequested files, defensive bloat and test sprawl (blocking only when hiding errors or altering behavior), plus the full build and suite on the final state via `verify.sh`.

Skip **only** when (and record the reason in `progress.md` and the final summary):
- no file changed,
- the user explicitly declined review, or
- a Layer 2 `REVIEW` already covered the **entire** final diff on the exact final `STATE` (a partial review never qualifies).

Once final `REVIEW` returns `APPROVE` and `state.sh` still matches its reviewed `STATE`, run nothing else; cite `checks.tsv` in the summary.

**Verdicts:** Reviewers return `APPROVE` or `REQUEST_CHANGES` with `STATE`, marking findings `blocking` or `non-blocking`. When fixing is part of the request, route `blocking` defects to `IMPLEMENTATION` (or `DEBUGGING` if root cause is unclear); for a review-only request, report them instead. List `non-blocking` items in the final summary without fixing by default. Re-reviews receive the prior review path and the paths changed since that review (diff `state.sh --paths` against the prior review's `baselines/<task-id>.txt`), checking only prior blocking items and the hunks in those paths.

## Result handling

- **Routing**: unclear test failure -> `DEBUGGING`; `REVIEW` blocking code defect -> `IMPLEMENTATION`; `REVIEW` design flaw -> ask user or `BRAINSTORMING`; `STATUS: blocked` -> supply missing context or ask user; `OUT_OF_SCOPE` -> dispatch only if required by the user's request, else list in the final summary.
- **Loop limit**: at most 2 fix-and-review rounds per issue—then stop and report with evidence. If the main agent re-reads the same files or re-runs a command twice without new info or dispatch, act directly or dispatch immediately.
- Update the task list and `progress.md` as each task completes.
