# Fix rounds

Read this when a review asks for changes: before you write a round report, and before each fix round. It belongs to "Fix rounds" in `SKILL.md`, which decides whether a round runs at all.

## Round report

A round report, in Simplified Chinese unless asked otherwise and in plain language, gives:

- this round's verdict and the result of the acceptance check
- each `blocking` finding with `file:line`, its evidence, and your view where you disagree
- the fix plan: for each finding, what changes in which files and which `WORK` worker makes it (the one that owns the files, or a fresh one), with a finding against the design given as a decision with options
- the `non-blocking` findings, left alone unless the user asks
- the three choices under "Fix rounds" in `SKILL.md`: fix, fix autonomously, or stop

## In each fix round

- Send the `blocking` findings to the worker that made the change by continuing it with `hc send`, as "Fix rounds" in [herdr.md](herdr.md) describes. It already holds the context. If you made the change yourself, launch a fresh `WORK` worker on the `WORK` model, effort and harness from "Choose models" in `SKILL.md`, its prompt completed by the `PROMPT` worker like any other, with the findings, the changed paths, and the files the fix needs in `SCOPE`. Then continue the same reviewer: ask it to re-check only its `blocking` findings and the hunks changed since, and to run the acceptance check again.
- After a parallel wave, send each of those `blocking` findings to the `WORK` that owns the files it names. A finding that spans several write sets goes to one of those workers, with its `SCOPE` widened to the files involved, and no other worker edits those files in the same round.
- Where a worker's terminal is gone, or you lost track of it after compaction, launch a fresh one under a new name with the findings and the changed paths.
- A message to a worker you continue goes straight to it with `hc send`; only a fresh worker's prompt goes through the `PROMPT` worker.
- If you notice you are re-reading the same files or re-running a command without new information, act or dispatch.
