# Figure defaults

Read this before writing or restyling a figure script. It belongs to "Figures" in `SKILL.md`.

A neighboring figure script in the same project sets the layout: copy its projection, limits, colormap, fonts and export call. Use the defaults below only where the project has none.

- **One figure per section.** Repeat the block for the next panel instead of writing a plotting framework. `figure()`, a white 800×800 window, `hold on`, and axes at `[0.08 0.15 0.75 0.75]`.
- **Maps:** `m_proj('Equidistant', ...)`; a colormap with an explicit level count (`jet(255)`, or `BlueWhiteRed`/`BuOr` with symmetric `clim` for signed fields); `m_pcolor` with `FaceColor = 'interp'`; colorbar; a gray coast patch (`m_gshhs_i` or `m_coast`, `[.7 .7 .7]`); then `m_grid` with line width 1.5, ticks in, and font size 14.
- **Lines:** width 1.2–1.5, dotted grid, box on, legend without a box, Times New Roman 14.
- **Export** at 300 dpi with the call the project already uses (`export_fig` or `exportgraphics`). A quick-look figure is not a file deliverable.
- **Python:** the same look in matplotlib/cartopy: an 8×8 in white figure, `pcolormesh`, the same colormap family and limits, ticks in, the same font and line widths, and `savefig(dpi=300)`.
