"""Print the area-weighted mean surface speed for each month of data/roms_his.nc."""
import numpy as np
import xarray as xr

from analysis.grid import area_mean, load_grid, u2rho, v2rho

PATH = "data/roms_his.nc"


def main():
    grid = load_grid(PATH)
    with xr.open_dataset(PATH) as ds:
        u = u2rho(ds["u"].values)
        v = v2rho(ds["v"].values)
    speed = np.hypot(u, v)
    for month, value in enumerate(area_mean(speed, grid), start=1):
        print(f"month {month:2d}: {value:.3f} m/s")


if __name__ == "__main__":
    main()
