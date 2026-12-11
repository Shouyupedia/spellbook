---
name: delegated-work
description: "Explicit invocation only: load this skill only when the user invokes it by name (such as /delegated-work, $delegated-work, /skill:delegated-work, @delegated-work, or asking to use delegated-work), never on your own judgment, however well the request seems to fit."
disable-model-invocation: true
---

# Delegated Work

The main agent plans the work, hands code changes to `WORK` workers, and closes with one independent `REVIEW` in a fresh context, or with a multi-model review when the user picks one. A `PROMPT` worker reads the code for each `WORK` and `REVIEW` prompt, so that this reading stays out of the main agent's context on a long run. Every worker, the `PROMPT` worker included, runs through herdr-core in its own terminal: in agy for a Gemini model, in Pi for any other. Each one starts cold and has to learn the code again, so use as few as the work needs.

**Keep these even after conversation compaction:**
1. When the run starts, create the task list ending with `Final REVIEW` and then `Cleanup workers`. Once the user picks the review mode, write it into the review item (`Final REVIEW (multi-model)`). Note the exchange directory and every worker's terminal name in `Cleanup workers`. Keep `Final REVIEW` open until the chosen review reaches its verdict (a multi-model review also finishes its cleanup) or a skip reason under `"Final REVIEW"` applies.
2. Write the final summary only after both items are closed.
3. After each review round that asks for changes, send the user a round report with your fix plan and change no file until they answer, unless they asked you to fix autonomously, which runs at most 3 fix rounds in a row (`"Fix rounds"`). Every fix after a review goes to a `WORK` worker, whether the user approved it or you fix autonomously: never edit a file in this session to fix a finding.
4. Every prompt for a fresh `WORK` or `REVIEW` worker goes through the `PROMPT` worker: write only the skeleton yourself, and read the `PROMPT` worker's report, not the code context it wrote (`"Prompt format"`).
5. Think and talk with other agents strictly in English.

## Check herdr-core first

Run `command -v hc` before anything else. If it prints nothing, tell the user that `delegated-work` runs every worker through herdr-core (`hc`, https://herdr.dev) and needs it installed, then stop: do not plan, dispatch or change any file. Stop the same way when neither `agy` nor `pi` is installed.

## Roles

| Type | Does | Does not |
|---|---|---|
| `WORK` | Changes code to meet a goal: implements it, writes the tests `SCOPE` asks for, reproduces and fixes failures, runs the related build and tests | Touch files outside `SCOPE`; commit, push, delete or migrate unless `SCOPE` allows it |
| `REVIEW` | Checks the change against the request in a fresh context: requirement fit, correctness, security, performance, maintainability, test quality; runs the acceptance check | Edit any file |
| `PROMPT` | Reads the code for each `WORK` and `REVIEW` prompt and writes its `CODE CONTEXT`: paths, excerpts, interfaces, existing tests and the commands that run them, conventions | Change the skeleton or any file in the repository, run builds or tests, or describe the change to a `REVIEW` |

Design and planning have no worker type. The main agent holds the conversation and is the only one that can ask the user, so it does them.

## Flow

1. **Plan.** Settle the design, the open questions and the acceptance criteria (the command that proves the work, where one exists) yourself. Tell the user the plan before dispatching: steps, files, and how it will be checked. When the work splits for `"Parallel dispatch"`, also say how many `WORK` tasks run at once and which files each owns. Stop for an answer only when the request leaves a decision open that is costly to reverse.
2. **Do or dispatch.** Do a change yourself when it is smaller than the prompt that would delegate it, except a fix after a review, which always goes to a `WORK` worker (`"Fix rounds"`). Before the first dispatch, ask which models to use and how to review (`"Choose models"`). Then dispatch as [references/herdr.md](references/herdr.md) describes, each prompt completed by the `PROMPT` worker: one `WORK` worker for the whole change, or, when `"Parallel dispatch"` applies, one per piece at the same time. Do not split by phase: the agent that writes the code also runs its checks, writes the tests `SCOPE` lists and fixes what it breaks. A request with no file to change (a question, an analysis) needs none of this: answer it directly.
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

Before the first dispatch, ask the user which model and reasoning effort `WORK` uses, and whether the final review runs on a single model or as a multi-model review. Ask for `WORK` even when you make every change yourself: fixes after a review always go to a `WORK` worker. One `WORK` answer covers every `WORK` task in the run, parallel ones included: never ask per task, and never give one task another model or effort on your own. Use the question tool (`AskUserQuestion` in Claude Code; a numbered list where there is none, as in Pi) within its limits (`AskUserQuestion` takes four questions per call and four options per question), ask everything here, and keep the answers for the whole run, fix rounds included.

1. First call: the `WORK` model, the `WORK` effort and the review mode. When the plan runs several `WORK` tasks in parallel, say in each `WORK` question that the answer applies to all of them (`WORK model, all 3 tasks`). Review mode options: `Single model` (one `REVIEW`), then a multi-model review with `2`, `3` or `4` reviewers; the user can type a larger number. When `$HOME/.cache/multi-model-review/reviewers.json` holds a saved set (a JSON list of at least two `{"model": ..., "effort": ...}` objects), offer a multi-model review with that set as the second option, labelled with every model and effort in it, in place of `4`. Ask the review mode only when multi-model-review's `SKILL.md` sits next to this skill (`<skill-dir>/../multi-model-review/SKILL.md`); otherwise use a single model, and say why in the plan.
2. Then, for a single model, ask the `REVIEW` model and effort in one call. Start its model options with a different family than the `WORK` model chosen, since a review on another model is more independent. For a multi-model review, read multi-model-review's `SKILL.md` now and follow multi-model-review's "Ask for the reviewers" with the count already answered: it asks for each reviewer's model and effort, or for nothing more when the user picked the saved set.

- Model options: the session's own model; the Gemini models from `agy models` when `agy` is installed; the other models from `pi --list-models` when `pi` is installed. The user can name any other.
- Effort options: `low`, `medium`, `high`, `xhigh`. The user can name another.

The model decides where every worker runs, `PROMPT` included, through herdr-core ([references/herdr.md](references/herdr.md)):

| Model | Runs in | Needs |
|---|---|---|
| A Gemini model | agy, with `--dangerously-skip-permissions` | `agy` |
| Any other model | Pi | `pi` |

Run the chosen model as given, under the ID its harness expects ("Model IDs" in [references/herdr.md](references/herdr.md)); never swap it on your own. If the tool the model needs is missing, or it cannot serve the model (the worker exits at launch and its screen names the model), tell the user and ask for another model.

The `PROMPT` worker is not part of these questions. Unless the user names a model or effort for it, it runs on your own model and effort: before the first dispatch, read them with `python3 <skill-dir>/scripts/session-model.py` and name them in the plan. Like any worker, it runs where the table above places its model, under the ID that harness expects. If the script exits 1, or that harness cannot serve your model or effort, tell the user why and ask for the `PROMPT` model and effort in one more call.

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

Skip the final `REVIEW` only when no file changed or the user explicitly declined it, and say so in the summary. Dispatch an earlier `REVIEW`, such as one of the plan, only when the user asks for it.

When the user chose a multi-model review, it takes the place of the `REVIEW` worker: see `"Multi-model review"`.

## Multi-model review

Read multi-model-review's `SKILL.md` and follow it from its start. The user's choice under `"Choose models"` is the explicit invocation that skill requires, so read the file directly instead of loading it as a skill. Carry over what this run already settled:

- **Target**: the change this run made, normally its uncommitted changes, with the paths your gates saw as the changed files.
- **Request and acceptance**: the user's original request and the acceptance check from the plan. The skill runs that check itself, so do not run it separately.
- **Reviewers**: the answers from `"Choose models"`. Do not ask again.
- **Task list**: put its `Cleanup` item just before `Final REVIEW`.
- **Fixes**: once multi-model-review's "Verify every finding" is done, the confirmed blocking issues are the `blocking` findings of `"Fix rounds"` below, and any one left counts as `REQUEST_CHANGES`. `"Fix rounds"` below decides when to send a round report and when to fix, in place of the same rules in multi-model-review's "Fix rounds"; add the open items and rejected findings to its round report. In each fix round, send the fixes to `WORK` workers as `"Fix rounds"` below does, never in this session (multi-model-review's "Fix rounds" fixes in the session only when invoked directly), then rerun the acceptance check, record a new fingerprint and ask for the re-check as multi-model-review's "Fix rounds" describes.
- **Summary**: after its cleanup, and after the cleanup under `"Fix rounds"` has closed your own workers, write one report under `"Final summary"` that also covers what multi-model-review's "Report and clean up" lists.

## Fix rounds

A fix round sends `blocking` findings to the `WORK` workers that fix them, then has the reviewer re-check. Run one only when the user asks for it.

Every fix after a review goes to a `WORK` worker: one the user picked in a round report, an autonomous one, and a `non-blocking` finding the user asks to fix alike, even a one-line fix to a change you made yourself. Never edit a file in this session to fix a finding.

- `APPROVE`: list `non-blocking` findings in the summary; do not fix them by default.
- `REQUEST_CHANGES`: stop and send the user a round report. Change no file and keep every worker open until they answer, then do what they pick:
  - **Fix**: one fix round on the findings they chose, as planned or adjusted.
  - **Fix autonomously**: fix rounds in a row with no round report between them, under the limit below.
  - **Stop**: the remaining findings go into the summary as unresolved.
- When the user's request already asks you to fix what the review finds (for example "fix whatever the review finds" or "iterate until the review passes"), skip the round report and fix autonomously. A request to make a change is not one.

A round report, in Simplified Chinese unless asked otherwise and in plain language, gives this round's verdict and acceptance check result; each `blocking` finding with `file:line`, its evidence, and your view where you disagree; the fix plan, saying for each finding what changes in which files and which `WORK` worker makes it (the one that owns the files, or a fresh one), with a finding against the design given as a decision with options; the `non-blocking` findings, left alone unless the user asks; and the three choices above.

Autonomous fixing runs at most 3 fix rounds in a row. Stop sooner when the review approves or when what remains needs the user: a finding against the design, or a blocker only they can settle. If `blocking` findings remain at the stop, send a round report. A new request to fix autonomously starts a new count.

In each fix round:

- Send the `blocking` findings to the worker that made the change by continuing it with `hc send`, as "Fix rounds" in [references/herdr.md](references/herdr.md) describes. It already holds the context. If you made the change yourself, launch a fresh `WORK` worker on the `WORK` model and effort from `"Choose models"`, its prompt completed by the `PROMPT` worker like any other, with the findings, the changed paths, and the files the fix needs in `SCOPE`. Then continue the same reviewer: ask it to re-check only its `blocking` findings and the hunks changed since, and to run the acceptance check again.
- After a parallel wave, send each of those `blocking` findings to the `WORK` that owns the files it names. A finding that spans several write sets goes to one of those workers, with its `SCOPE` widened to the files involved, and no other worker edits those files in the same round.
- Where a worker's terminal is gone, or you lost track of it after compaction, launch a fresh one under a new name with the findings and the changed paths.
- A message to a worker you continue goes straight to it with `hc send`; only a fresh worker's prompt goes through the `PROMPT` worker.
- If you notice you are re-reading the same files or re-running a command without new information, act or dispatch.

When the review approves or the user stops, run "Cleanup" in [references/herdr.md](references/herdr.md), close `Cleanup workers`, and only then write the summary.

## Parallel dispatch

Decide in the plan whether to fan out. Only `WORK` fans out: when the work splits into pieces that do not depend on each other's results, each large enough to justify a cold start, with write sets that do not overlap, dispatch one `WORK` per piece at the same time, all on the `WORK` model and effort from `"Choose models"`. The final review is never split. Before dispatching two or more `WORK` tasks at once, read [references/parallel-dispatch.md](references/parallel-dispatch.md).

## Final summary

Report in Simplified Chinese unless asked otherwise, in plain language, without internal task names, leading with problems:

- Blockers, unresolved findings, assumptions, and anything not verified (always first)
- What changed (files and behavior)
- Evidence: the review verdict and the result of the acceptance check on the final code
- Deferred items: `non-blocking` findings, adjacent work the workers reported, and a skipped review with its reason
