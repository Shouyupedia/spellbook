# Multi-model review as the final review

Read this before the final review when the user chose a multi-model review under "Choose models" in `SKILL.md`. It belongs to "Final REVIEW" in `SKILL.md`.

Read multi-model-review's `SKILL.md` (`<skill-dir>/../multi-model-review/SKILL.md`) and follow it from its start. The user's choice of review mode is the explicit invocation that skill requires, so read the file directly instead of loading it as a skill. Carry over what this run already settled:

- **Target**: the change this run made, normally its uncommitted changes, with the paths your gates saw as the changed files.
- **Request and acceptance**: the user's original request and the acceptance check from the plan. The skill runs that check itself, so do not run it separately.
- **Reviewers**: the reviewer count and each reviewer's model, effort and harness from "Choose models" in `SKILL.md`. Do not ask again.
- **Task list**: put its `Cleanup` item just before `Final REVIEW`.
- **Fixes**: once multi-model-review's "Verify every finding" is done, the confirmed blocking issues are the `blocking` findings of "Fix rounds" in `SKILL.md`, and any one left counts as `REQUEST_CHANGES`. That section decides when to send a round report and when to fix, in place of the same rules in multi-model-review's "Fix rounds"; add the open items and rejected findings to its round report. In each fix round, send the fixes to `WORK` workers as [fix-rounds.md](fix-rounds.md) describes, never in this session (multi-model-review's "Fix rounds" fixes in the session only when invoked directly), then rerun the acceptance check, record a new fingerprint and ask for the re-check as multi-model-review's "Fix rounds" describes.
- **Unverified checks**: a check that multi-model-review's "Verify every finding" leaves open is not a `blocking` finding and starts no fix round. Ask the user where they can settle it, and put what stays open first in the final summary.
- **Summary**: after its cleanup, and after the cleanup under "Fix rounds" in `SKILL.md` has closed your own workers, write one report under "Final summary" in `SKILL.md` that also covers what multi-model-review's "Report and clean up" lists.
