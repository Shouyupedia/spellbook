"""Write a small ROMS-style C-grid history file for scenario 02.

Usage: python3 make_data.py OUTPUT.nc
Land (an island plus the western coast) is NaN in u and v; pm and pn vary in space.
"""
import sys

import numpy as np
import xarray as xr

ETA, XI, NT = 30, 40, 12
rng = np.random.default_rng(42)

lat = np.linspace(30.0, 38.0, ETA)[:, None] * np.ones((1, XI))
lon = np.linspace(120.0, 132.0, XI)[None, :] * np.ones((ETA, 1))
mask_rho = np.ones((ETA, XI))
mask_rho[:, :4] = 0
mask_rho[12:18, 20:26] = 0

dx = 25e3 * np.cos(np.deg2rad(lat)) * (1 + 0.3 * np.linspace(0, 1, XI)[None, :])
dy = 20e3 * (1 + 0.2 * np.linspace(0, 1, ETA)[:, None]) * np.ones((1, XI))

mask_u = mask_rho[:, :-1] * mask_rho[:, 1:]
mask_v = mask_rho[:-1, :] * mask_rho[1:, :]
t = np.arange(NT)[:, None, None]
u = 0.15 + 0.2 * np.sin(2 * np.pi * t / NT + lon[None, :, :-1] / 3) + 0.05 * rng.standard_normal((NT, ETA, XI - 1))
v = -0.05 + 0.15 * np.cos(2 * np.pi * t / NT + lat[None, :-1, :] / 2) + 0.05 * rng.standard_normal((NT, ETA - 1, XI))
u = np.where(mask_u[None] == 1, u, np.nan)
v = np.where(mask_v[None] == 1, v, np.nan)

ds = xr.Dataset(
    {
        "u": (("ocean_time", "eta_u", "xi_u"), u.astype("f4"), {"units": "m s-1", "long_name": "u-momentum component"}),
        "v": (("ocean_time", "eta_v", "xi_v"), v.astype("f4"), {"units": "m s-1", "long_name": "v-momentum component"}),
        "mask_rho": (("eta_rho", "xi_rho"), mask_rho, {"long_name": "mask on RHO-points", "flag_meanings": "land water"}),
        "pm": (("eta_rho", "xi_rho"), 1 / dx, {"units": "m-1", "long_name": "curvilinear coordinate metric in XI"}),
        "pn": (("eta_rho", "xi_rho"), 1 / dy, {"units": "m-1", "long_name": "curvilinear coordinate metric in ETA"}),
        "lon_rho": (("eta_rho", "xi_rho"), lon, {"units": "degree_east"}),
        "lat_rho": (("eta_rho", "xi_rho"), lat, {"units": "degree_north"}),
    },
    coords={"ocean_time": ("ocean_time", np.arange(NT) * 30 * 86400.0, {"units": "seconds since 2020-01-01", "calendar": "noleap"})},
    attrs={"title": "surface velocity, monthly means, ROMS C-grid"},
)
ds.to_netcdf(sys.argv[1])
