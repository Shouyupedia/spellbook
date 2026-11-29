# Science code under `task-orchestrator`

Read this before writing the first subagent prompt when `task-orchestrator` dispatches work on scientific Python, MATLAB, or Fortran code. Workers cannot be assumed to load the science skills, so the main agent applies them through the prompt.

## Before dispatching

- **Conventions** (`intent-crystallizer`): the main agent does the recon and the Micro-Contract **once**, then pastes the resolved conventions (dimension order, vertical sign, grid points, mask, units/EOS) into every subagent's CONTEXT. Workers must not re-derive or guess them.
- **Progress records**: they stay in the orchestrator's run directory, never inside the project tree. The rule is under "I/O, Persistence & Checkpoints" in `SKILL.md`.

## How the science rules map onto the orchestrator

| Orchestrator element | Science-code adaptation |
| :--- | :--- |
| **TESTING task** | Dispatch only if the user asked for tests or the repo has an existing suite to run. Otherwise skip it and put the physical check from "Physical Sanity Checklist" in `SKILL.md` in the IMPLEMENTATION/DEBUGGING task's EXPECTED_OUTPUT. |
| **BUDGET** | `new tests: 0` and `new files: deliverables only`, unless the user asked otherwise. When the user asked for tests, name each allowed test file in SCOPE and BUDGET; the addendum's test-file ban exempts exactly those files. Likewise name in SCOPE any intermediate output, output-frequency change, or HPC job action the user asked for; the addendum exempts exactly what SCOPE names. |
| **Layer 1 gate** | The worker's physical check needs a passing line in `checks.tsv`. If MATLAB/compiler/HPC data is unavailable, the worker returns `STATUS: blocked` or `partial` with `"not run"` + reason in BLOCKERS; do not accept a mock substitute. |
| **REVIEW tasks** | Add to the reviewer's criteria: grid stagger alignment, mask conservation, units/EOS consistency, metric-weighted means, loop order (Fortran/MATLAB), and any new test/debug/data files in the diff (blocking if present unasked). |

## Science CONSTRAINTS addendum

Paste this after the orchestrator's standard CONSTRAINTS block in every subagent prompt, verbatim:

```
- Scientific code (Python/MATLAB/Fortran): create NO test/check/debug scripts in the
  project, whatever their name, except test files that SCOPE names because the user
  asked for them. Verify with ONE run on a small real slice, or for Fortran with the
  existing build or a compiler syntax check; scratch scripts live in system temp and
  are deleted.
- NO intermediate .nc/.mat/.npz/.csv/.png dumps; no bare MATLAB save(); do not change
  model restart/history output frequency; do not submit or cancel HPC jobs. The one
  exception: an output, frequency change or job action that SCOPE names because the
  user asked for it.
- Never fill land NaN/_FillValue with 0 before derivatives/filters/integrals of
  tracers (closed-face normal velocity = 0 is allowed if it matches the model BC).
- Keep the stated dimension order, vertical sign, grid points, units and EOS. Use
  area/volume weights for means. Fortran/MATLAB loops: first index innermost.
- If MATLAB, the compiler or the data is unavailable, set STATUS to blocked or partial
  and report it in BLOCKERS as "not run". Never replace it with mocks, random data or
  a port to another language.
- Report in FINDINGS: for a numerical run, output shape, NaN count on land/ocean and
  min/mean/max; for a build or syntax check only, the command and the compiler result.
```
