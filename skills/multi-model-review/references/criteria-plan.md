# Criteria for a plan

These criteria apply when the target is a plan, design or proposal that has not been carried out yet. Reviewers read this file through the brief, and the orchestrator applies it when verifying their findings. Implemented work uses [criteria-implementation.md](criteria-implementation.md) instead.

## Question the review answers

Is the plan complete, sound and implementable, so that carrying it out as written would satisfy the effective requirements?

## Criteria

- Every effective requirement appears in the plan with its original meaning and at full strength: none is dropped, narrowed or weakened.
- The plan's parts agree with each other: goals, design, interfaces, steps, and any spec or task list.
- Each API capability, environment condition and technical assumption the design relies on is backed by evidence (documentation, a probe, existing code) or marked unverified.
- The plan can be carried out as written, and each step says how its result will be verified.
- It covers the edge cases, compatibility concerns and dependencies on shared code that the requirements make relevant.
- It stays within the capabilities and complexity the requirements call for.
- It is judged as a plan: missing implementation code, unchecked tasks and tests that can only run after implementation are expected.

## Decision

The final report says whether implementation can start.
