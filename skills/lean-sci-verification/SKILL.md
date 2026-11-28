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

- **FORBIDDEN** (unless the user explicitly requests unit tests or a test suite): Adding any test/check/debug script to the project tree (`test_*.py`, `*_test.py`, `check_*.py`, `verify_*.m`, `test_*.f90`, `conftest.py`, `matlab.unittest` classes)—whatever it is named.
- **FORBIDDEN**: Testing trivial language/library behavior (whether imports work, whether getters return attributes, or mocking `xarray`/`netCDF4` objects).
- **FORBIDDEN**: Testing physical ocean routines exclusively on unmasked Gaussian random noise (`randn`) that ignores land `NaN`s, staggered grids, and coordinate metrics.
- **FORBIDDEN**: Writing standalone Fortran `program test_driver` stubs for modules coupled to ocean model state (`USE mod_param`, CPP `#ifdef`, MPI, NetCDF), which triggers endless link-error loops.
- **FORBIDDEN**: Verification ladders—running the same check on multiple slices/orderings/seeds, or stacking smoke + regression + benchmark runs for a routine edit.
- **FORBIDDEN**: Weakening, skipping, or deleting an existing failing test to get a pass. Fix the code or report the failure.

**Allowed**: If the repo already has a test suite covering the edited code, run the narrowest relevant existing tests (`pytest path::name`, `runtests('...')`, `make check`). Do not add new cases to it unasked.

**Precedence over `right-sized-work` ("Tests: proportionate and meaningful")**: For scientific Python/MATLAB/Fortran code, its "0–2 focused tests" and "one regression test per bug fix" budgets do **not** apply; new tests require an explicit user request. Its other test rules (no implementation-mirroring tests, never weaken a failing test, narrowest run first) still hold.

## 2. Language Verification Budget

One check per fix iteration. If it fails, fix and re-run that same check; do not add new kinds of checks.

| Language | Allowed Verification | Cleanup Rule |
| :--- | :--- | :--- |
| **Python** | Run the changed code once on a tiny slice (e.g., `isel(time=0)` of existing data, or an in-memory 20x20 field with land `NaN`s and non-uniform `dx, dy`). Use `python -c` for one-liners; for anything longer, a throwaway script in the **system temp dir** (not the project), run once, then deleted. | Zero files left in the project or temp dir. |
| **MATLAB** | Run once via `matlab -batch "..."` on a single time/depth slice, printing `size`, `min/mean/max`, and `NaN` count. | Zero `test_*.m` or `.mat` files left behind. |
| **Fortran** | Run the project's **existing** build target (`make`, `cmake --build`, the model's build script) or, for a standalone file, a compiler syntax check (`gfortran -fsyntax-only`, `ifx -syntax-only`). Numerical checks come from the project's existing test cases only. | Remove any stray `.o` / `.mod` created outside the build dir. |

**Tool unavailable** (no MATLAB license/binary, compiler missing, build needs the HPC environment, data not on this machine): do **not** substitute mocks, fake data drivers, or a reimplementation in another language. Report `"not run"` (or `"未运行"` when replying in Chinese) + the reason as the first item in the final report.

## 3. Physical Sanity Checklist (Report in <= 4 Lines)

Every numerical verification run must validate these three physical properties rather than code ceremony. A build or syntax check alone (the Fortran row above) has no output to measure: report the command and the compiler result instead.

1. **Grid & Shape Alignment**: Output dimensions and coordinate stagger match target location (e.g., C-grid `u` + `v` interpolated to `rho`/tracer center before computing EKE or divergence).
2. **Mask Conservation**:
   - Land/topography points remain masked (`NaN` / `_FillValue`), not turned into `0` or finite numbers.
   - Interior wet ocean points did not suffer runaway `NaN` expansion (only expected boundary stencil loss, if any) or `Inf` division-by-zero.
3. **Physical Plausibility & Bounds**: Print and check 2–3 diagnostic scalars (min, max, spatial mean, or integral conservation residual) against realistic oceanographic orders of magnitude (e.g., ocean velocities $O(10^{-3}\text{--}2)\,\text{m/s}$, open-ocean $\sigma_\theta \approx 20\text{--}28\,\text{kg/m}^3$ (lower in estuaries/plumes), Coriolis $|f| \sim 10^{-4}\,\text{s}^{-1}$ at mid-latitudes).

## 4. Under `task-orchestrator` (Multi-Agent Runs)

Workers cannot be assumed to load this skill. When `task-orchestrator` dispatches science-code work, read [references/orchestration.md](references/orchestration.md) before writing the first subagent prompt. It maps this skill onto the TESTING task, BUDGET, the Layer 1 gate and the REVIEW criteria, and it holds the **Science CONSTRAINTS addendum** that goes after the orchestrator's standard CONSTRAINTS block in every subagent prompt.
