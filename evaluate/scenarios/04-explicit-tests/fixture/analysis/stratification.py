import numpy as np

from analysis.constants import G, RHO0


def buoyancy_frequency(rho, z, rho0=RHO0, g=G):
    """Squared buoyancy frequency N^2 in s^-2 between adjacent levels.

    rho   density in kg m^-3; the last axis is the vertical, ordered from the surface down.
          NaN marks levels below the sea floor.
    z     level heights in m, positive up (z <= 0), same length as the last axis of rho.
          The spacing may be uneven.
    Returns N^2 at the midpoints between levels: the last axis is one shorter than rho's.
    NaN in rho stays NaN in every N^2 value that uses that level.
    """
    drho = np.diff(rho, axis=-1)
    dz = np.diff(z)
    return -g / rho0 * drho / dz


def mixed_layer_index(n2, threshold=1e-5):
    """Index of the first midpoint where N^2 exceeds threshold, along the last axis; -1 if none."""
    above = np.nan_to_num(n2, nan=0.0) > threshold
    return np.where(above.any(axis=-1), above.argmax(axis=-1), -1)
