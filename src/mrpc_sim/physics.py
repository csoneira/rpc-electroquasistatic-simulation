from __future__ import annotations

from collections.abc import Callable

import numpy as np

EPS0 = 8.8541878128e-12
QE = 1.602176634e-19


def logistic(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -100.0, 100.0)))


def toy_avalanche_reference_charge_C(cfg: dict) -> float:
    """Legacy/toy estimate of nominal deposited charge per event and gap.

    This is detector phenomenology, not part of the electroquasistatic field
    solver. It is retained as one possible way to set the reference scale q0.
    Empirical or externally simulated charge models can replace it without
    changing the 2D EQS solver.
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
        mean_e_cluster = (
            n0
            * (np.exp(alpha_mm * gap_mm) - 1.0)
            / (alpha_mm * gap_mm)
        )

    mean_clusters = cluster_density * gap_mm
    return float(mean_clusters * mean_e_cluster * QE)


def avalanche_charge_per_gap_C(cfg: dict) -> float:
    """Backward-compatible alias for the old nominal-charge helper.

    New code should use reference_deposited_charge_C() or
    deposited_charge_per_event_C(). The canonical rate-loading relation is
    j = flux * q_dep(E), not an independently postulated j(E).
    """
    return toy_avalanche_reference_charge_C(cfg)


def reference_deposited_charge_C(cfg: dict) -> float:
    """Return the reference deposited charge scale q0 in coulombs.

    The reference scale is itself part of the deposited-charge closure. By
    default it is obtained from the historical toy avalanche estimate. It can
    instead be fixed directly from data with reference_q_source="fixed_pC".
    """
    charge_cfg = cfg.get("deposited_charge", {})
    source = charge_cfg.get("reference_q_source", "toy_avalanche")

    if source == "toy_avalanche":
        return toy_avalanche_reference_charge_C(cfg)
    if source == "fixed_pC":
        try:
            return float(charge_cfg["reference_q_pC"]) * 1e-12
        except KeyError as exc:
            raise ValueError(
                "deposited_charge.reference_q_pC is required when "
                "reference_q_source='fixed_pC'"
            ) from exc

    raise ValueError(
        "Unknown deposited-charge reference_q_source "
        f"{source!r}; expected 'toy_avalanche' or 'fixed_pC'"
    )


ChargeFunction = Callable[[np.ndarray, float, dict], np.ndarray]
ChargeDerivativeFunction = Callable[[np.ndarray, float, dict], np.ndarray]
_DEPOSITED_CHARGE_MODELS: dict[
    str, tuple[ChargeFunction, ChargeDerivativeFunction | None]
] = {}


def register_deposited_charge_model(
    name: str,
    function: ChargeFunction,
    derivative: ChargeDerivativeFunction | None = None,
) -> None:
    """Register a q_dep(E) closure.

    function receives (abs_E_V_m, E0_V_m, cfg) and must return charge per
    incident event and gap in coulombs. derivative is optional; when omitted
    the Newton Jacobian uses a centered finite-difference derivative.

    This registry is the intended extension point for empirical fits, Garfield
    tables, or alternative phenomenological models. No EQS solver code needs
    to change when a new q(E) model is added.
    """
    if not name:
        raise ValueError("Deposited-charge model name must be non-empty")
    _DEPOSITED_CHARGE_MODELS[name] = (function, derivative)


def deposited_charge_model_name(cfg: dict) -> str:
    return str(
        cfg.get("deposited_charge", {}).get(
            "model", "normalized_logistic"
        )
    )


def _constant_charge(
    abs_E_V_m: np.ndarray, E0_V_m: float, cfg: dict
) -> np.ndarray:
    del E0_V_m
    q0 = reference_deposited_charge_C(cfg)
    return np.full_like(np.asarray(abs_E_V_m, dtype=float), q0, dtype=float)


def _constant_charge_derivative(
    abs_E_V_m: np.ndarray, E0_V_m: float, cfg: dict
) -> np.ndarray:
    del E0_V_m, cfg
    return np.zeros_like(np.asarray(abs_E_V_m, dtype=float))


def _logistic_parameters(cfg: dict) -> tuple[float, float]:
    charge_cfg = cfg.get("deposited_charge", {})
    logistic_cfg = charge_cfg.get("normalized_logistic", {})
    avalanche_cfg = cfg["avalanche"]

    # Fall back to historical keys so older standalone configs reproduce the
    # previous behavior.
    e50 = float(
        logistic_cfg.get(
            "E50_over_E0",
            avalanche_cfg.get("current_response_E50_over_E0", 0.85),
        )
    )
    width = float(
        logistic_cfg.get(
            "width_over_E0",
            avalanche_cfg.get("current_response_width_over_E0", 0.045),
        )
    )
    if width <= 0.0:
        raise ValueError("Deposited-charge logistic width must be positive")
    return e50, width


def _normalized_logistic_charge(
    abs_E_V_m: np.ndarray, E0_V_m: float, cfg: dict
) -> np.ndarray:
    q0 = reference_deposited_charge_C(cfg)
    e50, width = _logistic_parameters(cfg)
    ratio = np.asarray(abs_E_V_m, dtype=float) / float(E0_V_m)
    norm = logistic((1.0 - e50) / width)
    raw = logistic((ratio - e50) / width) / norm
    return q0 * np.clip(raw, 0.0, 1.0)


def _normalized_logistic_charge_derivative(
    abs_E_V_m: np.ndarray, E0_V_m: float, cfg: dict
) -> np.ndarray:
    q0 = reference_deposited_charge_C(cfg)
    e50, width = _logistic_parameters(cfg)
    ratio = np.asarray(abs_E_V_m, dtype=float) / float(E0_V_m)
    norm = logistic((1.0 - e50) / width)
    L = logistic((ratio - e50) / width)
    raw = L / norm
    deriv_ratio = (L * (1.0 - L) / width) / norm
    deriv_ratio = np.where(
        (raw <= 0.0) | (raw >= 1.0),
        0.0,
        deriv_ratio,
    )
    return q0 * deriv_ratio / float(E0_V_m)


def _empirical_table_charge(
    abs_E_V_m: np.ndarray, E0_V_m: float, cfg: dict
) -> np.ndarray:
    table = cfg.get("deposited_charge", {}).get("empirical_table", {})
    x = np.asarray(table.get("E_over_E0", []), dtype=float)
    q = np.asarray(table.get("q_pC", []), dtype=float) * 1e-12
    if x.ndim != 1 or q.ndim != 1 or len(x) != len(q) or len(x) < 2:
        raise ValueError(
            "empirical_table requires equally sized E_over_E0 and q_pC "
            "arrays with at least two points"
        )
    if np.any(np.diff(x) <= 0.0):
        raise ValueError(
            "empirical_table.E_over_E0 must be strictly increasing"
        )
    ratio = np.asarray(abs_E_V_m, dtype=float) / float(E0_V_m)
    # np.interp intentionally clamps to endpoint values outside the supplied
    # range. Use a custom registered model for another extrapolation law.
    return np.interp(ratio, x, q)


register_deposited_charge_model(
    "constant",
    _constant_charge,
    _constant_charge_derivative,
)
register_deposited_charge_model(
    "normalized_logistic",
    _normalized_logistic_charge,
    _normalized_logistic_charge_derivative,
)
register_deposited_charge_model(
    "empirical_table",
    _empirical_table_charge,
)


def deposited_charge_per_event_C(
    abs_E_V_m, E0_V_m: float, cfg: dict
):
    """Evaluate the detector-specific closure q_dep(E).

    This function is the deliberate phenomenology boundary of the rate-loading
    model. The canonical current-density relation is

        j = flux * q_dep(E)

    where flux is an externally specified incident rate per unit area. The EQS
    solver consumes the resulting interface current; it does not postulate a
    separate phenomenological j(E) law.
    """
    name = deposited_charge_model_name(cfg)
    try:
        function, _ = _DEPOSITED_CHARGE_MODELS[name]
    except KeyError as exc:
        known = ", ".join(sorted(_DEPOSITED_CHARGE_MODELS))
        raise ValueError(
            f"Unknown deposited-charge model {name!r}. Registered models: {known}"
        ) from exc
    values = function(
        np.asarray(abs_E_V_m, dtype=float),
        float(E0_V_m),
        cfg,
    )
    if np.any(np.asarray(values) < 0.0):
        raise ValueError("Deposited charge q_dep(E) must be non-negative")
    return values


def deposited_charge_derivative_C_per_V_m(
    abs_E_V_m, E0_V_m: float, cfg: dict
):
    """Return dq_dep/d|E| for the Newton source Jacobian."""
    name = deposited_charge_model_name(cfg)
    try:
        function, derivative = _DEPOSITED_CHARGE_MODELS[name]
    except KeyError as exc:
        known = ", ".join(sorted(_DEPOSITED_CHARGE_MODELS))
        raise ValueError(
            f"Unknown deposited-charge model {name!r}. Registered models: {known}"
        ) from exc

    E = np.asarray(abs_E_V_m, dtype=float)
    if derivative is not None:
        return derivative(E, float(E0_V_m), cfg)

    # Generic fallback for arbitrary empirical/custom q(E) functions.
    h = max(abs(float(E0_V_m)) * 1e-6, 1.0)
    lo = np.maximum(E - h, 0.0)
    hi = E + h
    q_lo = function(lo, float(E0_V_m), cfg)
    q_hi = function(hi, float(E0_V_m), cfg)
    return (q_hi - q_lo) / (hi - lo)


# ---------------------------------------------------------------------------
# Legacy exploratory efficiency response
# ---------------------------------------------------------------------------
# This dimensionless logistic is retained only for the old approximate
# efficiency post-processing model. Canonical temporal rate loading uses
# deposited_charge_per_event_C() above.


def current_response(E_over_E0, cfg: dict):
    e50, width = _logistic_parameters(cfg)
    norm = logistic((1.0 - e50) / width)
    raw = logistic(
        (np.asarray(E_over_E0) - e50) / width
    ) / norm
    return np.clip(raw, 0.0, 1.0)


def current_response_derivative(E_over_E0, cfg: dict):
    e50, width = _logistic_parameters(cfg)
    norm = logistic((1.0 - e50) / width)
    L = logistic((np.asarray(E_over_E0) - e50) / width)
    raw = L / norm
    deriv = (L * (1.0 - L) / width) / norm
    return np.where(
        (raw <= 0.0) | (raw >= 1.0),
        0.0,
        deriv,
    )


def efficiency_from_gap_fields(
    E_gaps_V_m: np.ndarray,
    spacer_mask: np.ndarray,
    cfg: dict,
) -> np.ndarray:
    """Approximate vertical-track efficiency used in the exploratory study.

    This is intentionally a phenomenological post-processing model, not a
    Garfield++ replacement and not part of the canonical rate-loading closure.
    """
    g = cfg["geometry"]
    a = cfg["avalanche"]
    e = cfg["electrical"]

    gap_mm = float(g["gap_mm"])
    E0 = float(e["voltage_per_gap_V"]) / (gap_mm * 1e-3)
    alpha0_mm = float(a["alpha_eff_cm_inv_at_nominal"]) / 10.0
    cluster_density = float(a["primary_cluster_density_mm_inv"])
    n0 = float(a["mean_primary_electrons_per_cluster"])
    threshold = float(a["efficiency_threshold_electrons"])

    alpha = alpha0_mm * current_response(
        np.abs(E_gaps_V_m) / E0, cfg
    )
    with np.errstate(divide="ignore", invalid="ignore"):
        length_needed = np.log(threshold / n0) / alpha
    active_length = np.maximum(0.0, gap_mm - length_needed)
    active_length[~np.isfinite(active_length)] = 0.0
    active_length[spacer_mask] = 0.0
    mu = cluster_density * active_length
    return 1.0 - np.exp(-np.sum(mu, axis=0))
