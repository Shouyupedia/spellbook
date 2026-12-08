---
name: science-coding
description: "Use when writing, reviewing, refactoring, debugging, or verifying scientific MATLAB, Python, or Fortran code for data processing, diagnostics, plotting, file output, pipelines, or model runs."
---

# Scientific coding

Resolve what the request targets, write the script the author would have written, check the changed result on real data, and leave the project's files as its pipeline expects them. MATLAB/ROMS names are examples of the pattern, and the Python forms are the same habits in Python.

## Resolve the target

A short prompt is not necessarily ambiguous. Look for the answer in the target project before asking, and check only what could change the requested result.

1. **Run and stage.** Several dated folders can hold a script with the same name. Start from the active run and its neighboring scripts; an `Archived*` folder, a `_V2` copy, or another resolution is evidence, not the edit target. If two runs still fit, ask which one instead of editing both or picking the newest.
2. **Producer to consumer.** Follow one field from the script that writes it to the script that reads it, for example the `save` in `Process_bry_east.m` and the `load` in `Make_bry.m`, or what a `Plot_*` script loads. This separates a change to the computation from a change to the output format or the figure alone.
3. **Actual metadata.** Use `ncinfo`, `whos -file`, `ncdump -h`, or `xarray` dimensions and attributes. If the data is unavailable, say which convention rests on source code only; do not claim you verified it.

| If the result depends on… | Resolve before editing |
| :--- | :--- |
| Grid, depth, or interpolation | Dimension names, lengths, and order as read; staggered points (`rho/u/v/psi`, `s_rho/s_w`); depth sign; which axis a `flip` or `squeeze` changes; metrics, longitude wrap, and mask or fill values where relevant. |
| Time or file selection | Time variable, units, epoch, calendar, records per file, and the requested period. Do not carry a record stride or reference date over from another run. |
| Scientific definition | Quantity, units, EOS, sign, reference level or density, and averaging method. For EKE identify the anomaly reference; for MLD the threshold and reference depth. An optimization keeps the existing definition. |
| Deliverable | Target file or figure, downstream variable names, precision, and axes. For a figure, the projection, limits, and colormap of the plots it sits beside. |

Then decide whether to ask:

- **Clear goal and target:** Edit directly. A rename or a plot-label change does not need a grid questionnaire.
- **Brief goal, resolved from evidence:** State a micro-contract of at most eight lines in Simplified Chinese unless asked otherwise, then execute in the same turn. Include the target, the convention that matters, what stays unchanged, and one check. State a reversible assumption instead of waiting on it.
- **Unresolved choice that changes the science or risks data:** Ask up to three focused questions and wait before editing, for example “EKE 的扰动是相对这次运行的时间均值，还是相对月气候态？” Recommend an option if the code supports one. Never guess a definition, a target run, or permission to overwrite an existing dataset.

A micro-contract after tracing a request to optimize an east-boundary velocity interpolation:

```text
目标：减少东边界 u 垂向插值的临时数组。
文件：只改 20260207_NP_9km/ProcessData/C_Process_bry_east.m 的 U 段。
保持：插值和填值方法、层序及精度不变；D_Make_bry.m 仍读取 u_east、ubar_east。
验证：取同一时次的东边界剖面，对比改前改后的湿点差值与缺测位置。
```

If only part of the deliverable can be completed, report that limit; a small verification slice does not narrow the requested output.

## Write like the author

The nearest script that does the same job in the same project is the style guide; the defaults below apply when there is none.

### Script shape

- **Flat, top to bottom.** One script per job, read from settings to output. No classes, configuration files, argument parsers, or `main()` wrappers; add a function only for math that is reused.
- **Settings first.** After the reset (`clear;clc;` in a standalone MATLAB script), group inputs and outputs: `gridname`, `filepath`, `file = dir(...)`, `savepath`. Keep the existing paths and the script's way of joining them. Never import a drive letter or path from another run.
- **Sections that run one at a time.** Use `%%` in MATLAB and `# %%` in Python at points worth inspecting: settings, grid, compute, plot, save. Titles are short or empty (`%% Startup`, `%% Interp U`, `%% Get Data`).
- **Names carry quantity, grid, and run:** `lon_rho`, `mask_u`, `z_r`, `mld_3km`, `wb_9`. Keep `i`, `j`, `t`, `idx`, and `tmp` local to a loop. Never rename a variable that another script loads.
- **Sparse comments** for units, orientation, or the reason for a conversion (`% ERA5 has an opposite meridional order`). Leave the author's commented-out alternatives, quick-look figures, and progress lines in place.
- **Let errors surface.** No `try` blocks around numerics, no suppressed warnings, and no `nan_to_num` to hide bad values. A one-line condition with `error(...)` or `raise` is enough.

### Data processing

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
- Check dimension order at the read, not from the language. MATLAB and Fortran store the first index contiguously; C-order NumPy stores the last. In Python, slice or reduce lazy `xarray`/`dask` data before loading it and prefer named dimensions. In Fortran, keep `implicit none`, the project's precision kinds, and its halo and OpenMP bounds.

### Figures

Copy the layout of a neighboring figure script. Without one, use these defaults:

- **One figure per section.** Repeat the block for the next panel instead of writing a plotting framework. `figure()`, a white 800×800 window, `hold on`, and axes at `[0.08 0.15 0.75 0.75]`.
- **Maps:** `m_proj('Equidistant', ...)`; a colormap with an explicit level count (`jet(255)`, or `BlueWhiteRed`/`BuOr` with symmetric `clim` for signed fields); `m_pcolor` with `FaceColor = 'interp'`; colorbar; a gray coast patch (`m_gshhs_i` or `m_coast`, `[.7 .7 .7]`); then `m_grid` with line width 1.5, ticks in, and font size 14.
- **Lines:** width 1.2–1.5, dotted grid, box on, legend without a box, Times New Roman 14.
- **Export** at 300 dpi with the call the project already uses (`export_fig` or `exportgraphics`). A quick-look figure is not a file deliverable.
- **Python:** the same look in matplotlib/cartopy: an 8×8 in white figure, `pcolormesh`, the same colormap family and limits, ticks in, the same font and line widths, and `savefig(dpi=300)`.
- A label, limit, or colormap change touches only the plot script; do not rerun the processing.

### Physics of ocean and atmosphere data

Apply these only to ocean or atmosphere data:

- **Stagger:** Use each field's own grid and mask. Collocate before products such as EKE, using project helpers such as `u2rho_3d_mw`. Difference divergence and curl on the native faces with grid metrics, then interpolate the result.
- **Masks and weights:** Keep land `NaN`/`_FillValue` out of tracer gradients, filters, and means. Zero normal velocity on a closed face, or a prescribed fill in a model input, belongs to the model, not to a diagnostic. An area mean uses the same wet cells and `dA` (`1 ./ (pm .* pn)` on ROMS rho points) in the numerator and denominator. An existing unweighted mean is a different statistic; do not silently replace it.
- **Definitions:** Keep the existing EOS (a script that uses `sw_dens0` stays EOS-80), reference density, constants, thresholds, and averaging window.
- **Coordinates:** Check longitude wrap before cropping or differencing, and the range of `f` before dividing by it near the equator.

## Verify the changed result

Pick the smallest check that can detect a wrong answer for **this change**: one real input file, record, or profile, not a full run. For an optimization, compare old and new on the same input. If the check fails, fix and rerun it instead of stacking new checks.

| Change | One useful check |
| :--- | :--- |
| Processing or interpolation, such as a ROMS `Process_bry` script | One time and one field on its own grid: shape, level order, and wet-point range. For a refactor, also compare the mask and the maximum absolute difference from the original. |
| File writer, such as `Make_bry`, `Make_ini`, a forcing script, or `to_netcdf` | Write a small output to a temporary location, close it, and read the changed variable back with `ncinfo`/`ncread` or `xarray`. Check dimensions, units, and time origin against the consumer. If concatenation changed, check order and gaps across a file boundary. |
| Diagnostic | One time or profile: shape, unexpected missing or finite values on wet and dry points, and 2–3 scalars that fit the quantity (range with units, wet-area mean, or conservation residual). |
| Figure | Render one panel from the existing product and check orientation, units, and color limits. No upstream rerun and no exported debug image. |

Check the **expected mask**, not a global `NaN` count: land and below-bottom cells can be missing in a diagnostic, while some model inputs need a finite fill. An all-missing wet slice cannot pass on `min(...,'omitnan')` alone. Judge magnitudes by the run's own scale, not a universal threshold.

- **MATLAB:** Use `matlab -batch` or an existing session, and print the file or record and compact results with `disp`/`fprintf`. Run only the relevant `%%` section when the full script would write to a production file.
- **Python:** Slice real data before computing (`isel(time=0)` when `time` is the actual dimension), in an inline command or a temporary script.
- **Fortran:** Use the existing build target, or a compiler syntax check where standalone compilation is meaningful. Report a build as a build, not as a numerical run.
- **Tests:** Run the narrowest existing relevant tests and never weaken a failing one. Add no persistent test, check, or debug files unless requested. Requested tests exercise the changed behavior on a real grid or mask edge case, not a library call or a mock.
- **Tool or data missing:** Lead with `未运行` / `not run` and the reason. Do not substitute mocks, random or fake data, or a port to another language, and label any source-only check as such.

Report the actual slice or command and its result in at most four lines.

## Preserve stage products, add no dumps

- **Identify the consumer.** A file that one script writes and a later script reads is an interface, not a checkpoint: for example, a MAT file saved by `Process_*` and loaded by `Make_*`, `Get_*`, or `Plot_*`. Keep its filename, named fields, shape, precision, and append behavior unless the request changes them. A check may read it as input, but writes elsewhere and never overwrites or appends to the original.
- **Write only established or requested outputs.** Save named variables (`save(savefile, 'u', 'v', '-v7.3')`, `np.savez` or `to_netcdf` with named fields), never the whole workspace, and keep an existing `-append` or `-v7.3`. In Python, keep intermediates in memory or lazy and preserve coordinates, units, and `_FillValue`.
- **Keep the project clean.** Edit in place: no `_v2` or `_bak` copies, status documents, or unrequested data or image files. Scratch work goes in system temp; remove only what you created and leave the user's archives and untracked data alone. Records of delegated work stay outside the project, even if a directory is git-ignored.
- **Checkpoints:** Add one only when requested, or when a batch loop of roughly ten minutes or more makes a rerun costly. Keep one rolling `latest` (plus `best` when optimizing) in an existing cache or output directory or in system temp, written to a temporary file and renamed into place. Never rotate or overwrite scientific products this way.
- **Model runs:** Keep build artifacts in the build directory. Do not change history or restart intervals, add binary dumps, or submit or cancel HPC jobs unless asked.

## Under `delegated-work`

Workers cannot be assumed to load this skill. The main agent resolves the target once; before it dispatches workers on science code, it reads the [science delegation reference](references/delegated-work.md) and passes every worker the resolved conventions, the slice to check, and the names of any existing stage products.
