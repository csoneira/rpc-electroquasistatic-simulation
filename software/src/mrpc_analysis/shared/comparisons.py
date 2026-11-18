from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .metrics import field_state_metrics


@dataclass(frozen=True)
class GapFieldComparison:
    delta_E_kVcm: np.ndarray
    active_mask: np.ndarray
    mean_delta_E_kVcm: float
    rms_delta_E_kVcm: float
    max_abs_delta_E_kVcm: float


def compare_gap_fields(model_a, potential_a_V, model_b, potential_b_V) -> GapFieldComparison:
    """Compare two solved states without rerunning or modifying either model."""

    a = field_state_metrics(model_a, potential_a_V)
    b = field_state_metrics(model_b, potential_b_V)
    if not np.array_equal(a["active"], b["active"]):
        raise ValueError("active gap masks differ between compared states")
    delta = np.asarray(b["effective_E_kVcm"]) - np.asarray(a["effective_E_kVcm"])
    active = np.asarray(a["active"], dtype=bool)
    values = delta[active]
    return GapFieldComparison(
        delta_E_kVcm=delta,
        active_mask=active,
        mean_delta_E_kVcm=float(np.mean(values)),
        rms_delta_E_kVcm=float(np.sqrt(np.mean(values**2))),
        max_abs_delta_E_kVcm=float(np.max(np.abs(values))),
    )
