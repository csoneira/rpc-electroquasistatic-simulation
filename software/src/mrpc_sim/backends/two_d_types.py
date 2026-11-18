from __future__ import annotations

"""Point specifications that deliberately expose a 2D x-z mesh."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class DirectRPC2DSpec:
    """Explicit-grid phase-space point for controlled planar validations."""

    cfg: dict
    point_id: str
    label: str
    x_nodes_m: np.ndarray
    z_nodes_m: np.ndarray
    rho_ohm_m: float
    rate_hz_cm2: float
    layout: str = "aligned"
    spacer_shape: str = "disk"
    dimension: str = "2D"


@dataclass(frozen=True)
class LayeredGlassRPC2DSpec:
    """Explicit-grid point with plate-specific thicknesses/resistivities."""

    cfg: dict
    point_id: str
    label: str
    x_nodes_m: np.ndarray
    z_nodes_m: np.ndarray
    plate_thicknesses_mm: tuple[float, ...]
    plate_rho_ohm_cm: tuple[float, ...]
    rate_hz_cm2: float
    layout: str = "aligned"
    spacer_shape: str = "disk"
    dimension: str = "2D"
