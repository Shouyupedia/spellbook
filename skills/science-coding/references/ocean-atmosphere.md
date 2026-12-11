# Physics of ocean and atmosphere data

Read this before computing a diagnostic, mean, gradient or interpolation on ocean or atmosphere model data. It belongs to "Physics of ocean and atmosphere data" in `SKILL.md`, and applies only to such data.

- **Stagger:** Use each field's own grid and mask. Collocate before products such as EKE, using project helpers such as `u2rho_3d_mw`. Difference divergence and curl on the native faces with grid metrics, then interpolate the result.
- **Masks and weights:** Keep land `NaN`/`_FillValue` out of tracer gradients, filters, and means. Zero normal velocity on a closed face, or a prescribed fill in a model input, belongs to the model, not to a diagnostic. An area mean uses the same wet cells and `dA` (`1 ./ (pm .* pn)` on ROMS rho points) in the numerator and denominator. An existing unweighted mean is a different statistic; do not silently replace it.
- **Definitions:** Keep the existing EOS (a script that uses `sw_dens0` stays EOS-80), reference density, constants, thresholds, and averaging window.
- **Coordinates:** Check longitude wrap before cropping or differencing, and the range of `f` before dividing by it near the equator.
