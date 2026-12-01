---
name: lean-sci-verification
description: "Use for scientific MATLAB, Python, or Fortran verification, debugging, tests, file output, checkpoints, pipelines, or model runs. Check the changed result on a real slice and distinguish existing stage products from scratch files."
---

# Verify the changed scientific result

Pick the smallest check that can detect a wrong answer for **this change**: one real input file, record, or profile, not a full run. For an optimization, compare old and new on the same input. If the check fails, fix and rerun it instead of stacking new checks.

## Choose a check

| Change | One useful check |
| :--- | :--- |
| Processing or interpolation, such as a ROMS `Process_bry` script | One time and one field on its own grid: shape, level order, and wet-point range. For a refactor, also compare the mask and the maximum absolute difference from the original. |
| File writer, such as `Make_bry`, `Make_ini`, a forcing script, or `to_netcdf` | Write a small output to a temporary location, close it, and read the changed variable back with `ncinfo`/`ncread` or `xarray`. Check dimensions, units, and time origin against the consumer. If concatenation changed, check order and gaps across a file boundary. |
| Diagnostic | One time or profile: shape, unexpected missing or finite values on wet and dry points, and 2–3 scalars that fit the quantity (range with units, wet-area mean, or conservation residual). |
| Figure | Render one panel from the existing product and check orientation, units, and color limits. No upstream rerun and no exported debug image. |

Check the **expected mask**, not a global `NaN` count: land and below-bottom cells can be missing in a diagnostic, while some model inputs need a finite fill. An all-missing wet slice cannot pass on `min(...,'omitnan')` alone. Judge magnitudes by the run's own scale, not a universal threshold.

- **MATLAB:** Use `matlab -batch` or an existing session, and print the file or record and compact results with `disp`/`fprintf`. Run only the relevant `%%` section when the full script would write to a production file.
- **Python:** Slice real data before computing (`isel(time=0)` when `time` is the actual dimension), in an inline command or a temporary script.
- **Fortran:** Use the existing build target, or a compiler syntax check where standalone compilation is meaningful. Report a build as a build, not as a numerical run.
- **Tests:** Run the narrowest existing relevant tests and never weaken a failing one. Add no persistent test, check, or debug files unless requested, even where a generic skill would allow them. Requested tests exercise the changed behavior on a real grid or mask edge case, not a library call or a mock.
- **Tool or data missing:** Lead with `未运行` / `not run` and the reason. Do not substitute mocks, random or fake data, or a port to another language, and label any source-only check as such.

Report the actual slice or command and its result in at most four lines.

## Preserve stage products, add no dumps

- **Identify the consumer.** A file that one script writes and a later script reads is an interface, not a checkpoint: for example, a MAT file saved by `Process_*` and loaded by `Make_*`, `Get_*`, or `Plot_*`. Keep its filename, named fields, shape, precision, and append behavior unless the request changes them. A check may read it as input, but writes elsewhere and never overwrites or appends to the original.
- **Write only established or requested outputs.** Save named variables, never the whole workspace, and keep an existing `-append` or `-v7.3`. In Python, keep intermediates in memory or lazy and preserve coordinates, units, and `_FillValue`.
- **Keep the project clean.** Edit in place: no `_v2` or `_bak` copies, status documents, or unrequested data or image files. Scratch work goes in system temp; remove only what you created and leave the user's archives and untracked data alone. Orchestration records stay outside the project, even if a directory is git-ignored.
- **Checkpoints:** Add one only when requested, or when a batch loop of roughly ten minutes or more makes a rerun costly. Keep one rolling `latest` (plus `best` when optimizing) in an existing cache or output directory or in system temp, written to a temporary file and renamed into place. Never rotate or overwrite scientific products this way.
- **Model runs:** Keep build artifacts in the build directory. Do not change history or restart intervals, add binary dumps, or submit or cancel HPC jobs unless asked.

Under `task-orchestrator`, workers cannot be assumed to load this skill. Before dispatching science-code subagents, read the [science orchestration reference](references/orchestration.md) and pass the slice and the names of any existing stage products.
