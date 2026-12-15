# Parallel dispatch

Read this before dispatching two or more `WORK` tasks at once. It belongs to "Parallel dispatch" in `SKILL.md`.

Fan out when it saves real time and the pieces will not get in each other's way; otherwise run them in order. Only `WORK` fans out: the final review stays one `REVIEW`, or the multi-model review the user chose, over the whole change.

**Fan out when ALL of these hold:**
- The pieces have no dependency on each other's results.
- Each one is big enough to be worth a cold start (writing its context costs less than doing it inline).
- Their write sets can be kept apart (see conflict control).

**Do not fan out when ANY of these holds:**
- One piece needs another's output, such as a shared interface that does not exist yet.
- They would edit the same files and the files cannot be split cleanly.
- The total work is small enough that one worker or inline work is faster.

**Good candidates:**
- `WORK` split by module or directory, once the plan fixes the shared interfaces between them.
- `WORK` on failures that have separate causes.

**How many:** start from the number of truly independent pieces, and usually keep it to about 3-5 at once. More workers mean more coordination and conflict handling, more quota use and more rate-limit risk. If there are more pieces, run them in waves.

**One setting for the whole run:** every `WORK` in a wave runs on the model, effort and harness the user chose once under "Choose models" in `SKILL.md`. The values go on the worker command that `hc run` launches, never in the prompt, which keeps the fields of "Prompt format". A change to the answer after a wave started applies from the next dispatch; ask the user whether to restart the workers already running.

**Conflict control:** every worker writes to the same working tree.
1. Fix shared contracts first. Settle the interfaces, types, schemas and API shapes that several pieces rely on in the plan, or in one `WORK` task, before fanning out.
2. Give each worker an explicit write set in `SCOPE`, with no overlap between them.
3. Shared files (lockfiles, package manifests, central registries, route tables, global config) get exactly one owner, or are changed after the wave by one worker.
4. Writers see each other's half-finished edits. In `SCOPE`, limit each writer to the checks for its own files, and tell it that a failure in a sibling's files is not its to fix.
5. When write sets cannot be fully separated, run the overlapping tasks one after another, not in a wave.

**Launch and wait** as [herdr.md](herdr.md) describes, with one name and one prompt file per task. Launch the whole wave before waiting on any.

**After the wave:**
1. Gate the wave as in "Flow" in `SKILL.md`: compare the snapshot from before the wave with one taken after it. Every changed path must sit inside the `SCOPE` of one worker in the wave.
2. Run the build and the test suite once yourself on the settled code, and save the output to a log file outside the repository. If the final `REVIEW` follows with no change in between, give it that log instead of the command.
3. A failure in one piece does not cancel the others unless they depend on it. Send only the failed part back.
4. The final review covers the combined result once every wave is done, not each piece on its own.
