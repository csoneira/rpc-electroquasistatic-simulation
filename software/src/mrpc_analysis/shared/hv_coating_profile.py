"""Extract the physical top HV coating from a saved 2D nodal state."""
from __future__ import annotations

import numpy as np


def top_hv_coating_profile(cfg, x_m, z_m, potential_V):
    """Thickness-weighted mean over the physical coating, on the detector span.

    The stack includes every gas gap as well as all glass plates. The mesh
    must resolve both coating interfaces and the lateral detector endpoints;
    do not silently substitute the closest unrelated material row.
    """
    x = np.asarray(x_m, dtype=float)
    z = np.asarray(z_m, dtype=float)
    potential = np.asarray(potential_V, dtype=float)
    if (x.ndim != 1 or z.ndim != 1 or len(x) < 2 or len(z) < 2
            or not np.all(np.isfinite(x)) or not np.all(np.isfinite(z))
            or np.any(np.diff(x) <= 0) or np.any(np.diff(z) <= 0)
            or potential.shape != (len(z), len(x)) or not np.all(np.isfinite(potential))):
        raise ValueError("invalid 2D mesh/potential for HV coating profile")
    geometry, world = cfg["geometry"], cfg.get("world", {})
    electrode = cfg["geometry3d"]["electrode_model"]
    n = int(geometry["n_gaps"])
    x0 = float(world.get("detector_origin_x_mm", 0.0)) * 1e-3
    x1 = x0 + float(geometry["domain_mm"]) * 1e-3
    top = (float(world.get("detector_origin_z_mm", 0.0))
           + (n + 1) * float(geometry["glass_thickness_mm"])
           + n * float(geometry["gap_mm"])) * 1e-3
    film = float(electrode["layer_thickness_mm"]) * 1e-3
    if not np.isfinite(film) or film < 0:
        raise ValueError("HV coating thickness must be finite and nonnegative")

    def index(axis, location, name):
        i = int(np.argmin(np.abs(axis - location)))
        if not np.isclose(axis[i], location, rtol=0.0, atol=1e-10):
            raise ValueError(f"saved mesh does not resolve {name} at {location:g} m")
        return i

    ix0, ix1 = index(x, x0, "detector left edge"), index(x, x1, "detector right edge")
    iz0, iz1 = index(z, top, "upper glass/coating interface"), index(z, top + film, "coating exterior")
    if ix1 <= ix0 or (film > 0 and iz1 <= iz0):
        raise ValueError("detector/coating span is unresolved")
    slab = potential[iz0:iz1+1, ix0:ix1+1]
    if iz0 == iz1:
        profile = slab[0].copy()
    else:
        dz = np.diff(z[iz0:iz1+1])
        profile = np.sum(0.5 * (slab[:-1] + slab[1:]) * dz[:, None], axis=0) / np.sum(dz)
    return x[ix0:ix1+1] * 1e3, profile
