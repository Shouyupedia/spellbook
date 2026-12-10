# Criteria for implemented work

These criteria apply when the target is implemented work: code, configuration, scripts, or documents delivered as the work itself. Reviewers read this file through the brief, and the orchestrator applies it when verifying their findings. A plan, design or proposal not yet carried out uses [criteria-plan.md](criteria-plan.md) instead.

## Question the review answers

Does the work, as it actually behaves, satisfy the effective requirements and the acceptance criteria in the brief?

## Criteria

Compare each pair:

- The effective requirements against the work's actual behavior.
- The plan or design the work followed, when the brief names one, against what was built.
- The evidence (the acceptance log, tests, observed output) against what the work claims to do.

Judge correctness, regressions, security, performance, maintainability and test quality. Tests should assert behavior and failure paths, not mirror the implementation.

- Establish each requirement from observed behavior and output. A checked task, a statement in a document or commit message, or a zero exit code is a claim to verify.
- Judge the change and the code it affects. A problem that belongs to other unfinished work is reported as such, not charged to this change.
- Where the work departs from its plan because the plan conflicted with the facts, the plan or its documents should say so, with the reason. Lowering a requirement, narrowing the scope or weakening the acceptance check to fit the existing code without saying so is blocking.

## Decision

The final report says whether the work meets the request and its acceptance criteria.
