# Platform integration and mixed-model workers

Read this when running `task-orchestrator` outside Claude Code, or when an external router dispatches tasks across heterogeneous model families.

## Host-specific delegation

On every platform: never set a `model` parameter, start a fresh subagent invocation for each delegated task so a router can classify it independently, and make the first line of the prompt exactly `TASK_TYPE: <TYPE>` with nothing before it or after it on that line (a prompt-based router reads the prompt, not the agent name, and may match the line literally). How a given gateway matches requests is its own configuration: confirm it there before relying on per-type models.

- **Claude Code**: use the native `Agent` tool with `model` omitted.
  - Set `subagent_type` to `brainstorming`, `planning`, `implementation`, `testing`, `debugging`, or `review` (with plugin prefix such as `task-orchestrator:review` when installed via plugin, matching the available agent list). If those agents are not installed, use `general-purpose`. Never use built-in `Explore` or `Plan`: their model rules can bypass the router.
  - Prefix `description` with `[TASK_TYPE]`, e.g., `[IMPLEMENTATION] Add login timeout`, so the type is visible in transcripts even under `general-purpose`.
  - On the wire the prompt need not start the message: in one captured subagent request it was the third content block of the first user message (`messages[0].content[2]`, a text block beginning with the `TASK_TYPE` line). A router rule should test the first line of each text block in `messages[0]`, not the first line of the message and not a fixed block index.
- **Codex**: use the native subagent tools.
- **opencode**: delegate through the native `subagent` tool. If the agents from `agents-opencode/` are installed (they appear in the tool's agent list as `task-orchestrator/` followed by the task type in lowercase, such as `task-orchestrator/review`), pick the one matching the task type; otherwise use the built-in `general` agent. Never use the built-in `explore` agent: its instructions forbid writing any file, including the task report. `agents/` uses Claude Code's format and is not loaded in opencode. Prefix `description` with `[TASK_TYPE]` as in Claude Code.
- **Windows, when the shell tool runs PowerShell** (opencode does): `bash` there can resolve to WSL (`C:\Windows\System32\bash.exe`). The scripts then run in Linux: Windows paths fail, the run directory lands in the WSL home, and fingerprints differ from Git Bash's for the same files. Use Git Bash instead, by its full path; it is `bin\bash.exe` under the folder that holds Git's `cmd\git.exe`, by default `C:\Program Files\Git\bin\bash.exe`.
  - Run `init-run.sh` and `state.sh` as `& "<git-bash>" <skill-dir>/scripts/<script> ...`, and write the `VERIFY` and `STATE` lines of every prompt the same way, e.g. `VERIFY: & "<git-bash>" <skill-dir>/scripts/verify.sh <RUN_DIR> <task-id> -- <command>`.
  - `init-run.sh` prints the run directory as `/c/Users/...`. Write it as `C:/Users/...` (`cygpath -m` in Git Bash converts it) in prompts and file-tool calls; the scripts accept that form, and the log paths in `checks.tsv` then open in Windows tools too.
  - Write baselines inside Git Bash, since Windows PowerShell 5.1 re-encodes `>` output as UTF-16: `& "<git-bash>" -c 'bash "$1" --paths "$2" > "$3"' _ <skill-dir>/scripts/state.sh <repo-root> <RUN_DIR>/baselines/<task-id>.txt`.
- **pi**: ships without subagents. If no installed extension provides a subagent tool, handle the work directly ("Decide whether to orchestrate" in `SKILL.md`). Still create the run directory with `init-run.sh` and run every check through `verify.sh`, which needs that directory, and state in the final summary that no independent `REVIEW` ran.

## Mixed-model and mixed-vendor workers

An external router may send a task to a model from another vendor running in a harness it was not tuned for. Such workers can perform below their usual level, cannot be assumed to load this conversation's skills or read `AGENTS.md`, and outside Claude Code do not load `agents/*.md`. Therefore:

- Put every required rule into the prompt itself: the block from "Standard CONSTRAINTS block", the `VERIFY` and `STATE` commands, and the `REPORT` fields from "Prompt format" in `SKILL.md`.
- Keep each `OBJECTIVE` small and checkable by a concrete command (a named test, build, or script with stated expected output). Split large `IMPLEMENTATION` work instead of relying on worker-side planning.
- If requirements change after dispatch, do not send a mid-task correction: stop the task and re-dispatch with the complete updated spec, naming the changed rule in `EXPECTED_OUTPUT` so the gate verifies it.
- For UI and front-end tasks, the gate or `REVIEW` must run or render the result, not only inspect the diff.
- If your routing setup accepts a per-task reasoning-effort hint, use low or medium effort on trivial and small tasks while still leaving `model` unset.
