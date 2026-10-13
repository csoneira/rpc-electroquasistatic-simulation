from __future__ import annotations

import numpy as np

EPS0 = 8.8541878128e-12
QE = 1.602176634e-19


def logistic(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -100.0, 100.0)))


def toy_avalanche_reference_charge_C(cfg: dict) -> float:
    """Simplified reference q used by the historical deposited-charge model.

    This is a detector-response phenomenology/closure input, not part of the
    electroquasistatic field equations. It estimates mean charge per event from
    primary-cluster assumptions, one nominal effective Townsend coefficient,
    and a hard saturation electron count.
    """
    g = cfg["geometry"]
    a = cfg["avalanche"]
    gap_mm = float(g["gap_mm"])
    alpha_mm = float(a["alpha_eff_cm_inv_at_nominal"]) / 10.0
    n0 = float(a["mean_primary_electrons_per_cluster"])
    nsat = float(a["space_charge_saturation_electrons"])
    cluster_density = float(a["primary_cluster_density_mm_inv"])

    l_sat = np.log(nsat / n0) / alpha_mm
    if l_sat < gap_mm:
        mean_e_cluster = (
            n0 * (np.exp(alpha_mm * l_sat) - 1.0) / alpha_mm
            + nsat * (gap_mm - l_sat)
        ) / gap_mm
    else:
        mean_e_cluster = n0 * (np.exp(alpha_mm * gap_mm) - 1.0) / (alpha_mm * gap_mm)

    mean_clusters = cluster_density * gap_mm
    return float(mean_clusters * mean_e_cluster * QE)


def avalanche_charge_per_gap_C(cfg: dict) -> float:
    """Backward-compatible alias for toy_avalanche_reference_charge_C()."""
    return toy_avalanche_reference_charge_C(cfg)


def current_response(E_over_E0, cfg: dict):
    """Legacy normalized sigmoid retained for the toy charge closure.

    Canonical production rate loading does not depend on this helper. The same
    response is retained for the historical normalized-logistic q(E) model and
    its regression tests.
    """
    a = cfg["avalanche"]
    e50 = float(a["current_response_E50_over_E0"])
    width = float(a["current_response_width_over_E0"])
    norm = logistic((1.0 - e50) / width)
    raw = logistic((E_over_E0 - e50) / width) / norm
    return np.clip(raw, 0.0, 1.0)


def current_response_derivative(E_over_E0, cfg: dict):
    """Derivative of the retained normalized-logistic response."""
    a = cfg["avalanche"]
    e50 = float(a["current_response_E50_over_E0"])
    width = float(a["current_response_width_over_E0"])
    norm = logistic((1.0 - e50) / width)
    L = logistic((E_over_E0 - e50) / width)
    raw = L / norm
    deriv = (L * (1.0 - L) / width) / norm
    return np.where((raw <= 0.0) | (raw >= 1.0), 0.0, deriv)
