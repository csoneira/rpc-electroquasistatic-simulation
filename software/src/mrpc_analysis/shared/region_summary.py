from __future__ import annotations

"""Final-state summaries derived only from persisted proposal-run outputs.

This module is downstream analysis: it never imports, builds, or advances the
simulation core. All quantities are reduced from :mod:`mrpc_analysis.shared.store`
objects that already exist on disk after a completed proposal run.
"""

from typing import Any

import numpy as np

from .store import StoredPointResult, StoredRegionResult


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
    if "blocked_columns" in state:
        blocked = np.asarray(state["blocked_columns"], dtype=bool)
        if fields.shape != blocked.shape:
            raise ValueError(
                f"stored point {point.point_id!r} has incompatible blocked-gap mask"
            )
        active = ~blocked
    else:
        # The 3D backend records a volumetric mesh and returns gap fields on
        # x-y planes; it has no 2D blocked-column mask. Exclude only invalid
        # numerical samples here and leave 3D geometric reductions to analyses
        # that explicitly use its cell-region arrays.
        active = np.isfinite(fields) & np.isfinite(currents)
    if not np.any(active):
        raise ValueError(f"stored point {point.point_id!r} has no active gap samples")

    effective_kVcm = np.abs(fields[active]) / 1.0e5
    current_nAcm2 = np.abs(currents[active]) / 1.0e-9
    execution = point.manifest["execution"]

    return {
        "point_id": point.point_id,
        "stop_reason": point.stop_reason,
        "end_time_s": float(execution["end_time_s"]),
        "supersteps": int(execution["supersteps"]),
        "effective_gap_E_mean_kVcm": float(np.mean(effective_kVcm)),
        "effective_gap_E_median_kVcm": float(np.median(effective_kVcm)),
        "effective_gap_E_min_kVcm": float(np.min(effective_kVcm)),
        "effective_gap_E_max_kVcm": float(np.max(effective_kVcm)),
        "mean_abs_gap_current_density_nAcm2": float(np.mean(current_nAcm2)),
        "net_deposition_current_A": float(np.sum(deposition)),
    }


def summarize_stored_region(region: StoredRegionResult) -> tuple[dict[str, Any], ...]:
    """Summarize all completed points in persisted phase-space order."""

    return tuple(summarize_stored_point(point) for point in region.points)
