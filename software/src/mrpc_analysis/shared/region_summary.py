from __future__ import annotations

"""Final-state summaries derived only from persisted proposal-run outputs.

This module is downstream analysis: it never imports, builds, or advances the
simulation core. All quantities are reduced from :mod:`mrpc_analysis.shared.store`
objects that already exist on disk after a completed proposal run.
"""

from typing import Any

import numpy as np

from .store import StoredPointResult, StoredRegionResult
from .metrics import _weighted_summary


def summarize_stored_point(point: StoredPointResult) -> dict[str, Any]:
    """Return compact final-state metrics for one completed stored point."""

    if not point.completed:
        raise ValueError(f"point {point.point_id!r} is incomplete")

    state = point.derived_state
    if not {
        "gap_effective_fields_V_m",
        "gap_current_density_A_cm2",
        "deposition_current_A",
    } <= set(state):
        raise RuntimeError(
            f"derived outputs are missing for point {point.point_id!r}; "
            "run the common analysis stage first"
        )
    fields = np.asarray(state["gap_effective_fields_V_m"], dtype=float)
    currents = np.asarray(state["gap_current_density_A_cm2"], dtype=float)
    deposition = np.asarray(state["deposition_current_A"], dtype=float)

    if fields.shape != currents.shape:
        raise ValueError(
            f"stored point {point.point_id!r} has incompatible gap-array shapes"
        )
    if "active_source_area_m2" not in state:
        raise RuntimeError(
            f"active source patch areas are missing for {point.point_id!r}; "
            "rerun common analysis before computing physical spatial averages"
        )
    weights = np.asarray(state["active_source_area_m2"], dtype=float)
    if weights.shape != fields.shape or not np.all(np.isfinite(weights)) or np.any(weights < 0):
        raise ValueError(f"invalid active source patch areas for {point.point_id!r}")
    active = weights > 0
    if not np.any(active) or not np.all(np.isfinite(fields[active])) or not np.all(np.isfinite(currents[active])):
        raise ValueError(f"stored point {point.point_id!r} has no valid active gap samples")
    effective_kVcm = np.abs(fields[active]) / 1.0e5
    current_nAcm2 = np.abs(currents[active]) / 1.0e-9
    active_weights = weights[active]
    mean, median, _, minimum, maximum = _weighted_summary(effective_kVcm, active_weights)
    execution = point.manifest["execution"]

    return {
        "point_id": point.point_id,
        "stop_reason": point.stop_reason,
        "end_time_s": float(execution["end_time_s"]),
        "supersteps": int(execution["supersteps"]),
        "effective_gap_E_mean_kVcm": mean,
        "effective_gap_E_median_kVcm": median,
        "effective_gap_E_min_kVcm": minimum,
        "effective_gap_E_max_kVcm": maximum,
        "mean_abs_gap_current_density_nAcm2": float(np.average(current_nAcm2, weights=active_weights)),
        "net_deposition_current_A": float(np.sum(deposition)),
    }


def summarize_stored_region(region: StoredRegionResult) -> tuple[dict[str, Any], ...]:
    """Summarize all completed points in persisted phase-space order."""

    return tuple(summarize_stored_point(point) for point in region.points)
