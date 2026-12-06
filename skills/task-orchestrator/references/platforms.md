# Platform integration and mixed-model workers

Read this when running `task-orchestrator` outside Claude Code, or when an external router sends tasks to models from several vendors.

## Host-specific delegation

On every platform: never set a `model` parameter, and make the first line of each delegated prompt exactly `TASK_TYPE: WORK` or `TASK_TYPE: REVIEW`, with nothing before it or after it on that line. A prompt-based router reads the prompt, not the agent name, and may match the line literally. How a given gateway matches requests is its own configuration: confirm it there before relying on per-type models.

The agent definitions carry the rules workers follow and their reply format. Where the host does not load them, make the first `CONTEXT` line `Read <skill-dir>/agents/<work|review>.md first and follow it.` If the worker cannot read files outside the repository, paste the body of that file into the prompt instead.

- **Claude Code**: use the native `Agent` tool with `model` omitted.
  - Set `subagent_type` to `work` or `review`, with the plugin prefix (`task-orchestrator:review`) when installed as a plugin, matching the available agent list. If those agents are not installed, use `general-purpose` with the `Read ... first` line. Never use the built-in `Explore` or `Plan`: their model rules can bypass the router.
  - Prefix `description` with `[WORK]` or `[REVIEW]`, for example `[WORK] Add login timeout`, so the type is visible in transcripts even under `general-purpose`.
  - To continue an agent in a fix round, use `SendMessage` with its name or ID.
  - On the wire the prompt need not start the message: in one captured subagent request it was the third content block of the first user message (`messages[0].content[2]`, a text block beginning with the `TASK_TYPE` line). A router rule should test the first line of each text block in `messages[0]`, not the first line of the message and not a fixed block index.
- **Codex**: use the native subagent tools, with the `Read ... first` line.
- **opencode**: delegate through the native `subagent` tool. If the agents from `agents-opencode/` are installed, they appear in the tool's agent list as `task-orchestrator/work` and `task-orchestrator/review`; pick the one matching the task type. Otherwise use the built-in `general` agent with the `Read ... first` line. `agents/` uses Claude Code's format and is not loaded as agents in opencode. Prefix `description` with `[WORK]` or `[REVIEW]` as in Claude Code.
- **pi**: ships without subagents. If no installed extension provides a subagent tool, do the work in the main agent, run the acceptance check yourself, and state in the final summary that no independent `REVIEW` ran.

## Mixed-model and mixed-vendor workers

An external router may send a task to a model from another vendor running in a harness it was not tuned for. Such workers can perform below their usual level and cannot be assumed to load this conversation's skills or read `AGENTS.md`. Therefore:

- Keep each `GOAL` small and checkable by a concrete command (a named test, build, or script with stated expected output). Split large `WORK` tasks instead of relying on worker-side planning.
- If requirements change after dispatch, do not send a mid-task correction: stop the task and dispatch again with the complete updated spec.
- For UI and front-end tasks, the `REVIEW` must run or render the result, not only read the diff.
- If your routing setup accepts a per-task reasoning-effort hint, use low or medium effort on trivial and small tasks while still leaving `model` unset.
