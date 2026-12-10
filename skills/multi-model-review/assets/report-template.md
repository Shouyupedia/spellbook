# Review report

Write your report in the format of the block below, in English, quoting the user's words in their original language where the wording matters. Keep the five field names exactly: the orchestrator accepts a report only when all five are present, `REVIEWER` holds your name and `VERDICT` holds exactly one of its three values. The notes after the block are for you; leave them out of the report.

```text
REVIEWER: <your name>
VERDICT: <APPROVE | REQUEST_CHANGES | INCOMPLETE>
FINDINGS:
- <name>-1 [blocking | non-blocking | to-confirm] <file:line, or the condition>: <the claim>
  Requirement: <its ID from the brief, or the quoted rule it breaks>
  Expected: <...> Actual: <...> Impact: <...>
  Evidence: <a quoted requirement, a file:line, a command with its actual output, or a minimal counterexample>
CHECKS:
- <the command you ran or the log you read>: <its result>
UNVERIFIED:
- <what you could not check, and why>
```

- `VERDICT`: `APPROVE` means no blocking issue, `REQUEST_CHANGES` at least one, and `INCOMPLETE` that a check the review needed could not be done.
- `FINDINGS`: one item per issue, numbered `<name>-1`, `<name>-2` and so on, or `none`. A to-confirm item says under `Evidence` what information or experiment would settle it.
- `UNVERIFIED`: `none` when you checked everything the review needed.
