---
name: lean-sci-verification
description: "Scientific Python, MATLAB, or Fortran only. Required before verification, debugging, test decisions, file/array output, checkpoints, multi-step data pipelines, or model runs."
---

# Lean Scientific Verification & Artifact Guard

Keep scientific workflows lean: verify numerical changes with minimal real-slice physical checks rather than mock test suites, and keep project trees free of backup copies, status files, and unrequested intermediate dumps.

## 1. Verification Rules & Test Budget

- **No unsolicited test or debug scripts**: Do not add `test_*.py`, `*_test.py`, `check_*.py`, `verify_*.m`, `test_*.f90`, `conftest.py`, `matlab.unittest` classes, or standalone Fortran `program test_driver` stubs for coupled model modules (`USE mod_param`, CPP `#ifdef`, MPI, NetCDF) unless the user explicitly asks for unit tests or a test suite.
- **Even when tests are requested**: Do not test trivial language/library behavior (imports, getters, mocked `xarray`/`netCDF4` objects), do not test ocean routines solely on unmasked `randn` ignoring land `NaN`s, staggered grids, and metrics, and do not stack multi-slice/multi-seed verification ladders.
- **Existing tests**: Never weaken, skip, or delete a failing test to get a pass—fix the code or report the failure. If the repo already has tests covering the edited code, run the narrowest relevant subset (`pytest path::name`, `runtests('...')`, `make check`) without adding unrequested cases.
- **Precedence over `right-sized-work`**: For scientific Python/MATLAB/Fortran, its `"Tests: proportionate and meaningful"` default budgets ("0–2 focused tests", "one regression test per bug fix") do not apply—new test files require an explicit user request.

## 2. Language Verification Budget

Run one check per fix iteration; if it fails, fix and re-run that same check rather than adding new check types.

| Language | Verification | Cleanup |
| :--- | :--- | :--- |
| **Python** | Run once on a tiny slice (`isel(time=0)` of real data, or an in-memory ~20x20 field with land `NaN`s and non-uniform `dx, dy`). Use `python -c` or a throwaway script in the system temp dir, deleted immediately after. | Zero files left in project or temp dir. |
| **MATLAB** | Run once via `matlab -batch "..."` on a single time/depth slice, printing `size`, `min/mean/max`, and `NaN` count. | Zero `test_*.m` or `.mat` files from this check left behind; requested outputs and files that already existed stay. |
| **Fortran** | Run the project's existing build target (`make`, `cmake --build`, model build script) or a standalone syntax check (`gfortran -fsyntax-only`, `ifx -syntax-only`). Numerical runs use existing project test cases only. | Remove stray `.o` / `.mod` outside the build dir. |

**Tool unavailable** (missing MATLAB license/binary, compiler, HPC build environment, or local data): do not substitute mocks, fake data drivers, or ports to another language. Report `"not run"` (or `"未运行"` when replying in Chinese) plus the reason first in the final report.

## 3. Physical Sanity Checklist (Report in <= 4 Lines)

On every numerical check, validate the properties below that apply to the quantity and grid: skip the mask item when the field has no land or topography mask, and use bounds that fit the system when it is not the ocean. For a build/syntax-only check, report the command and compiler result instead:

1. **Grid & shape alignment**: Output dimensions and stagger match the target location (e.g., C-grid `u` and `v` interpolated to `rho`/tracer centers before EKE). C-grid divergence is the exception: difference the normal fluxes on opposite cell faces with the grid metrics, which already lands on tracer centers, instead of interpolating first.
2. **Mask conservation**: Land/topography points stay masked (`NaN` / `_FillValue`, never turned into `0` or finite numbers; closed-face normal velocity `0`, or the model's own masked-as-zero convention, is fine when it matches the model boundary condition), and wet interior points show no runaway `NaN` expansion or `Inf`.
3. **Physical bounds**: Print 2–3 diagnostic scalars (min, max, area-weighted mean, or conservation residual) and check realistic oceanographic orders of magnitude (e.g., speeds `1e-3..2 m/s`, open-ocean `sigma_theta ~ 20..28 kg/m^3`, mid-latitude `|f| ~ 1e-4 s^-1`).

## 4. I/O, Persistence & Checkpoints

- **No litter or intermediate dumps** (extends `right-sized-work` `"Files: leave no litter"` and `science-coding/AGENTS.md`): Judge files by purpose, not extension. Edit source files in place (no `*_v2.*`, `*_bak.*`, `*.orig`), put summaries and progress in the chat reply rather than `CHECKPOINT.md` / `PROGRESS.md` / `REPORT.txt`, and pause only when genuinely blocked rather than after every 1–2 edits. Keep orchestration progress records in `task-orchestrator`'s `"Run directory"`, agent scratch, or system temp—never inside the project tree, even git-ignored (often synced to HPC/shared storage). Check `git status` before finishing and delete any non-deliverable file you created in this task; leave untracked files that were already there, which are often the user's data.
- **Python**: Keep multi-step diagnostics in memory or as lazy `xarray`/`dask` graphs; write to disk only at the final requested output stage, preserving coordinate attributes, units, and `_FillValue` encoding. Print scalar diagnostics instead of saving unrequested debug plots.
- **MATLAB**: Pass explicit variable names when saving is requested—`save(out_file, 'eke', 'lon', 'lat')` (add `'-v7.3'` only for arrays >2 GB or HDF5 chunking). Do not call bare `save('filename.mat')`.
- **Fortran & HPC**: Leave model history/restart intervals (`nhis`, `nrst`, `dumpFreq`) unchanged unless requested, and do not insert unrequested full-field binary `write(unit)` dumps inside time loops; the model's own restart system is the checkpoint mechanism. Keep build artifacts (`.o`, `.mod`, executables) inside the project's designated build directory. Do not submit, cancel, or launch batch/multi-hour jobs (`sbatch`, `qsub`, `scancel`) unless asked—prepare and state the command instead.
- **Checkpoint admission gate**: Add runtime state/data checkpointing only when (1) the user explicitly asks for checkpoint/restart or caching, or (2) a genuinely long-running batch loop (~10+ minutes per run, such as multi-decade archive processing or heavy iterative inversion) makes failure recovery costly. When admitted, enforce all three:
  1. **Rolling overwrite**: Keep at most `latest` (plus `best` when optimizing), overwriting in place rather than accumulating `ckpt_0001`, `ckpt_0002`, ...
  2. **Isolated path**: Write only to an existing project output/cache directory (e.g., `outputs/cache/`) or system temp—never the project root or source directories.
  3. **Atomic write**: Write to `*.tmp` and rename to the target path.

## 5. Under `task-orchestrator`

Workers cannot be assumed to load this skill. Before dispatching science-code subagents, read [references/orchestration.md](references/orchestration.md) for task-type mapping, `BUDGET` rules, and the verbatim **Science CONSTRAINTS addendum**.
