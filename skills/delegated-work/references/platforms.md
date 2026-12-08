# Platform integration and mixed-model workers

Read this when running `delegated-work` outside Claude Code, or when workers run on models from other vendors, through an external router or in the `Codex`, `Pi` or `Claude Code` harness.

## Host-specific delegation

On every platform: choose a model only from the user's answer under "Choose models" in `SKILL.md`, and make the first line of each delegated prompt exactly `TASK_TYPE: WORK` or `TASK_TYPE: REVIEW`, with nothing before it or after it on that line. A prompt-based router reads the prompt, not the agent name, and may match the line literally. How a given gateway matches requests is its own configuration: confirm it there before relying on per-type models.

The agent definitions carry the rules workers follow and their reply format. Where the host does not load them, make the first `CONTEXT` line `Read <skill-dir>/agents/<work|review>.md first and follow it.` If the worker cannot read files outside the repository, paste the body of that file into the prompt instead.

A local subagent takes the user's model and effort where the host's subagent tool accepts them. Where it does not, tell the user the subagent runs on the host's default model.

- **Claude Code**: use the native `Agent` tool, setting `model` and `effort` as "Platform integration" in `SKILL.md` describes.
  - Set `subagent_type` to `work` or `review`, with the plugin prefix (`shouyu-spellbook:review`) when installed as a plugin, matching the available agent list. If those agents are not installed, use `general-purpose` with the `Read ... first` line. Never use the built-in `Explore` or `Plan`: their model rules can bypass the router.
  - Prefix `description` with `[WORK]` or `[REVIEW]`, for example `[WORK] Add login timeout`, so the type is visible in transcripts even under `general-purpose`.
  - To continue an agent in a fix round, use `SendMessage` with its name or ID.
  - On the wire the prompt need not start the message: in one captured subagent request it was the third content block of the first user message (`messages[0].content[2]`, a text block beginning with the `TASK_TYPE` line). A router rule should test the first line of each text block in `messages[0]`, not the first line of the message and not a fixed block index.
- **Codex**: use the native subagent tools, with the `Read ... first` line.
- **opencode**: delegate through the native `subagent` tool. If the agents from `agents-opencode/` are installed, they appear in the tool's agent list as `delegated-work/work` and `delegated-work/review`; pick the one matching the task type. Otherwise use the built-in `general` agent with the `Read ... first` line. `agents/` uses Claude Code's format and is not loaded as agents in opencode. Prefix `description` with `[WORK]` or `[REVIEW]` as in Claude Code.
- **pi**: ships without subagents. The harnesses through herdr-core still work. For the `Subagent` harness, if no installed extension provides a subagent tool, do the work in the main agent, run the acceptance check yourself, and state in the final summary that no independent `REVIEW` ran.

## Mixed-model and mixed-vendor workers

A worker may run on a model from another vendor, in a harness it was not tuned for: through an external router, or in the `Codex`, `Pi` or `Claude Code` harness. Such workers can perform below their usual level and cannot be assumed to load this conversation's skills or read `AGENTS.md`. Therefore:

- Keep each `GOAL` small and checkable by a concrete command (a named test, build, or script with stated expected output). Split large `WORK` tasks instead of relying on worker-side planning.
- If requirements change after dispatch, do not send a mid-task correction: stop the task and dispatch again with the complete updated spec.
- For UI and front-end tasks, the `REVIEW` must run or render the result, not only read the diff.
