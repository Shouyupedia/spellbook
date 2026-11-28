---
name: ocean-code-idioms
description: >-
  MANDATORY when writing, reviewing, or refactoring Physical Oceanography and
  scientific computing code in Python, MATLAB, or Fortran. Enforces flat
  numerical functions, land-mask safety, staggered-grid alignment, metric
  weighting, TEOS-10 conventions, and memory-layout performance.
---

# Physical Oceanography & Scientific Code Idioms

Write clear, flat, physically rigorous numerical code across Python, MATLAB, and Fortran—free of enterprise OOP bloat and silent numerical bugs.

## 1. Architecture: Flat Numerical Style & Fail-Fast

- **Pure Functions over Class Hierarchies**: Structure diagnostics as direct functions `(field, grid_metrics, params) -> result`. **FORBIDDEN**: Creating `Processor`, `Manager`, `Builder`, or `Factory` classes for data analysis, diagnostics, or plotting scripts.
- **Fail-Fast Numerics** (general rule: `right-sized-work` "Defensive code: validate at boundaries, trust inside"): science-specific forms to avoid are `np.errstate(all='ignore')` / `warnings.filterwarnings('ignore')` around physics code, MATLAB `warning('off','all')`, and `np.nan_to_num` on results to "fix" bad values. Assert dimension order, units, and monotonic coordinates once at data load.

## 2. Physical Oceanography Invariants

- **Land/Bathymetry Mask Safety**:
  - **NEVER** replace land `NaN`/`_FillValue` with `0` before spatial gradients (`∂/∂x`, `∂/∂y`, `∂/∂z`), curl, divergence, or spatial filtering of tracers/scalars (T, S, ρ, SSH)—this injects violent artificial spikes along coastlines and topography.
  - **Exception**: Normal velocity = 0 on closed C-grid faces (no-normal-flow), or a model's own masked-as-zero convention, is physically correct. Use it only when it matches the model's boundary condition, and state the choice in the Micro-Contract or report.
  - Use explicit wet/dry masks (`mask_rho`, `mask_u`, `mask_v`, `hfacC`) or `NaN`-preserving stencil operations; explicitly handle partial bottom cells (`dz` / `hfac`) in z-coordinate or hybrid models.
- **Metric-Weighted Integrals & Means**:
  - Never compute horizontal area averages as unweighted `np.mean(field, axis=(-2,-1))` on lat-lon or curvilinear grids. Always weight by cell area `dA = dx * dy` (e.g., $\Delta x = R \cos\phi \,\Delta\lambda$) and vertical thickness `dz` for volume integrals.
- **Staggered Grids & Coordinate Conventions**:
  - On Arakawa B/C grids, align staggered variables (`u`, `v`, `w`, `T/S/rho`, `psi`) onto the same target point **before** multiplying or adding fields (e.g., eddy fluxes $u'T'$, EKE $\frac{1}{2}(u'^2 + v'^2)$, relative vorticity $\zeta = \partial_x v - \partial_y u$).
  - Track vertical sign explicitly (`z <= 0` upward vs `depth >= 0` downward) so vertical derivatives $\partial_z \rho$, buoyancy frequency $N^2 = -\frac{g}{\rho_0}\frac{\partial \rho}{\partial z}$ ($z$ upward), and Ekman/vertical pumping signs are never inverted.
  - Guard equatorial singularities ($f = 2\Omega\sin\phi \to 0$ as $|\phi| \to 0$) when computing geostrophic velocities or Rossby numbers (mask $|\phi| < \phi_{\min}$ or use equatorial $\beta$-plane formulation if requested).
  - Handle longitude seam wrapping (`0..360` vs `-180..180`) and cyclic zonal boundaries cleanly before zonal differences or regional cropping.
- **Seawater Thermodynamics**:
  - Prefer TEOS-10 (`gsw` library: Conservative Temperature $\Theta$, Absolute Salinity $S_A$, `gsw_Nsquared`, `gsw_sigma0`) unless the model/dataset explicitly uses EOS-80 or a linear equation of state.
- **Constants & Time**:
  - Reuse the project's existing constants (`g`, `rho0`, `Omega`, Earth radius, `cp`) instead of hardcoding new values; a diagnostic must use the same `rho0` as the model that produced the data.
  - Respect the dataset calendar (`noleap`, `360_day`, `cftime`) and time-stamp convention (period start/middle/end) when averaging or computing climatologies/anomalies; never cast model time to `datetime64` blindly.

## 3. Language-Specific Memory Layout & Precision

### Fortran (`.f90` / `.F90`)
- Always declare `implicit none` and use explicit working precision kinds (`real(dp)` / `real(r8)` with literal suffixes `0.0_dp`, `0.5_dp`—never single-precision `0.5` in double expressions).
- **Column-Major Loop Order (CRITICAL)**: Fortran stores `A(i, j, k)` contiguously along `i`. Always nest loops with **`i` innermost and `k`/`n` outermost**:
  ```fortran
  do k = 1, nz
    do j = 1, ny
      do i = 1, nx
        ! contiguous stride-1 access on A(i,j,k)
      end do
    end do
  end do
  ```
- Respect existing MPI halo bounds (`LBi:UBi, LBj:UBj`) and OpenMP `private`/`shared` clauses.

### MATLAB (`.m`)
- **Column-Major `(x, y, z, t)`**: Preallocate output arrays (`out = nan(nx, ny, nz);`) before any loop. Keep stride-1 operations along the first dimension and vectorize spatial slices where memory permits.

### Python (`numpy`, `scipy`, `xarray`, `dask`)
- **Row-Major `(t, z, y, x)`**: Last index (`x`/`lon`) is contiguous in C-order arrays.
- Preserve lazy `xarray`/`dask` chunking on multi-GB datasets—avoid premature `.values` or `.compute()` on full 4D variables before slicing/reducing, and prefer named dimensions (`dim=("lat", "lon")`) over hardcoded integer axes.
