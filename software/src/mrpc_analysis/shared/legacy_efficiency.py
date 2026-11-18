from __future__ import annotations

"""Phenomenological efficiency reduction for the retained 1D reference study.

This is an analysis observable, not part of the canonical EQS state evolution or
deposition source model.
"""

import numpy as np

from mrpc_sim.shared.physics import current_response


def efficiency_from_gap_fields(
    E_gaps_V_m: np.ndarray,
    spacer_mask: np.ndarray,
    cfg: dict,
) -> np.ndarray:
    """Approximate vertical-track efficiency used by the reference study.

    The model is intentionally phenomenological and is not a Garfield++ or
    electronics-response replacement.
    """

    geometry = cfg["geometry"]
    avalanche = cfg["avalanche"]
    electrical = cfg["electrical"]

    gap_mm = float(geometry["gap_mm"])
    E0 = float(electrical["voltage_per_gap_V"]) / (gap_mm * 1e-3)
    alpha0_mm = float(avalanche["alpha_eff_cm_inv_at_nominal"]) / 10.0
    cluster_density = float(avalanche["primary_cluster_density_mm_inv"])
    n0 = float(avalanche["mean_primary_electrons_per_cluster"])
    threshold = float(avalanche["efficiency_threshold_electrons"])

    alpha = alpha0_mm * current_response(np.abs(E_gaps_V_m) / E0, cfg)
    with np.errstate(divide="ignore", invalid="ignore"):
        length_needed = np.log(threshold / n0) / alpha
    active_length = np.maximum(0.0, gap_mm - length_needed)
    active_length[~np.isfinite(active_length)] = 0.0
    active_length[spacer_mask] = 0.0
    mu = cluster_density * active_length
    return 1.0 - np.exp(-np.sum(mu, axis=0))
