"""Climatology and spherical area-weight helpers for regional SST."""
import numpy as np
import xarray as xr


def monthly_climatology(da: xr.DataArray) -> xr.DataArray:
    """Return the 12-month climatology over the `time` dimension, preserving NaNs."""
    return da.groupby("time.month").mean("time")


def monthly_anomaly(da: xr.DataArray) -> xr.DataArray:
    """Subtract the 12-month climatology from `da`."""
    clim = monthly_climatology(da)
    return da.groupby("time.month") - clim


def area_mean(da_2d: xr.DataArray) -> float:
    """Cosine-latitude area-weighted spatial mean over (`lat`, `lon`), ignoring land NaNs."""
    weights = np.cos(np.deg2rad(da_2d["lat"]))
    return float(da_2d.weighted(weights).mean(("lat", "lon")).item())
