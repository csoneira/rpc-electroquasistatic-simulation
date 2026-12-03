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

def fishing_line_diameter_mm(cfg):
    """Resolve the physical diameter and the legacy temporal2d alias."""
    physical = cfg["geometry"].get("fishing_line_diameter_mm")
    legacy = cfg.get("temporal2d", {}).get("fishing_line_diameter_mm")
    if physical is not None and legacy is not None and float(physical) != float(legacy):
        raise ValueError("conflicting geometry.fishing_line_diameter_mm and "
                         "temporal2d.fishing_line_diameter_mm")
    if physical is not None:
        return float(physical)
    if legacy is not None:
        return float(legacy)
    return float(cfg["geometry"]["gap_mm"])
