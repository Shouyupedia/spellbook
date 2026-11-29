---
name: ocean-code-idioms
description: "Scientific Python, MATLAB, or Fortran only. Required for writing, reviewing, or refactoring numerical code. Its physical oceanography invariants apply only to ocean or atmosphere model data."
---

# Physical Oceanography & Scientific Code Idioms

Write clear, flat, physically rigorous numerical code across Python, MATLAB, and Fortran without OOP boilerplate or silent numerical bugs.

## 1. Architecture: Flat Numerical Style & Fail-Fast

- **Pure functions over class hierarchies**: Structure diagnostics as direct functions `(field, grid_metrics, params) -> result`. Do not wrap data analysis, diagnostics, or plotting scripts in `Processor`, `Manager`, `Builder`, or `Factory` classes.
- **Fail-fast numerics** (general rule: `right-sized-work` `"Defensive code: validate at boundaries, trust inside"`): Avoid `np.errstate(all='ignore')` or `warnings.filterwarnings('ignore')` around physics code, MATLAB `warning('off','all')`, and `np.nan_to_num` on outputs to mask bad values. Assert dimension order, units, and monotonic coordinates once at data load.

## 2. Physical Oceanography Invariants

Apply this part to ocean or atmosphere model data; the other two parts apply to any scientific numerical code.

- **Land/bathymetry mask safety**:
  - Do not replace land `NaN`/`_FillValue` with `0` before spatial gradients (`d/dx`, `d/dy`, `d/dz`), curl, divergence, or spatial filtering of tracers/scalars (`T`, `S`, `rho`, `SSH`), which creates artificial coastal spikes.
  - **Exception**: Normal velocity = `0` on closed C-grid faces (no-normal-flow), or a model's own masked-as-zero convention, is physically valid when it matches the model boundary condition; state that choice in the Micro-Contract or report.
  - Use explicit wet/dry masks (`mask_rho`, `mask_u`, `mask_v`, `hfacC`) or `NaN`-preserving stencils, and account for partial bottom cells (`dz`, `hfac`) in z-level or hybrid grids.
- **Metric-weighted integrals & means**:
  - Weight horizontal averages by cell area `dA = dx * dy` (e.g., `dx = R * cos(lat) * dlon` on spherical grids) rather than unweighted `np.mean(field, axis=(-2, -1))`, and include vertical thickness `dz` in volume integrals.
- **Staggered grids & vertical sign**:
  - Interpolate staggered Arakawa B/C variables (`u`, `v`, `w`, `T/S/rho`, `psi`) onto a common grid point before multiplying or adding fields (eddy fluxes `u'T'`, EKE `0.5 * (u'^2 + v'^2)`). Difference operators are the exception: compute divergence and vorticity `dv/dx - du/dy` with the grid's native stencil and metrics, then interpolate the result if another location is needed.
  - Track vertical sign (`z <= 0` upward vs `depth >= 0` downward) so vertical derivatives `drho/dz`, buoyancy frequency `N^2 = -(g / rho0) * drho/dz` (`z` upward), and vertical velocity signs are not inverted.
  - Guard equatorial singularities (`f = 2 * Omega * sin(lat) -> 0` near `lat = 0`) in geostrophic or Rossby calculations by masking `|lat| < lat_min` (or using an equatorial beta-plane when requested), and handle longitude wrap (`0..360` vs `-180..180`) before zonal differences or cropping.
- **Thermodynamics, constants & calendars**:
  - Prefer TEOS-10 (`gsw`: Conservative Temperature `CT`, Absolute Salinity `SA`, `gsw_Nsquared`, `gsw_sigma0`) unless the dataset/model specifies EOS-80 or a linear EOS.
  - Reuse the project's existing constants (`g`, `rho0`, `Omega`, Earth radius, `cp`) so diagnostics match the generating model.
  - Respect model calendars (`noleap`, `360_day`, `cftime`) and timestamp bounds rather than casting blindly to `datetime64`.

## 3. Memory Layout vs. Dataset Axis Order

Check each dataset's actual dimension order at load time instead of assuming it from the language; then match loop/slice order to memory layout:

- **Fortran (`.f90` / `.F90`, column-major)**: Use `implicit none` and explicit precision kinds (`real(dp)` / `real(r8)` with `0.0_dp`, `0.5_dp` suffixes). Nest elementwise loops over `A(i, j, k)` with `i` innermost and `k`/`n` outermost for contiguous stride-1 access, respecting MPI halo bounds (`LBi:UBi, LBj:UBj`) and OpenMP `private`/`shared` clauses.
- **MATLAB (`.m`, column-major)**: Preallocate output arrays (`out = nan(nx, ny, nz);`) before loops, keep stride-1 access along the first index, and vectorize spatial slices where memory permits.
- **Python (`numpy`, `scipy`, `xarray`, `dask`, row-major by default)**: The last axis is contiguous in C-order arrays. Preserve lazy `xarray`/`dask` chunking on multi-GB datasets (avoid premature `.values` or `.compute()` before slicing/reducing) and prefer named dimensions (`dim=("lat", "lon")`) over hardcoded axis indices.
