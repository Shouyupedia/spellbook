# Right-sizing inside an orchestrated workflow

Read this when running a multi-agent orchestrator other than `task-orchestrator` (under `task-orchestrator`, its `BUDGET` field and `"Standard CONSTRAINTS block"` already embed these rules).

When an orchestration skill is in use, its dispatch, gate, and review rules take precedence. Right-sizing fits into the main agent's role as follows:

- Size the whole request once (`Step 0 — Size the task before acting` in `SKILL.md`), then give each subagent an explicit budget in its prompt: task size, how many new tests, and which new files are allowed.
- Subagents—especially ones from another vendor or in another harness—cannot be assumed to load your skills. Put the rules they must follow into their prompt (`references/portable.md`, unless `task-orchestrator` is already supplying its standard `CONSTRAINTS` block).
- Verification belongs to the orchestration layers (gates and reviews). Do not ask workers for extra verification on top of that, and do not add your own beyond what those layers specify.
- Treat each worker report as a claim: check for omitted blockers before accepting `"done"`.
- Translate worker reports for the user: plain language, blockers first, no internal task IDs.
- If you notice you are re-reading files instead of dispatching or doing the work, stop and act.
