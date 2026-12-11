# Science code under `multi-agent-cowork`

Read this before writing the first worker prompt when `multi-agent-cowork` dispatches work on scientific Python, MATLAB, or Fortran code. Workers cannot be assumed to load the `science-coding` skill; give them the resolved conventions in the prompt.

## Before dispatching

- **Context:** Resolve the target run and stage once. Name the neighboring script to match, the producer/consumer fields, and the relevant physical conventions (dimensions, vertical sign, grid points, mask, units, EOS, and time reference). Distinguish file metadata from assumptions.
- **Progress records:** Keep them out of the project: the main agent's task list holds progress, and logs go in system temp. For products versus scratch files, see `"Preserve stage products, add no dumps"` in [SKILL.md](../SKILL.md).

## How the science rules map onto multi-agent-cowork

| `multi-agent-cowork` element | Science-code adaptation |
| :--- | :--- |
| **Tests** | Ask a `WORK` task for new tests only when the user requested them. When an existing relevant suite covers the change, name it in GOAL as a check to run; the worker updates only the tests whose asserted behavior the task changes. Otherwise name one real-slice or build check in GOAL as the acceptance check. |
| **SCOPE** | Default limits are `new tests: 0` and `new files: deliverables only`. List requested test files. Name existing stage products to preserve and any intermediate output, stage-interface change, output-frequency change, or HPC job action the user asked for; the science rules exempt exactly what SCOPE names. |
| **Gate** | The worker's physical check must appear in CHECKS with its command and result. If MATLAB/compiler/HPC data is unavailable, a `WORK` worker returns `STATUS: blocked` or `partial` and a `REVIEW` worker cannot return `APPROVE` on that check; both report `"not run"` + reason in BLOCKERS. Do not accept a mock substitute. |
| **REVIEW** | Check the stage interface, target grid and mask, units/EOS, weighting of physical means, and the evidence for the changed result. The acceptance check is the same real-slice or build check, never a new test; when it is slow, pass the log of one run as "Final REVIEW" in `multi-agent-cowork` describes. Unrequested test/debug/data files in the diff are blocking; the experiment's established stage products are not. |

## Science rules for workers

Make this block reach every `WORK` and `REVIEW` worker, and every multi-model reviewer. Add a CONTEXT line `Also read <absolute path of this file>, "Science rules for workers", and follow it.` If the worker cannot read files outside the project, paste the block into the prompt instead, verbatim:

```text
- Scientific code (Python/MATLAB/Fortran): create NO test/check/debug scripts in the
  project, whatever their name, except test files that SCOPE names because the user
  asked for them. Verify with ONE run on a small real slice, or for Fortran with the
  existing build or a compiler syntax check; scratch scripts live in system temp and
  are deleted.
- Preserve established stage outputs and their consumer-facing variable names, shapes,
  precision and append behavior. Read real data as input, but write check output to a
  temporary location and never overwrite an existing product. NO extra intermediate
  data/image dumps or whole-workspace MATLAB saves; do not change model restart/history
  output frequency; do not submit or cancel HPC jobs. The one exception: an interface
  change, output, frequency change or job action that SCOPE names because the user
  asked for it.
- Never fill land NaN/_FillValue with 0 before derivatives/filters/integrals of
  tracers (closed-face normal velocity = 0 is allowed if it matches the model BC).
- Keep the stated dimension order, vertical sign, grid points, units, EOS and averaging
  definition. For physical area/volume means use the relevant wet metrics. Keep
  existing per-file, per-time or per-level loops instead of loading a full 4-D field;
  in scalar loops over Fortran/MATLAB arrays put the first index innermost.
- If MATLAB, the compiler or the data is unavailable, report the check as "not run"
  with the reason in BLOCKERS (WORK also sets STATUS to blocked or partial; a
  multi-model reviewer uses UNVERIFIED and VERDICT: INCOMPLETE). Never replace it
  with mocks, random data or a port to another language.
- Report the chosen record, grid/shape and relevant mask/value comparison in CHECKS;
  for a build or syntax check only, report the command and compiler result.
```
