---
name: lean-sci-verification
description: >-
  For scientific or oceanographic Python, MATLAB, or Fortran code only.
  MANDATORY BEFORE verifying or debugging such code, or considering any test
  file or test script for it. Replaces bloated unit test suites, mock harnesses,
  and broken Fortran stub drivers with single-shot physical sanity checks.
---

# Lean Scientific Verification

Enforce a strict **Verification Budget**. Scientific code quality is proven by dimensional, mask, and physical invariants on minimal real/realistic slices—not by hundreds of lines of mock unit tests.

## 1. Hard Prohibitions

Unless the user explicitly requests "write unit tests / add a test suite":
- **FORBIDDEN**: Adding any test/check/debug script to the project tree (`test_*.py`, `*_test.py`, `check_*.py`, `verify_*.m`, `test_*.f90`, `conftest.py`, `matlab.unittest` classes)—whatever it is named.
- **FORBIDDEN**: Testing trivial language/library behavior (whether imports work, whether getters return attributes, or mocking `xarray`/`netCDF4` objects).
- **FORBIDDEN**: Testing physical ocean routines exclusively on unmasked Gaussian random noise (`randn`) that ignores land `NaN`s, staggered grids, and coordinate metrics.
- **FORBIDDEN**: Writing standalone Fortran `program test_driver` stubs for modules coupled to ocean model state (`USE mod_param`, CPP `#ifdef`, MPI, NetCDF), which triggers endless link-error loops.
- **FORBIDDEN**: Verification ladders—running the same check on multiple slices/orderings/seeds, or stacking smoke + regression + benchmark runs for a routine edit.
- **FORBIDDEN**: Weakening, skipping, or deleting an existing failing test to get a pass. Fix the code or report the failure.

**Allowed**: If the repo already has a test suite covering the edited code, run the narrowest relevant existing tests (`pytest path::name`, `runtests('...')`, `make check`). Do not add new cases to it unasked.

**Precedence over `right-sized-work` §3**: For scientific Python/MATLAB/Fortran code, its "0–2 focused tests" and "one regression test per bug fix" budgets do **not** apply; new tests require an explicit user request. Its other test rules (no implementation-mirroring tests, never weaken a failing test, narrowest run first) still hold.

## 2. Language Verification Budget

One check per fix iteration. If it fails, fix and re-run that same check; do not add new kinds of checks.

| Language | Allowed Verification | Cleanup Rule |
| :--- | :--- | :--- |
| **Python** | Run the changed code once on a tiny slice (e.g., `isel(time=0)` of existing data, or an in-memory 20x20 field with land `NaN`s and non-uniform `dx, dy`). Use `python -c` for one-liners; for anything longer, a throwaway script in the **system temp dir** (not the project), run once, then deleted. | Zero files left in the project or temp dir. |
| **MATLAB** | Run once via `matlab -batch "..."` on a single time/depth slice, printing `size`, `min/mean/max`, and `NaN` count. | Zero `test_*.m` or `.mat` files left behind. |
| **Fortran** | Run the project's **existing** build target (`make`, `cmake --build`, the model's build script) or, for a standalone file, a compiler syntax check (`gfortran -fsyntax-only`, `ifx -syntax-only`). Numerical checks come from the project's existing test cases only. | Remove any stray `.o` / `.mod` created outside the build dir. |

**Tool unavailable** (no MATLAB license/binary, compiler missing, build needs the HPC environment, data not on this machine): do **not** substitute mocks, fake data drivers, or a reimplementation in another language. Report "未运行" + the reason as the first item in the final report.

## 3. Physical Sanity Checklist (Report in <= 4 Lines)

Every verification check must validate these three physical properties rather than code ceremony:

1. **Grid & Shape Alignment**: Output dimensions and coordinate stagger match target location (e.g., C-grid `u` + `v` interpolated to `rho`/tracer center before computing EKE or divergence).
2. **Mask Conservation**:
   - Land/topography points remain masked (`NaN` / `_FillValue`), not turned into `0` or finite numbers.
   - Interior wet ocean points did not suffer runaway `NaN` expansion (only expected boundary stencil loss, if any) or `Inf` division-by-zero.
3. **Physical Plausibility & Bounds**: Print and check 2–3 diagnostic scalars (min, max, spatial mean, or integral conservation residual) against realistic oceanographic orders of magnitude (e.g., ocean velocities $O(10^{-3}\text{--}2)\,\text{m/s}$, open-ocean $\sigma_\theta \approx 20\text{--}28\,\text{kg/m}^3$ (lower in estuaries/plumes), Coriolis $|f| \sim 10^{-4}\,\text{s}^{-1}$ at mid-latitudes).

## 4. Under `task-orchestrator` (Multi-Agent Runs)

Workers do not load this skill, so the main agent maps it onto the orchestrator's task types:

| Orchestrator element | Science-code adaptation |
| :--- | :--- |
| **TESTING task** | Dispatch only if the user asked for tests or the repo has an existing suite to run. Otherwise skip it and put the §3 physical sanity check in the IMPLEMENTATION/DEBUGGING task's EXPECTED_OUTPUT. |
| **BUDGET** | `new tests: 0` and `new files: deliverables only`, unless the user asked otherwise. |
| **Layer 1 gate** | The worker's sanity check needs a passing line in `checks.tsv`. If MATLAB/compiler/HPC data is unavailable, the worker returns `STATUS: blocked` or `partial` with "未运行" + reason in BLOCKERS; do not accept a mock substitute. |
| **REVIEW tasks** | Add to the reviewer's criteria: grid stagger alignment, mask conservation, units/EOS consistency, metric-weighted means, loop order (Fortran/MATLAB), and any new test/debug/data files in the diff (blocking if present unasked). |

**Science CONSTRAINTS addendum** — paste after the orchestrator's standard CONSTRAINTS block in every subagent prompt, verbatim, and put the resolved grid conventions from `intent-crystallizer` in CONTEXT:

```
- Scientific code (Python/MATLAB/Fortran): create NO test/check/debug scripts in the
  project, whatever their name. Verify with ONE run on a small real slice; scratch
  scripts live in system temp and are deleted.
- NO intermediate .nc/.mat/.npz/.csv/.png dumps; no bare MATLAB save(); do not change
  model restart/history output frequency; do not submit or cancel HPC jobs.
- Never fill land NaN/_FillValue with 0 before derivatives/filters/integrals of
  tracers (closed-face normal velocity = 0 is allowed if it matches the model BC).
- Keep the stated dimension order, vertical sign, grid points, units and EOS. Use
  area/volume weights for means. Fortran/MATLAB loops: first index innermost.
- If MATLAB, the compiler or the data is unavailable, set STATUS to blocked or partial
  and report it in BLOCKERS as "not run". Never replace it with mocks, random data or
  a port to another language.
- Report in FINDINGS: output shape, NaN count on land/ocean, min/mean/max.
```
