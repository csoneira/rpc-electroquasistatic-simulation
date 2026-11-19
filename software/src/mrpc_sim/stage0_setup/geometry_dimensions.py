from __future__ import annotations

"""Detector footprint dimensions shared by the 3D model and its views."""

from collections.abc import Mapping
from math import isfinite


def detector_domain_y_mm(cfg: Mapping[str, object]) -> float:
    """Return the active detector extent along y in mm.

    ``geometry.domain_mm`` remains the historical x width and defaults the y
    width, preserving square footprints for existing configurations. A
    rectangular 3D detector may override only ``geometry.domain_y_mm``.
    """
    geometry = cfg.get("geometry", {})
    if not isinstance(geometry, Mapping) or "domain_mm" not in geometry:
        raise ValueError("geometry.domain_mm must be defined")
    value = float(geometry.get("domain_y_mm", geometry["domain_mm"]))
    if not isfinite(value) or value <= 0.0:
        raise ValueError("geometry.domain_y_mm must be finite and positive")
    return value
