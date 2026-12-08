---
name: delegated-work
description: "Explicit invocation only: load this skill only when the user invokes it by name (such as /delegated-work, $delegated-work, /skill:delegated-work, or asking to use delegated-work), never on your own judgment, however well the request seems to fit. Delegates development work: the main agent plans, fresh WORK subagents change the code, and one independent REVIEW subagent, or a multi-model review when the user picks one, checks the result."
disable-model-invocation: true
---

# Delegated Work

The main agent plans the work, hands code changes to `WORK` subagents, and closes with one independent `REVIEW` in a fresh context, or with a multi-model review when the user picks one. Every subagent starts cold and has to learn the code again, so use as few as the work needs.

**Keep these even after conversation compaction:**
1. When the run starts, create the task list with `Final REVIEW` as its last item. Once the user picks the review mode, write it into that item (`Final REVIEW (multi-model)`). Keep the item open until the chosen review reaches its verdict (a multi-model review also finishes its cleanup) or a skip reason under `"Final REVIEW"` applies.
2. Write the final summary only after that item is closed.
3. Think and talk with other agents strictly in English.

## Roles

| Type | Does | Does not |
|---|---|---|
| `WORK` | Changes code to meet a goal: implements it, adds the tests the change needs, reproduces and fixes failures, runs the related build and tests | Touch files outside `SCOPE`; commit, push, delete or migrate unless `SCOPE` allows it |
| `REVIEW` | Checks the change against the request in a fresh context: requirement fit, correctness, security, performance, maintainability, test quality; runs the acceptance check | Edit any file |

Design and planning have no subagent type. The main agent holds the conversation and is the only one that can ask the user, so it does them.

## Flow

1. **Plan.** Settle the design, the open questions and the acceptance criteria (the command that proves the work, where one exists) yourself. Tell the user the plan before dispatching: steps, files, and how it will be checked. When the work splits for `"Parallel dispatch"`, also say how many `WORK` tasks run at once and which files each owns. Stop for an answer only when the request leaves a decision open that is costly to reverse.
2. **Do or dispatch.** Do a change yourself when it is smaller than the prompt that would delegate it. Before the first dispatch, ask which models to use and how to review (`"Choose models"`). Then dispatch one `WORK` subagent for the whole change, or, when `"Parallel dispatch"` applies, one per piece at the same time. Do not split by phase: the agent that writes the code also writes its tests and fixes what it breaks. A request with no file to change (a question, an analysis) needs none of this: answer it directly.
3. **Gate each result.** Read the reply, then run `git status --short` and confirm that every changed path is inside `SCOPE`. If the tree was dirty before dispatch, compare with the status you saw then; outside Git, check the files listed in `CHANGES`. On `STATUS: partial` or `blocked`, or a `BLOCKERS` entry, supply the missing context, decide it yourself, or ask the user. Do not read the diff hunk by hunk and do not re-run the worker's checks: both belong to the `REVIEW`.
4. **Final REVIEW** (or the **multi-model review** the user chose), then **fix rounds** if it asks for changes, then the **final summary**. Each has a section below.

## Choose models

Before the first dispatch, ask the user which model, reasoning effort and harness `WORK` uses, and whether the final review runs on a single model or as a multi-model review. Skip `WORK` when you make the change yourself. One `WORK` answer covers every `WORK` task in the run, parallel ones included: never ask per task, and never give one task another model, effort or harness on your own. Use the question tool (`AskUserQuestion` in Claude Code; a numbered list where there is none) within its limits (`AskUserQuestion` takes four questions per call and four options per question), ask everything here, and keep the answers for the whole run, fix rounds included.

1. First call: the `WORK` model, the `WORK` effort, the `WORK` harness and the review mode. When the plan runs several `WORK` tasks in parallel, say in each `WORK` question that the answer applies to all of them (`WORK model, all 3 tasks`). Review mode options: `Single model` (one `REVIEW`), then a multi-model review with `2`, `3` or `4` reviewers; the user can type a larger number. When `$HOME/.cache/multi-model-review/reviewers.json` holds a saved set (a JSON list of at least two `{"model": ..., "effort": ..., "harness": ...}` objects), offer a multi-model review with that set as the second option, labelled with every model, effort and harness in it, in place of `4`. Ask the review mode only when `hc` is installed and multi-model-review's `SKILL.md` sits next to this skill (`<skill-dir>/../multi-model-review/SKILL.md`); otherwise use a single model, and say why in the plan.
2. Then, for a single model, ask the `REVIEW` model, effort and harness in one call. Start its model options with a different family than the `WORK` model chosen, since a review on another model is more independent. For a multi-model review, read multi-model-review's `SKILL.md` now and follow multi-model-review's "Ask for the reviewers" with the count already answered: it asks for each reviewer's model, effort and harness, or for nothing more when the user picked the saved set. Those reviewers run in its harnesses, not the table below.

- Model options: the session's own model; Codex's configured model (`model` in `~/.codex/config.toml`) when `codex` is installed; the Gemini models from `pi --list-models gemini` when `pi` is installed. The user can name any other.
- Effort options: `low`, `medium`, `high`, `xhigh`. The user can name another.
- Harness options: those in the table below whose tools are installed, in its order. When only one is, use it without asking and say so in the plan.

| Harness | Runs the task in | Needs | How |
|---|---|---|---|
| `Subagent` | A local subagent of this host | The host's subagent tool | `"Platform integration"` |
| `Codex` | Codex, through herdr-core | `hc`, `codex` | [references/herdr.md](references/herdr.md) |
| `Pi` | Pi, through herdr-core | `hc`, `pi` | [references/herdr.md](references/herdr.md) |
| `Claude Code` | A new Claude Code, through herdr-core | `hc`, `claude` | [references/herdr.md](references/herdr.md) |

Run the chosen model in the chosen harness as given, under the ID that harness expects ("Model IDs" in [references/herdr.md](references/herdr.md)); never swap either on your own. If the chosen harness's tools are missing, or it cannot serve the model (the worker exits at launch and its screen names the model), tell the user and ask for another harness or model.

## Prompt format

```
TASK_TYPE: <WORK or REVIEW>

GOAL:
One specific, checkable goal and its acceptance criteria.

CONTEXT:
- Repository root and the relevant absolute file paths
- Decisions already made, and the requirements behind them
- REVIEW only: the user's original request, how to see the change (for example
  `git diff HEAD` plus the untracked files, listed), and the acceptance check to
  run or the log of one already run on this code

SCOPE:
- Files that may change (REVIEW: none)
- Operations allowed (for example: run tests yes; install packages no; commit no)
- Limits: how many new tests, and which new files may be created
- What is explicitly out of scope
```

- Write every prompt in English and make it self-contained: paths, excerpts, acceptance criteria. Never send `"continue"` or `"do the next step"` as a first prompt.
- The rules workers follow and their reply format are in the agent definitions ([agents/work.md](agents/work.md), [agents/review.md](agents/review.md)); do not repeat them in the prompt. Workers launched through herdr-core do not load them, nor do the hosts named in `"Platform integration"`; for those, make the first `CONTEXT` line `Read <skill-dir>/agents/<work|review>.md first and follow it.` Never point a worker at this `SKILL.md`.
- For `REVIEW`, pass the request and where to find the change, never the worker's reply or reasoning.
- Forbid commits, pushes, deletions and migrations unless the user asked for them.
- Size the limits in `SCOPE` to the request. The default is no new files and only the tests the change needs.
- If a task needs a domain skill, name that one file in `CONTEXT`.

## Final REVIEW

After the last change, dispatch one fresh `REVIEW` subagent over the whole change, measured against the user's original request. It runs the acceptance check (the full build and test suite, or the command the plan named) once on the final code. That run is the evidence the summary cites; what workers ran while developing is not.

When the acceptance check takes minutes or more, run it once yourself after the last change, save its output to a log file outside the repository, and give the reviewer the log path instead of the command.

Skip the final `REVIEW` only when no file changed or the user explicitly declined it, and say so in the summary. Dispatch an earlier `REVIEW`, such as one of the plan, only when the user asks for it.

When the user chose a multi-model review, it takes the place of the `REVIEW` subagent: see `"Multi-model review"`.

## Multi-model review

Read multi-model-review's `SKILL.md` and follow it from its start. The user's choice under `"Choose models"` is the explicit invocation that skill requires, so read the file directly instead of loading it as a skill. Carry over what this run already settled:

- **Target**: the change this run made, normally its uncommitted changes, with the paths your gates saw as the changed files.
- **Request and acceptance**: the user's original request and the acceptance check from the plan. The skill runs that check itself, so do not run it separately.
- **Reviewers**: the answers from `"Choose models"`. Do not ask again.
- **Task list**: put its `Cleanup` item just before `Final REVIEW`.
- **Fixes**: when fixing is part of the request, the confirmed blocking issues are the `blocking` findings of `"Fix rounds"` below, routed to the agents that own them. Send them without asking the user which to fix. Then rerun the acceptance check, record a new fingerprint and ask for the re-check as multi-model-review's "Fix rounds" describes.
- **Summary**: after its cleanup, write one report under `"Final summary"` that also covers what multi-model-review's "Report and clean up" lists.

## Fix rounds

- `APPROVE`: close the task list and write the summary. List `non-blocking` findings there; do not fix them by default.
- `REQUEST_CHANGES` on a review-only request: report the findings; do not fix them.
- `REQUEST_CHANGES` when fixing is part of the request: send the `blocking` findings to the agent that made the change, by continuing it rather than starting a new one (in Claude Code, `SendMessage` to that agent; under herdr-core, `hc send`). It already holds the context. If you made the change yourself, fix it yourself. Then continue the same reviewer: ask it to re-check only its `blocking` findings and the hunks changed since, and to run the acceptance check again.
- After a parallel wave, send each of those `blocking` findings to the `WORK` that owns the files it names. A finding that spans several write sets goes to one of those agents, with its `SCOPE` widened to the files involved, and no other agent edits those files in the same round.
- Where the host cannot continue an agent, or the agent is gone after compaction, dispatch a fresh one with the findings and the changed paths.
- A finding against the design itself goes to the user, not to a worker.
- At most 2 fix rounds per finding. After that, stop and report it as unresolved, with the evidence.
- If you notice you are re-reading the same files or re-running a command without new information, act or dispatch.

## Parallel dispatch

Decide in the plan whether to fan out. When the work splits into pieces that do not depend on each other's results, each large enough to justify a cold start, and they are read-only or their write sets do not overlap, dispatch one `WORK` per piece at the same time. Every one of them runs on the `WORK` model, effort and harness from `"Choose models"`. Before dispatching two or more subagents at once, read [references/parallel-dispatch.md](references/parallel-dispatch.md).

## Platform integration

- Make line 1 of every delegated prompt exactly `TASK_TYPE: WORK` or `TASK_TYPE: REVIEW`, with nothing before it and nothing else on the line. An external router, where one is configured, may match that line literally. Choose a model only from the user's answer under `"Choose models"`.
- **Claude Code**: call `Agent` with `subagent_type` `work` or `review`, including any plugin prefix such as `shouyu-spellbook:review`. If those agents are not installed, use `general-purpose` with the `Read ... first` line from `"Prompt format"`. Never use the built-in `Explore` or `Plan`. Prefix `description` with `[WORK]` or `[REVIEW]`.
  - For a Claude model, set `model` to its alias (`opus`, `sonnet`, `haiku` or `fable`) and `effort` to the chosen effort.
  - `Agent` cannot pin a non-Claude model. When the user picks the `Subagent` harness for one, set only `effort`, and tell the user it runs on the session's default model or the router's choice.
- Outside Claude Code (`Codex`, `opencode`, `pi`), or when a router sends tasks to models from several vendors, read [references/platforms.md](references/platforms.md).

## Final summary

Report in Simplified Chinese unless asked otherwise, in plain language, without internal task names, leading with problems:

- Blockers, unresolved findings, assumptions, and anything not verified (always first)
- What changed (files and behavior)
- Evidence: the review verdict and the result of the acceptance check on the final code
- Deferred items: `non-blocking` findings, adjacent work the workers reported, and a skipped review with its reason
