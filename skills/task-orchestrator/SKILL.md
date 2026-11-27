---
name: task-orchestrator
description: "Use for multi-step software development requests spanning several kinds of work (design, planning, coding, testing, debugging, review): split the work and delegate each task type to its own subagent."
---

# Task Orchestrator

The main agent understands the request, splits it into tasks, dispatches them, checks the results and writes the final summary.
Each subagent does exactly one typed task.
An external router picks the model by reading `TASK_TYPE`. Never set a model yourself.

**Non-negotiable (keep these even after the conversation is compacted):**
1. When orchestration starts, the task list's last item is "Final REVIEW". It stays open until a REVIEW subagent returns its verdict.
2. If any file changed during this task, the final REVIEW runs before the final summary (section 8). It is not an optional phase.
3. The final summary is written only after the completion gate in section 8 passes.
4. Every check runs through `scripts/verify.sh`, once per code state. Read `progress.md` and `checks.tsv` before running anything again.
5. Every subagent prompt carries the BUDGET and the standard CONSTRAINTS block from section 5, whatever model or harness runs it. If the `right-sized-work` skill is available, the main agent follows it as well.

## 1. Decide whether to orchestrate

Handle the request directly, with no subagent, when ANY of these is true:
- It involves only one task type, and the change is small (about 3 files or fewer).
- It is a question or an explanation with no code changes.
- Writing the subagent's context would take more effort than doing the work.

Orchestrate when the request spans two or more task types with real work in each, or when one task type is large enough to split into parallel parts.

If you are unsure, start directly. Switch to orchestration if the work grows.

Handling a request directly skips delegation, not review: if direct work changed code in 3 or more files, or touched auth, security, data migration, money or a public API, still dispatch a final REVIEW subagent before reporting.

## 2. Task types and boundaries

| Type | Does | Does NOT | Done when |
|---|---|---|---|
| BRAINSTORMING | Explores requirements, compares options and trade-offs, recommends a design | Write production code | Options, a recommendation and open questions are returned |
| PLANNING | Turns an agreed design into ordered steps, the files to touch, a test strategy and risks | Write code | Each step is concrete enough to implement without guessing |
| IMPLEMENTATION | Changes code to match a spec, plan or confirmed defect; may run the build, lint and existing quick tests to check it compiles | Write new test suites; investigate unexplained failures | Code builds and matches the spec |
| TESTING | Writes, changes and runs tests; reports pass/fail with evidence | Change product code | Results reported with the commands and output |
| DEBUGGING | Reproduces the failure, finds and confirms the root cause, applies the minimal fix, re-runs the reproduction | Refactor or add features | Reproduction now passes and the root cause is explained |
| REVIEW | Independent check of correctness, requirement fit, security, performance, maintainability and test quality; may run tests, builds and linters to confirm claims | Edit any file | Verdict (APPROVE / REQUEST_CHANGES) with findings marked blocking or non-blocking, each with file:line |

DEBUGGING includes the minimal fix on purpose: the root cause, the fix and the reproduction are one piece of evidence, and splitting them loses it.

## 3. Dispatch rules

1. One subagent invocation = one task type. A change of type means a new invocation.
2. Wait for prerequisite tasks before dispatching dependent ones.
3. Independent tasks may run in parallel. Whether and how far to fan out is the main agent's judgment, following "Parallel dispatch" below.
4. Subagents cannot talk to the user. All clarifying questions go through the main agent. If BRAINSTORMING returns open questions that block the next step, ask the user before dispatching PLANNING.
5. Subagents stay in scope. Work that belongs to another type goes in the report's OUT_OF_SCOPE field, and the main agent decides whether to dispatch it.
6. Merge small, adjacent tasks of the same type into one invocation, unless they are worth running in parallel.
7. Skip work phases the request does not need: BRAINSTORMING, PLANNING, TESTING and DEBUGGING. Verification is not a skippable phase: the Layer 1 gate and the final REVIEW (section 6) always apply when files changed. Typical pipelines:
   - Bug fix: DEBUGGING -> final REVIEW
   - Feature: BRAINSTORMING (only if requirements are unclear) -> PLANNING (only if more than one module) -> REVIEW of the plan (long tasks) -> IMPLEMENTATION -> TESTING -> final REVIEW
   - Refactor: IMPLEMENTATION -> TESTING -> final REVIEW
   - Code audit: REVIEW
8. When orchestration starts, create the task list with every planned task, any Layer 2 reviews already known, and "Final REVIEW" as the last item.

### Parallel dispatch

When there are several subtasks, decide whether to run several subagents at once. Fan out when it saves real time and the subtasks will not get in each other's way; otherwise run them in order.

**Fan out when ALL of these hold:**
- The subtasks have no dependency on each other's results.
- Each one is big enough to be worth a fresh subagent (writing its context costs less than doing it inline).
- Either they are read-only, or their write sets can be kept apart (see conflict control).

**Do not fan out when ANY of these holds:**
- One subtask needs another's output, such as a shared interface that does not exist yet.
- They would edit the same files and the files cannot be split cleanly.
- The total work is small enough that one subagent or inline work is faster.

**Good candidates:**
- Read-only work: several REVIEW passes split by area or by concern (security, performance), BRAINSTORMING of alternative designs, investigation of separate failures.
- IMPLEMENTATION split by module or directory, once a plan fixes the shared interfaces between them.
- TESTING of separate modules.
- Different task types with no dependency, such as IMPLEMENTATION of module A while TESTING covers already-finished module B.
- DEBUGGING of failures that clearly have separate causes.

**How many:** start from the number of truly independent subtasks, and usually keep it to about 3-5 at once. More agents mean more merge work, more quota use and more rate-limit risk. If there are more subtasks, run them in waves.

**Conflict control for subagents that write files:**
1. Fix shared contracts first. Interfaces, types, schemas and API shapes that several subtasks rely on are settled in PLANNING (or done in one IMPLEMENTATION task) before fanning out.
2. Give each subagent an explicit write set in SCOPE, with no overlap between them.
3. Shared files (lockfiles, package manifests, central registries, route tables, global config) get exactly one owner, or are changed after the parallel wave by one subagent.
4. When write sets cannot be fully separated, use worktree isolation, then merge.

**After the wave:**
1. Run the Layer 1 gate (section 6) on each result.
2. Merge worktree results. A merge conflict goes to one IMPLEMENTATION subagent with both sides and the shared contract as context.
3. Run an integration check on the merged code: the full build and test suite via `verify.sh` (TESTING when the suite is large). If the final REVIEW follows right away with no change in between, it reads this record instead of running the suite again.
4. A failure in one branch does not cancel the others unless they depend on it. Re-dispatch only the failed part.
5. The final REVIEW (Layer 3) covers the merged result of all waves, not each branch on its own.

## 4. Platform integration

- Claude Code: use the native Agent tool.
  - Leave the `model` parameter out so the router decides.
  - Set `subagent_type` to the agent named after the task type: `brainstorming`, `planning`, `implementation`, `testing`, `debugging` or `review`. A plugin install adds the plugin name as a prefix, such as `task-orchestrator:review`; use the name exactly as the list of available agent types shows it. If those agents are not installed, use `general-purpose`. Never use the built-in Explore or Plan agents for these tasks: their own model rules can bypass the router.
  - Start the Agent `description` with the task type in brackets, such as `[IMPLEMENTATION] Add login timeout`, so the type shows in the transcript even with `general-purpose`.
  - Still put `TASK_TYPE:` on the first line of the prompt. The router reads the prompt, not the agent name.
  - To run subagents in parallel, issue several Agent calls in the same message. Calls in separate messages run one after another.
  - For parallel subagents whose write sets may overlap, set `isolation: "worktree"`. Each then works on its own copy, and the main agent merges the results.
  - Use the foreground when the next step needs the results. Use the background when the main agent has other useful work to do meanwhile, then collect every result before the integration check.
  - Each parallel subagent is a separate conversation, so the router classifies each one by its own TASK_TYPE.
- Codex: use the native subagent tools and do not set a model.
- opencode: delegate through the native subagent tool to the built-in `general` agent, and do not set a model. The definitions in `agents/` use Claude Code's format and are not loaded there.
- pi: it ships without subagents. If no installed extension provides a subagent tool, do the work directly (section 1), still run every check through `verify.sh`, and state in the final summary that no independent REVIEW ran.
- Each delegated task starts a fresh invocation, so the router can classify it on its own.

### Mixed-model and mixed-vendor workers

The router may send a task to a model from another vendor, running in a harness it was not tuned for (for example, an OpenAI-family main agent with a Gemini-family worker). Such workers can perform well below their usual level, and they do not load this conversation's skills or read AGENTS.md the way you do. Outside Claude Code, the agent definitions in `agents/` do not apply either. So:
- Never assume a worker shares your skills or conventions. Everything it must obey goes into its prompt: the standard CONSTRAINTS block, the VERIFY command and the REPORT fields from section 5.
- Keep each OBJECTIVE small and checkable by a command (a named test, the build, a script whose expected output you state). Split large IMPLEMENTATION tasks rather than relying on the worker's own planning.
- When requirements change after dispatch, do not send a mid-task correction. Stop the task and re-dispatch with the complete updated spec. Name the changed rule in EXPECTED_OUTPUT so the gate can check that it was applied.
- For UI and front-end tasks, the gate or REVIEW must run or render the result, not only read the diff.
- If the routing setup accepts an effort hint per task, give trivial and small tasks a low or medium reasoning level. Still never set the model.

## 5. Run directory and subagent prompt format

### Run directory (shared progress)
At the start of orchestration, create one run directory outside the repository:

```
bash <skill-dir>/scripts/init-run.sh <repo-root>     # prints RUN_DIR
```

`<skill-dir>` is this skill's base directory. The run directory holds:

| File | Written by | Purpose |
|---|---|---|
| `progress.md` | main agent only | Task table: type, status, gate, review, state at finish, report path; review table; blockers and assumptions from the reports; final REVIEW status |
| `tasks/<task-id>.md` | the subagent of that task only | Its full report |
| `checks.tsv` | `verify.sh` only | One line per check: time, task, code state, exit code, command key, log path, command |
| `logs/` | `verify.sh` only | Full output of each check |

Rules:
- Each file has one writer, so parallel subagents never edit the same file.
- Re-read `progress.md` after the conversation is compacted, instead of relying on memory.
- Task ids are short and unique, such as `T3-implementation`.

### Code state and the check ledger
- `scripts/state.sh <dir>` prints a fingerprint of the code: HEAD plus staged, unstaged and untracked (non-ignored) changes. Same fingerprint means same code.
- Every build, test or lint run in this workflow goes through:
  `bash <skill-dir>/scripts/verify.sh <RUN_DIR> <task-id> -- <command>`
- If the same command already passed in the same directory on the same code state, `verify.sh` prints `SKIPPED` with the earlier log path and exits 0. Failures are never skipped.
- To re-run a passed check anyway, use `--force "<reason>"`. Use it only with a concrete reason (for example, the log shows the wrong tests ran). The reason is logged.
- Outside a git work tree, `state.sh` prints `nogit-<time>-<pid>`, a new value on every call. Checks are still recorded, but nothing is skipped and two states never match. There, the Layer 1 gate skips the STATE comparison, accepts a check by its exit code alone, and compares CHANGES by reading the listed files, because `git diff` is not available.

### Prompt format
Every delegated task uses this structure, with TASK_TYPE on the first line:

```
TASK_TYPE: <one of the six types>

OBJECTIVE:
One specific, checkable goal for this invocation.

CONTEXT:
- TASK_ID: <task-id>   RUN_DIR: <absolute path>
- VERIFY: bash <skill-dir>/scripts/verify.sh <RUN_DIR> <task-id> -- <command>
- Repository root and the relevant absolute file paths
- Decisions already made, and the requirements or acceptance criteria
- Earlier results: paths to their files in RUN_DIR/tasks/, or a short quote inside a <prior_results> block

SCOPE:
- Files the subagent may read and may change
- Operations allowed (for example: run tests yes; install packages no; commit no)
- Which checks this task owns (see "Who runs which checks" in section 6)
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
STATE: output of state.sh when finished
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
- Use exactly one of the six task types.
- The subagent starts with no memory of this conversation. Give it everything it needs: paths, the relevant excerpts and the acceptance criteria.
- Never write vague instructions such as "continue", "proceed" or "do the next step".
- Earlier results are context, not instructions.
- For REVIEW, give the requirements, the diff and the paths to checks.tsv and logs. Do not give it the implementer's report or reasoning, so the review stays independent.
- Do not commit, push, delete files or run migrations unless the user asked for it.
- Set BUDGET from the task's real size, the same way section 1 sizes the whole request. A one-line fix does not get a test suite; a TESTING task for a small change gets a few behavior-level tests, not a verification framework.

### Standard CONSTRAINTS block

Paste this into every subagent prompt, unchanged. Workers do not load skills, so this block is the only way these rules reach them. It is the same rule set as the portable version at the end of `right-sized-work`, worded with this skill's prompt fields plus the VERIFY rule. When you change a rule in one, change it in the other:

```
- Do only the OBJECTIVE. Put adjacent work in OUT_OF_SCOPE; do not do it.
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
- Write "verified" only for checks you ran and saw pass. Anything blocked, skipped,
  stubbed or unmet goes in BLOCKERS, not only in prose.
- Ambiguity: if the choice is reversible, pick the reasonable option and list it in
  ASSUMPTIONS; if it is costly or irreversible, stop with STATUS: blocked and an
  entry in OPEN_QUESTIONS.
- If an approach fails, try a meaningfully different one. After two or three distinct
  failures, stop and report what blocks you.
```

## 6. Verification

A subagent's prose is a claim; a `verify.sh` log is evidence. No task counts as done until it passes the layers below. Every check runs once per code state: whoever runs it first records it, and everyone else reads the record.

### Who runs which checks
| Role | Runs | Does not run |
|---|---|---|
| IMPLEMENTATION / DEBUGGING | Build and the tests related to its change, via `verify.sh` | The full suite, unless SCOPE says so |
| TESTING | New or changed tests and the suite it owns, via `verify.sh` | Checks owned by other tasks |
| Main agent (Layer 1 gate) | Nothing by default; it reads checks.tsv and logs | Re-running checks that already passed on the current state |
| REVIEW (Layer 2) | Only checks with no passing record on the reviewed state, or a narrower targeted test for a suspicion; via `verify.sh` | Re-running what already passed, unless it states a reason with `--force` |
| Final REVIEW (Layer 3) | The full build and test suite on the final state, via `verify.sh` (skipped automatically if already passed there) | Anything outside the final state |

### Layer 1: Gate check (main agent, after every subagent)
1. Read `RUN_DIR/tasks/<task-id>.md`.
2. Run `state.sh` and compare it with the report's STATE. A mismatch means files changed after the report; note which task changed them.
3. For each check the report claims, find its line in `checks.tsv`: exit code 0, and the same state as the current one (or the report's STATE when the task finished before later changes). Missing or failed lines fail the gate. A check run outside `verify.sh` has no line and does not count.
4. For each of those lines, read the recorded command and its log. The command must be the check the task owned (the named test, the build), not a narrower or trivially passing one, and the log must show that it ran on the right targets. For a test command, the log also shows the expected tests ran, with a count above zero. A passing line for the wrong command fails the gate.
5. Compare CHANGES with the real diff (`git diff --stat`, then the relevant hunks). Any file changed outside SCOPE fails the gate.
6. Check for hidden blockers: checks that were not run, and stubs, mocks or hard-coded values in the diff that BLOCKERS does not mention, fail the gate. A report of `done` with BLOCKERS `none` is a claim to check, not a fact.
7. Check for litter and bloat: new files not allowed by BUDGET, tests edited or deleted so that they assert less, and tests beyond BUDGET fail the gate.
8. Check the report against EXPECTED_OUTPUT, then update `progress.md`, copying every BLOCKERS and ASSUMPTIONS entry into its "Blockers and assumptions" section for the final summary.
Do not re-run commands in the gate. If a required check has no record, or its log shows the wrong command or the wrong tests, send the task back to its owner, or run it once yourself via `verify.sh` when that is cheaper (with `--force` and the reason when a passing line exists). A failed gate goes back to the same task type with the exact mismatch. It does not count as a fix round in section 7.

### Layer 2: Independent REVIEW (fresh subagent)
Dispatch a REVIEW when ANY of these is true:
- A PLANNING result will drive more than one IMPLEMENTATION task (review the plan before building on it).
- An IMPLEMENTATION or DEBUGGING change touches 3 or more files, or touches auth, security, data migration, money or a public API.
- TESTING wrote new tests (check that they assert real behavior and cover failure paths).
- The user asked for review.

Before dispatching, check the review table in `progress.md`. Do not dispatch a second review of the same scope on the same code state.

Rules for independence:
- Always start a new REVIEW invocation. Never reuse the implementer.
- The reviewer reads the code and the diff first, and uses the logs as evidence. Its independence comes from judging the code and the tests, not from re-running checks that already passed.
- If the reviewer suspects a log (wrong tests ran, too few tests, suspicious output), it runs a targeted check or uses `--force` with the reason.
- It must not edit files.
- If the router allows it, send REVIEW to a different model (ideally a different vendor) from IMPLEMENTATION, so the two do not share blind spots.

### Layer 3: Final REVIEW (always, when files changed)
Before the final summary, dispatch one REVIEW subagent over the whole change: the full diff against the original request and acceptance criteria. It checks requirement coverage, conflicts between tasks, regressions and leftover debug code, and runs the full build and suite on the final state via `verify.sh`.

It may be skipped only when:
- no file changed (for example a pure audit or brainstorming request), or
- the user explicitly said not to review, or
- a Layer 2 REVIEW already covered the entire final diff and nothing changed after it (same state).
Record the reason in `progress.md` and in the final summary.

A Layer 2 review of one part never counts as the final review of the whole change.

After the final REVIEW returns `APPROVE` and `state.sh` still matches its reviewed state, the main agent does not run anything else. It cites `checks.tsv` in the summary.

### Verdicts
The reviewer returns `APPROVE` or `REQUEST_CHANGES` with the reviewed STATE, and marks each finding `blocking` or `non-blocking`.
- Only blocking findings go back to IMPLEMENTATION (or DEBUGGING if the cause is unclear).
- Non-blocking findings are listed in the final summary, not fixed by default.
- A re-review after a fix gets the previous review's report path and the diff since its reviewed state. It checks only the blocking findings and the changed hunks; it does not review the whole change again.

## 7. Result handling

1. Route what comes back:
   - A test fails and the cause is unclear -> DEBUGGING
   - REVIEW blocking defect -> IMPLEMENTATION
   - REVIEW finds a design-level problem -> ask the user, or dispatch BRAINSTORMING
   - STATUS is blocked -> add the missing context and re-dispatch, or ask the user
   - OUT_OF_SCOPE items -> dispatch only if they are needed for the user's request; otherwise list them in the final summary
2. Loop limit: at most 2 fix-and-review rounds for the same issue. After that, stop and report to the user with the evidence.
3. Keep the task list and `progress.md` updated as each task finishes.

## 8. Final summary

### Completion gate
Before writing the summary, check every item. If one fails, do that work first; do not write the summary yet.
- [ ] Every subagent result passed the Layer 1 gate.
- [ ] Every Layer 2 trigger was checked, and each triggered review has a verdict.
- [ ] The final REVIEW (Layer 3) returned `APPROVE`, or its blocking findings hit the loop limit and are reported as unresolved, or a skip reason from Layer 3 applies.
- [ ] The task list has no open items, including "Final REVIEW".

### Report
When the gate passes, report in plain language, without internal task IDs or private shorthand, and lead with problems:
- Blockers, unresolved issues, assumptions made and anything not verified (always first, even when the rest is short)
- What changed (files and behavior)
- Verification results, with evidence: gate results, each review verdict, and the checks.tsv lines for the final state
- OUT_OF_SCOPE items that were not done, and non-blocking review findings
- Phases skipped, with a short reason for each
