# Parallel dispatch

Read this before dispatching two or more subagents at once. It belongs to "Parallel dispatch" in `SKILL.md`.

Fan out when it saves real time and the pieces will not get in each other's way; otherwise run them in order.

**Fan out when ALL of these hold:**
- The pieces have no dependency on each other's results.
- Each one is big enough to be worth a cold start (writing its context costs less than doing it inline).
- Either they are read-only, or their write sets can be kept apart (see conflict control).

**Do not fan out when ANY of these holds:**
- One piece needs another's output, such as a shared interface that does not exist yet.
- They would edit the same files and the files cannot be split cleanly.
- The total work is small enough that one subagent or inline work is faster.

**Good candidates:**
- `WORK` split by module or directory, once the plan fixes the shared interfaces between them.
- `WORK` on failures that have separate causes.
- `REVIEW` of a large change split by area or by concern (security, performance). Together the reviewers stand in for the single final `REVIEW`, and one of them runs the acceptance check.

**How many:** start from the number of truly independent pieces, and usually keep it to about 3-5 at once. More agents mean more merge work, more quota use and more rate-limit risk. If there are more pieces, run them in waves. A wave needs a host whose subagent tool runs several calls at once, or a harness with one terminal per task ([platforms.md](platforms.md), [herdr.md](herdr.md)); where neither is available, run the pieces in order.

**One setting for the whole run:** every `WORK` in a wave runs on the model, effort and harness the user chose once under "Choose models" in `SKILL.md`. The values go on the dispatch itself: `model` and `effort` on the `Agent` call, or the model and effort flags of the worker command that `hc run` launches. Never put them in the prompt, which keeps the fields of "Prompt format". Where the host cannot pin the model, follow "Platform integration" in `SKILL.md`. A change to the answer after a wave started applies from the next dispatch; ask the user whether to restart the workers already running.

**Conflict control for subagents that write files:**
1. Fix shared contracts first. Settle the interfaces, types, schemas and API shapes that several pieces rely on in the plan, or in one `WORK` task, before fanning out.
2. Give each subagent an explicit write set in `SCOPE`, with no overlap between them.
3. Shared files (lockfiles, package manifests, central registries, route tables, global config) get exactly one owner, or are changed after the wave by one subagent.
4. Writers in the same work tree see each other's half-finished edits. In `SCOPE`, limit each writer to the checks for its own files, and tell it that a failure in a sibling's files is not its to fix.
5. When write sets cannot be fully separated, run the overlapping tasks in order unless worktree isolation is usable. Per host documentation (not verified empirically), `isolation: "worktree"` branches from the default branch rather than the parent `HEAD` and excludes uncommitted changes. A run does not commit midway, so use worktree isolation only when a task does not depend on uncommitted work from earlier tasks.

**After the wave:**
1. Gate each result as in "Flow" in `SKILL.md`, ignoring paths that a sibling owns.
2. Merge worktree results, if any. A merge conflict goes to one `WORK` subagent with both sides and the shared contract as context.
3. Run the build and the test suite once yourself on the settled code, and save the output to a log file outside the repository. If the final `REVIEW` follows with no change in between, give it that log instead of the command.
4. A failure in one branch does not cancel the others unless they depend on it. Send only the failed part back.
5. The final `REVIEW` covers the merged result of all waves, not each branch on its own.

## Through herdr-core

Launch and wait as [herdr.md](herdr.md) describes, with one name and one prompt file per task. Launch the whole wave before waiting on any. Every launch carries the same model, effort and harness. Workers share the repository's working tree, so pieces whose write sets overlap run one after another, not in a wave.

## In Claude Code

- To run subagents in parallel, issue several `Agent` calls in the same message. Calls in separate messages run one after another.
- Give every call the same `effort`, and the same `model` where the host can pin it; "Platform integration" in `SKILL.md` covers the case `Agent` cannot.
- For parallel subagents whose write sets may overlap, set `isolation: "worktree"` only when no uncommitted changes from earlier tasks are needed; otherwise run them in order.
- Use the foreground when the next step needs the results. Use the background when the main agent has other useful work to do meanwhile, then collect every result before the integration check.
- Each parallel subagent is a separate conversation, so a router classifies each one by its own `TASK_TYPE`.
