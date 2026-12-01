---
name: ocean-code-idioms
description: "Use when writing, reviewing, or refactoring scientific MATLAB, Python, or Fortran for data processing or plotting. Match the author's script style: flat sectioned scripts, per-file loops, and the established figure look. Apply ocean-grid physics only to ocean or atmosphere data."
---

# Scientific code idioms

Write the script the author would have written. The nearest script that does the same job in the same project is the style guide; the defaults below apply when there is none. MATLAB/ROMS names are examples of the pattern, and the Python forms are the same habits in Python.

## Script shape

- **Flat, top to bottom.** One script per job, read from settings to output. No classes, configuration files, argument parsers, or `main()` wrappers; add a function only for math that is reused.
- **Settings first.** After the reset (`clear;clc;` in a standalone MATLAB script), group inputs and outputs: `gridname`, `filepath`, `file = dir(...)`, `savepath`. Keep the existing paths and the script's way of joining them. Never import a drive letter or path from another run.
- **Sections that run one at a time.** Use `%%` in MATLAB and `# %%` in Python at points worth inspecting: settings, grid, compute, plot, save. Titles are short or empty (`%% Startup`, `%% Interp U`, `%% Get Data`).
- **Names carry quantity, grid, and run:** `lon_rho`, `mask_u`, `z_r`, `mld_3km`, `wb_9`. Keep `i`, `j`, `t`, `idx`, and `tmp` local to a loop. Never rename a variable that another script loads.
- **Sparse comments** for units, orientation, or the reason for a conversion (`% ERA5 has an opposite meridional order`). Leave the author's commented-out alternatives, quick-look figures, and progress lines in place.
- **Let errors surface.** No `try` blocks around numerics, no suppressed warnings, and no `nan_to_num` to hide bad values. A one-line condition with `error(...)` or `raise` is enough.

## Data processing

Read the grid once with the project's loader, then loop over files, times, or levels. Read only the needed variables, print the filename, compute, and store one slice:

```matlab
clear;clc;
filepath = 'D:/ROMS_Output/KE_3km/';
file = dir([filepath, 'KE_3km_avg_*']);
grd = get_roms_grid([filepath, file(1).name]);
savepath = 'D:/Work/KE_3km/';
%%
sst_3km = nan([size(grd.lon_rho), length(file)]);
for t = 1:length(file)
    temp = ncread([filepath, file(t).name], 'temp');
    disp(file(t).name)

    sst_3km(:, :, t) = mean(temp(:, :, end, :), 4);
end
%%
save([savepath, 'sst_3km.mat'], 'sst_3km')
```

- Preallocate at the target size with `nan(...)` (`np.full(shape, np.nan)`), or zeros for an accumulator. Use `single` only where the output already is.
- Keep the readable loop instead of building a second full 4-D array. In a `parfor`, compute a local row and assign back one slice per iteration; leave the pool size alone.
- Save named variables (`save(savefile, 'u', 'v', '-v7.3')`, `np.savez` or `to_netcdf` with named fields). Keep the names, precision, and append behavior that a later script reads.

## Figures

Copy the layout of a neighboring figure script. Without one, use these defaults:

- **One figure per section.** Repeat the block for the next panel instead of writing a plotting framework. `figure()`, a white 800×800 window, `hold on`, and axes at `[0.08 0.15 0.75 0.75]`.
- **Maps:** `m_proj('Equidistant', ...)`; a colormap with an explicit level count (`jet(255)`, or `BlueWhiteRed`/`BuOr` with symmetric `clim` for signed fields); `m_pcolor` with `FaceColor = 'interp'`; colorbar; a gray coast patch (`m_gshhs_i` or `m_coast`, `[.7 .7 .7]`); then `m_grid` with line width 1.5, ticks in, and font size 14.
- **Lines:** width 1.2–1.5, dotted grid, box on, legend without a box, Times New Roman 14.
- **Export** at 300 dpi with the call the project already uses (`export_fig` or `exportgraphics`). A quick-look figure is not a file deliverable.
- **Python:** the same look in matplotlib/cartopy: an 8×8 in white figure, `pcolormesh`, the same colormap family and limits, ticks in, the same font and line widths, and `savefig(dpi=300)`.
- A label, limit, or colormap change touches only the plot script; do not rerun the processing.

## Physics of ocean and atmosphere data

- **Stagger and depth:** Use each field's own grid and mask. Collocate before products such as EKE, using project helpers such as `u2rho_3d_mw`. Difference divergence and curl on the native faces with grid metrics, then interpolate the result. Check `s_rho` versus `s_w`, depth sign, and level order before any `flip`.
- **Masks and weights:** Keep land `NaN`/`_FillValue` out of tracer gradients, filters, and means. Zero normal velocity on a closed face, or a prescribed fill in a model input, belongs to the model, not to a diagnostic. An area mean uses the same wet cells and `dA` (`1 ./ (pm .* pn)` on ROMS rho points) in the numerator and denominator. An existing unweighted mean is a different statistic; do not silently replace it.
- **Definitions:** Keep the existing EOS (a script that uses `sw_dens0` stays EOS-80), reference density, constants, thresholds, and averaging window.
- **Coordinates and time:** Check longitude wrap before cropping or differencing, the range of `f` before dividing by it near the equator, and the file's own time units, epoch, and calendar.

## Memory layout

Check dimension order at the read, not from the language. MATLAB and Fortran store the first index contiguously; C-order NumPy stores the last. In Python, slice or reduce lazy `xarray`/`dask` data before loading it and prefer named dimensions. In Fortran, keep `implicit none`, the project's precision kinds, and its halo and OpenMP bounds.
