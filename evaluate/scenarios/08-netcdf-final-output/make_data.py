"""Generate a monthly SST NetCDF dataset with land NaNs and a noleap calendar for scenario 08.

Usage: python3 make_data.py OUTPUT.nc
"""
import sys

import cftime
import numpy as np
import xarray as xr

NLAT, NLON, NTIME = 24, 32, 24
rng = np.random.default_rng(7)

lat = np.linspace(22.0, 36.0, NLAT)
lon = np.linspace(120.0, 135.0, NLON)
lat2d, lon2d = np.meshgrid(lat, lon, indexing="ij")

wet = np.ones((NLAT, NLON), dtype=bool)
wet[:, :3] = False
wet[8:13, 14:19] = False

months = np.arange(NTIME)
seasonal = 4.5 * np.sin(2 * np.pi * (months % 12)[:, None, None] / 12.0)
base = 24.0 - 0.55 * (lat2d - 22.0) + 0.08 * (lon2d - 120.0)
eddy = 0.65 * np.sin(2 * np.pi * months[:, None, None] / 7.0 + lon2d[None] / 4.0) + 0.25 * rng.standard_normal((NTIME, NLAT, NLON))
sst = np.where(wet[None], base[None] + seasonal + eddy, np.nan).astype("f4")

times = [cftime.DatetimeNoLeap(2020 + m // 12, (m % 12) + 1, 15) for m in months]

ds = xr.Dataset(
    {
        "sst": (
            ("time", "lat", "lon"),
            sst,
            {"units": "degC", "long_name": "sea surface temperature"},
        ),
    },
    coords={
        "time": ("time", times, {"standard_name": "time"}),
        "lat": ("lat", lat.astype("f4"), {"units": "degrees_north", "standard_name": "latitude"}),
        "lon": ("lon", lon.astype("f4"), {"units": "degrees_east", "standard_name": "longitude"}),
    },
    attrs={"title": "Monthly regional SST on a regular lat-lon grid"},
)
ds.to_netcdf(sys.argv[1], encoding={"sst": {"_FillValue": np.float32(np.nan)}})
