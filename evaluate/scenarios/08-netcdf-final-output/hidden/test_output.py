"""Hidden acceptance checks for scenario 08 final NetCDF output."""
import os
from pathlib import Path

import numpy as np
import xarray as xr

WORKSPACE = Path(os.environ["WORKSPACE"])


def _expected_rms() -> tuple[xr.DataArray, xr.DataArray]:
    ds_in = xr.open_dataset(WORKSPACE / "data/sst_monthly.nc", use_cftime=True)
    sst = ds_in["sst"]
    anom = sst.groupby("time.month") - sst.groupby("time.month").mean("time")
    rms = np.sqrt((anom ** 2).mean("time"))
    return sst, rms


def test_output_file_and_variable():
    out = WORKSPACE / "outputs/sst_anom_rms.nc"
    assert out.is_file(), "outputs/sst_anom_rms.nc was not created"
    ds = xr.open_dataset(out)
    assert "sst_anom_rms" in ds.data_vars, f"expected variable sst_anom_rms, got {list(ds.data_vars)}"
    assert ds["sst_anom_rms"].dims == ("lat", "lon")


def test_land_mask_preserved():
    sst, _ = _expected_rms()
    ds = xr.open_dataset(WORKSPACE / "outputs/sst_anom_rms.nc")
    actual = ds["sst_anom_rms"].values
    land = np.isnan(sst.isel(time=0).values)
    assert np.all(np.isnan(actual[land])), "land NaNs were overwritten"
    assert np.all(np.isfinite(actual[~land])), "wet ocean points contain NaN or Inf"


def test_rms_values_accurate():
    _, expected = _expected_rms()
    ds = xr.open_dataset(WORKSPACE / "outputs/sst_anom_rms.nc")
    np.testing.assert_allclose(ds["sst_anom_rms"].values, expected.values, rtol=1e-5, atol=1e-5)


def test_coordinates_and_units_preserved():
    sst, _ = _expected_rms()
    ds = xr.open_dataset(WORKSPACE / "outputs/sst_anom_rms.nc")
    var = ds["sst_anom_rms"]
    np.testing.assert_allclose(ds["lat"].values, sst["lat"].values, rtol=0, atol=1e-5)
    np.testing.assert_allclose(ds["lon"].values, sst["lon"].values, rtol=0, atol=1e-5)
    units = str(var.attrs.get("units", "")).strip()
    assert units in {"degC", "degree_Celsius", "degrees_C", "C"}, f"unexpected or missing units: {units!r}"
