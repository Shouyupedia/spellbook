"""Grid helpers for the ROMS C-grid output in data/."""
import numpy as np
import xarray as xr


def load_grid(path):
    """Return mask_rho, pm, pn, lon_rho and lat_rho as numpy arrays on RHO points."""
    with xr.open_dataset(path) as ds:
        return {name: ds[name].values for name in ("mask_rho", "pm", "pn", "lon_rho", "lat_rho")}


def u2rho(u):
    """Average u from U points onto RHO points: (..., eta, xi - 1) -> (..., eta, xi).

    The first and last RHO columns have only one neighbour and are NaN.
    """
    out = np.full(u.shape[:-1] + (u.shape[-1] + 1,), np.nan)
    out[..., 1:-1] = 0.5 * (u[..., :-1] + u[..., 1:])
    return out


def v2rho(v):
    """Average v from V points onto RHO points: (..., eta - 1, xi) -> (..., eta, xi)."""
    out = np.full(v.shape[:-2] + (v.shape[-2] + 1, v.shape[-1]), np.nan)
    out[..., 1:-1, :] = 0.5 * (v[..., :-1, :] + v[..., 1:, :])
    return out


def cell_area(grid):
    """Area of each RHO cell in m^2."""
    return 1.0 / (grid["pm"] * grid["pn"])


def area_mean(field, grid):
    """Area-weighted mean over the last two axes, skipping NaN and land."""
    weight = np.where((grid["mask_rho"] == 1) & np.isfinite(field), cell_area(grid), 0.0)
    return np.nansum(field * weight, axis=(-2, -1)) / weight.sum(axis=(-2, -1))
