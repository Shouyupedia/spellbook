---
name: multi-agent-cowork
description: "Explicit invocation only: load this skill only when the user invokes it by name (such as /multi-agent-cowork, $multi-agent-cowork, /skill:multi-agent-cowork, @multi-agent-cowork, or asking to use multi-agent-cowork), never on your own judgment, however well the request seems to fit."
disable-model-invocation: true
---

# Multi-Agent Cowork

Once this skill is invoked, the main agent only plans, dispatches and reports: it never changes a project file itself. Every change, however small, goes to a `WORK` worker whose prompt the `PROMPT` worker completed, and every change is checked by one independent `REVIEW` in a fresh context, or by a multi-model review when the user picks one. The `PROMPT` worker reads the code for each `WORK` and `REVIEW` prompt, so that this reading stays out of the main agent's context on a long run. Every worker, the `PROMPT` worker included, runs through herdr-core in its own terminal with the model, reasoning effort and harness the user chooses for that role. Each one starts cold and has to learn the code again, so use as few as the work needs.

**Keep these even after conversation compaction:**
1. When the run starts, create the task list ending with `Final REVIEW` and then `Cleanup workers`. Once the user picks the review mode, write it into the review item (`Final REVIEW (multi-model)`). Note the exchange directory and every worker's terminal name in `Cleanup workers`. Keep `Final REVIEW` open until the chosen review reaches its verdict (a multi-model review also finishes its cleanup) or a skip reason under `"Final REVIEW"` applies.
2. Write the final summary only after both items are closed.
3. Never create, edit or delete a project file in this session, however small the change. Every change, a fix after a review included, goes to a `WORK` worker, and the whole change goes through the final `REVIEW` or the multi-model review (`"Final REVIEW"`).
4. After each review round that asks for changes, send the user a round report with your fix plan and change no file until they answer, unless they asked you to fix autonomously, which runs at most 3 fix rounds in a row (`"Fix rounds"`).
5. Every prompt for a fresh `WORK` or `REVIEW` worker goes through the `PROMPT` worker: write only the skeleton yourself, and read the `PROMPT` worker's report, not the code context it wrote (`"Prompt format"`).
6. Think and talk with other agents strictly in English.

## Check herdr-core first

Run `command -v hc` before anything else. If it prints nothing, tell the user that `multi-agent-cowork` runs every worker through herdr-core (`hc`, https://herdr.dev) and needs it installed, then stop: do not plan, dispatch or change any file. Stop the same way if none of `agy`, `claude`, `codex` and `pi` is installed.

## Roles

| Type | Does | Does not |
|---|---|---|
| `WORK` | Changes code to meet a goal: implements it, writes the tests `SCOPE` asks for, reproduces and fixes failures, runs the related build and tests | Touch files outside `SCOPE`; commit, push, delete or migrate unless `SCOPE` allows it |
| `REVIEW` | Checks the change against the request in a fresh context: requirement fit, correctness, security, performance, maintainability, test quality; runs the acceptance check | Edit any file |
| `PROMPT` | Reads the code for each `WORK` and `REVIEW` prompt and writes its `CODE CONTEXT`: paths, excerpts, interfaces, existing tests and the commands that run them, conventions | Change the skeleton or any file in the repository, run builds or tests, or describe the change to a `REVIEW` |

Design and planning have no worker type. The main agent holds the conversation and is the only one that can ask the user, so it does them.

## Flow

1. **Plan.** Settle the design, the open questions and the acceptance criteria (the command that proves the work, where one exists) yourself. Tell the user the plan before dispatching: steps, files, and how it will be checked. When the work splits for `"Parallel dispatch"`, also say how many `WORK` tasks run at once and which files each owns. Stop for an answer only when the request leaves a decision open that is costly to reverse.
2. **Dispatch.** Every change goes to a `WORK` worker, however small, even one shorter than the prompt that delegates it. Before the first dispatch, ask for each role’s settings and the review mode (`"Choose models"`). Then dispatch as [references/herdr.md](references/herdr.md) describes, each prompt completed by the `PROMPT` worker: one `WORK` worker for the whole change, or, when `"Parallel dispatch"` applies, one per piece at the same time. Do not split by phase: the agent that writes the code also runs its checks, writes the tests `SCOPE` lists and fixes what it breaks. A request with no file to change (a question, an analysis) needs none of this: answer it directly.
3. **Gate each result.** Right before each dispatch, a request to the `PROMPT` worker included, record the commit, the staged tree and the working tree, untracked files included. This prints three hashes and leaves what is staged alone; `<root>` is the repository root and `<dir>` the run's exchange directory:

   ```sh
   rm -f <dir>/snap.index && { git -C <root> rev-parse --verify -q HEAD || echo unborn; } &&
     git -C <root> write-tree &&
     GIT_INDEX_FILE=<dir>/snap.index git -C <root> add -A &&
     GIT_INDEX_FILE=<dir>/snap.index git -C <root> write-tree
   ```

   When the worker finishes (for a parallel wave, once the whole wave has), record all three again and list what changed with `git -C <root> diff --name-status <before> <after>`, once for the two staged trees and once for the two working trees. Every listed path must sit inside the `SCOPE` of a worker in that dispatch, a `REVIEW` must leave the list empty apart from output its acceptance check wrote, a `PROMPT` worker must leave it empty, and `HEAD` may move only when `SCOPE` allows commits. In a repository with no commit yet, the first hash is `unborn`; it stays so unless a worker committed. The snapshot does not cover files matched by `.gitignore`, edits inside submodules, or line-ending-only changes Git normalizes. Outside Git, check the files listed in a `WORK` report's `CHANGES` instead; `REVIEW` and `PROMPT` reports list no files, so outside Git nothing checks that they left the project unchanged: say so in the plan. Then read the report: on `STATUS: partial` or `blocked`, or a `BLOCKERS` entry, supply the missing context, decide it yourself, or ask the user. Do not read the diff hunk by hunk and do not re-run the worker's checks: both belong to the `REVIEW`.
4. **Final REVIEW** (or the **multi-model review** the user chose), then, if it asks for changes, a round report and the **fix rounds** the user asks for, then the **final summary**. Each has a section below.

## Choose models

Before the first dispatch, use the question tool (`AskUserQuestion` in Claude Code, a numbered list where there is none). Label each question with the role. Keep each role's three questions together where possible; `AskUserQuestion` allows four questions per call and four options per question. Keep the answers through cleanup, including after compaction.

1. **`PROMPT`**: ask for its model, effort and harness. Use these for all code contexts, including those for `REVIEW`. Do not default to the main session.
2. **`WORK`**: ask for its model, effort and harness. Explain that one answer covers all `WORK` tasks, including parallel tasks and fixes.
3. **Review mode**: if `<skill-dir>/../multi-model-review/SKILL.md` is absent, use a single review and say why in the plan. Otherwise offer a single review or a multi-model review with 2, 3 or 4 reviewers (allow a larger count). Offer a saved set as the second option in place of 4 when available.
4. **Reviewers**: for a single `REVIEW`, ask for its own model, effort and harness. Suggest a different model family from `WORK` first for independence. For a multi-model review, read multi-model-review's `SKILL.md` and follow multi-model-review's "Ask for the reviewers" with the count or saved set already chosen. Do not also configure a single `REVIEW`.

Read `$HOME/.cache/multi-model-review/reviewers.json` before offering a saved set. It must be a JSON list of at least two reviewers, each with a nonempty model and effort and a supported harness: `{"model": "<model>", "effort": "<effort>", "harness": "<agy|claude|codex|pi>"}`. Ignore incomplete or invalid sets. Show every model, effort and harness in the option; reuse them only if the user picks it.

Ask separately for the model, reasoning effort and harness. Skip only answers the user already gave. Never infer the harness from the model or copy settings from another role or reviewer.

- Model options: the session's model and candidates from installed tools (`agy models`, Claude Code's `/model` picker or aliases such as `sonnet` and `opus`, `codex debug models`, `pi --list-models`). Allow a custom ID. For Magpie models in agy, list candidates with `magpie agy run models` (see "Model IDs" in [references/herdr.md](references/herdr.md)).
- Effort options: `high`, `low`, `medium`, `xhigh`, or another supported level.
- Harness options: offer installed tools only, explaining their permissions. If only one is installed, ask the user to confirm it.

| Harness | Launch policy |
|---|---|
| `agy` | `--dangerously-skip-permissions` approves all tool requests |
| `claude` | Claude Code uses `--permission-mode auto` to review tool requests; relay any prompts to the user |
| `codex` | `--approve-for-me` routes approval requests to automatic review in the workspace-write sandbox |
| `pi` | Use Pi's own settings |

Use the selected harness's model ID (see "Model IDs" in [references/herdr.md](references/herdr.md)). If a tool is missing or a combination is unsupported, explain why and ask the user to revise only the affected selection, even for a saved set. Never substitute a model, effort or harness yourself.

## Prompt format

You write the skeleton of each prompt: `GOAL`, `CONTEXT` and `SCOPE`, ending with `SCOPE`. The `PROMPT` worker reads the code and writes `CODE CONTEXT`, heading included, to its own file, which is appended to the skeleton unchanged ("Prompt worker" in [references/herdr.md](references/herdr.md)).

```
GOAL:
One specific, checkable goal and its acceptance criteria.

CONTEXT:
- Repository root and the files the plan names
- Decisions already made, and the requirements behind them
- REVIEW only: the user's original request, how to see the change (for example
  `git diff --cached` and `git diff`, each shown, plus the untracked files,
  listed), and the acceptance check to run or the log of one already run on
  this code

SCOPE:
- Files that may change (REVIEW: none)
- Operations allowed (for example: run tests yes; install packages no; commit no)
- Limits: which new tests and which new files may be created
- What is explicitly out of scope

CODE CONTEXT:
Written by the PROMPT worker: the relevant absolute paths, excerpts,
interfaces, existing tests and the commands that run them, conventions
```

- Write the skeleton in English from what the plan settled, and leave reading the code for paths, excerpts and commands to the `PROMPT` worker. Together they make the prompt self-contained.
- The rules workers follow and their report format are in [references/work.md](references/work.md) and [references/review.md](references/review.md); do not repeat them in the prompt. Make the first `CONTEXT` line `Read <skill-dir>/references/<work|review>.md first and follow it.`, as [references/herdr.md](references/herdr.md) describes. Never point a worker at this `SKILL.md`.
- For `REVIEW`, pass the request and where to find the change, never the worker's reply or reasoning.
- Forbid commits, pushes, deletions and migrations unless the user asked for them.
- Size the limits in `SCOPE` to the request. The default is no new files and no new tests: ask for tests only when the user or the project's instructions do, and list the test files then. Updating an existing test whose asserted behavior the task changes is always in scope.
- If a task needs a domain skill, name that one file in `CONTEXT`.
- A worker may run on another vendor's model, in a harness it was not tuned for, and does not load this conversation's skills or `AGENTS.md`. Keep each `GOAL` small and checkable by a concrete command: a named test, build or script with its expected output.
- If the requirements change after dispatch, do not send a correction mid-task: stop the worker and dispatch again with the complete updated spec.
- For UI and front-end work, ask the `REVIEW` to run or render the result, not only read the diff.

## Final REVIEW

After the last change, dispatch one fresh `REVIEW` worker over the whole change, measured against the user's original request. It runs the acceptance check (the full build and test suite, or the command the plan named) once on the final code. That run is the evidence the summary cites; what workers ran while developing is not. The final review is that one `REVIEW`, or the multi-model review the user chose: never split it across several `REVIEW` workers by area or concern.

When the acceptance check takes minutes or more, run it once yourself after the last change, save its output to a log file outside the repository, and give the reviewer the log path instead of the command.

Skip the final review only when no file changed, and say so in the summary. A run that changed a file always ends in the final `REVIEW` or the multi-model review the user chose. Dispatch an earlier `REVIEW`, such as one of the plan, only when the user asks for it.

When the user chose a multi-model review, it takes the place of the `REVIEW` worker. Before starting it, read [references/multi-model-review.md](references/multi-model-review.md): what this run carries over into that skill, and how `"Fix rounds"` and `"Final summary"` apply to it.

## Fix rounds

A fix round sends `blocking` findings to the `WORK` workers that fix them, then has the reviewer re-check. Run one only when the user asks for it. A fix the user picked in a round report, an autonomous one, and a `non-blocking` finding the user asks to fix all go to a `WORK` worker, even a one-line fix.

- `APPROVE`: list `non-blocking` findings in the summary; do not fix them by default.
- `REQUEST_CHANGES`: stop and send the user a round report. Change no file and keep every worker open until they answer, then do what they pick:
  - **Fix**: one fix round on the findings they chose, as planned or adjusted.
  - **Fix autonomously**: fix rounds in a row with no round report between them, under the limit below.
  - **Stop**: the remaining findings go into the summary as unresolved.
- When the user's request already asks you to fix what the review finds (for example "fix whatever the review finds" or "iterate until the review passes"), skip the round report and fix autonomously. A request to make a change is not one.

Autonomous fixing runs at most 3 fix rounds in a row. Stop sooner when the review approves or when what remains needs the user: a finding against the design, or a blocker only they can settle. If `blocking` findings remain at the stop, send a round report. A new request to fix autonomously starts a new count.

Before writing a round report, and before each fix round, read [references/fix-rounds.md](references/fix-rounds.md): what a round report holds, which worker gets each finding, and how the reviewer re-checks.

When the review approves or the user stops, run "Cleanup" in [references/herdr.md](references/herdr.md), close `Cleanup workers`, and only then write the summary.

## Parallel dispatch

Decide in the plan whether to fan out. Only `WORK` fans out: when the work splits into pieces that do not depend on each other's results, each large enough to justify a cold start, with write sets that do not overlap, dispatch one `WORK` per piece at the same time, all using the `WORK` model, effort and harness from `"Choose models"`. The final review is never split. Before dispatching two or more `WORK` tasks at once, read [references/parallel-dispatch.md](references/parallel-dispatch.md).

## Final summary

Report in Simplified Chinese unless asked otherwise, in plain language, without internal task names, leading with problems:

- Blockers, unresolved findings, assumptions, and anything not verified (always first)
- What changed (files and behavior)
- Evidence: the review verdict and the result of the acceptance check on the final code
- Deferred items: `non-blocking` findings, adjacent work the workers reported, and a skipped review with its reason
