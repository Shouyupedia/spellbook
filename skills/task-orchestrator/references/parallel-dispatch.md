# Parallel dispatch

Read this before dispatching two or more subagents at once. It belongs to section 3 of `SKILL.md`.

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
1. Run the Layer 1 gate (section 6 of `SKILL.md`) on each result.
2. Merge worktree results. A merge conflict goes to one IMPLEMENTATION subagent with both sides and the shared contract as context.
3. Run an integration check on the merged code: the full build and test suite via `verify.sh` (TESTING when the suite is large). If the final REVIEW follows right away with no change in between, it reads this record instead of running the suite again.
4. A failure in one branch does not cancel the others unless they depend on it. Re-dispatch only the failed part.
5. The final REVIEW (Layer 3) covers the merged result of all waves, not each branch on its own.

## In Claude Code

- To run subagents in parallel, issue several Agent calls in the same message. Calls in separate messages run one after another.
- For parallel subagents whose write sets may overlap, set `isolation: "worktree"`. Each then works on its own copy, and the main agent merges the results.
- Use the foreground when the next step needs the results. Use the background when the main agent has other useful work to do meanwhile, then collect every result before the integration check.
- Each parallel subagent is a separate conversation, so the router classifies each one by its own TASK_TYPE.
