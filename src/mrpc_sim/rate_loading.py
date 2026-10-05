from __future__ import annotations

"""Rate-loading closure for the MRPC field models.

The intended physical chain is

    incident flux Phi
        -> mean deposited charge per event q_dep(E_eff)
        -> current density j = Phi * q_dep
        -> interface current loading
        -> electroquasistatic field response.

Within this rate-loading chain, q_dep(E) is the detector-response closure that
contains the strong phenomenology. The identity j = Phi * q_dep is not itself
an empirical current law. The field solver downstream of the current source is
the electroquasistatic RC/FV model.

The charge model is intentionally pluggable. The built-in options are:

- "zero": q_dep = 0 for every field; explicit no-avalanche/passive limit;
- "constant": q_dep is independent of field;
- "normalized_logistic": reproduces the historical sigmoid response, but as a
  model for q_dep(E), not as a direct j(E) law;
- "tabulated": piecewise-linear interpolation of user-provided empirical
  q_dep(E/E0) data. By default values below the table are clamped to the first
  point, but ``low_field_extrapolation = \"zero\"`` can be used when the
  microscopic table is intended to terminate at avalanche onset.

To add another phenomenological or microscopic closure, implement one function
returning q_dep and dq_dep/d(E/E0), then register it in CHARGE_MODELS.
"""

from collections.abc import Callable

import numpy as np

from .physics import toy_avalanche_reference_charge_C


ChargeModel = Callable[[np.ndarray, dict], tuple[np.ndarray, np.ndarray]]


def _as_array(E_over_E0):
    return np.asarray(E_over_E0, dtype=float)


def _reference_charge_C(cfg: dict) -> float:
    """Return the reference deposited charge used by simple q(E) models.

    A fixed empirical value may be provided with
    rate_loading.reference_charge.source = "fixed_pC".
    Otherwise the historical analytic avalanche estimate is used. Keeping that
    estimate here makes its status explicit: it supplies q, while the field
    solver only consumes q through j = Phi*q.
    """

    r = cfg.get("rate_loading", {})
    ref = r.get("reference_charge", {"source": "toy_avalanche"})
    source = ref.get("source", "toy_avalanche")

    if source == "toy_avalanche":
        return float(toy_avalanche_reference_charge_C(cfg))
    if source == "fixed_pC":
        return float(ref["value_pC"]) * 1e-12

    raise ValueError(
        "rate_loading.reference_charge.source must be "
        "'toy_avalanche' or 'fixed_pC'"
    )


def _zero_charge(
    E_over_E0: np.ndarray,
    cfg: dict,
) -> tuple[np.ndarray, np.ndarray]:
    """Explicit passive/no-avalanche limit q_dep(E)=0."""

    q = np.zeros_like(E_over_E0, dtype=float)
    dq = np.zeros_like(E_over_E0, dtype=float)
    return q, dq


def _constant_charge(
    E_over_E0: np.ndarray,
    cfg: dict,
) -> tuple[np.ndarray, np.ndarray]:
    q0 = _reference_charge_C(cfg)
    q = np.full_like(E_over_E0, q0, dtype=float)
    dq = np.zeros_like(E_over_E0, dtype=float)
    return q, dq


def _normalized_logistic_charge(
    E_over_E0: np.ndarray,
    cfg: dict,
) -> tuple[np.ndarray, np.ndarray]:
    """Historical sigmoid, reinterpreted strictly as q_dep(E)/q_ref."""

    r = cfg.get("rate_loading", {})
    p = r.get("normalized_logistic", {})
    a = cfg.get("avalanche", {})
    e50 = float(
        p.get(
            "E50_over_E0",
            a.get("current_response_E50_over_E0", 0.85),
        )
    )
    width = float(
        p.get(
            "width_over_E0",
            a.get("current_response_width_over_E0", 0.045),
        )
    )
    if width <= 0.0:
        raise ValueError("normalized_logistic width_over_E0 must be positive")

    z = (E_over_E0 - e50) / width
    z0 = (1.0 - e50) / width
    L = 1.0 / (1.0 + np.exp(-np.clip(z, -100.0, 100.0)))
    norm = 1.0 / (1.0 + np.exp(-np.clip(z0, -100.0, 100.0)))
    raw = L / norm
    factor = np.clip(raw, 0.0, 1.0)

    derivative = (L * (1.0 - L) / width) / norm
    derivative = np.where(
        (raw <= 0.0) | (raw >= 1.0),
        0.0,
        derivative,
    )

    q0 = _reference_charge_C(cfg)
    return q0 * factor, q0 * derivative


def _tabulated_charge(
    E_over_E0: np.ndarray,
    cfg: dict,
) -> tuple[np.ndarray, np.ndarray]:
    """Piecewise-linear empirical q_dep(E/E0) table.

    The high-field side is held at the last tabulated value. The low-field side
    defaults to the historical endpoint clamp. For studies where the first
    microscopic datum marks avalanche onset, users may set
    ``rate_loading.tabulated.low_field_extrapolation = \"zero\"``. In that mode
    q_dep and its derivative are exactly zero below the first tabulated field.
    Existing configurations are unchanged because the default remains ``clamp``.
    """

    table = cfg.get("rate_loading", {}).get("tabulated", {})
    x = np.asarray(table.get("E_over_E0", []), dtype=float)
    q = np.asarray(table.get("q_pC", []), dtype=float) * 1e-12
    low_policy = str(table.get("low_field_extrapolation", "clamp"))

    if x.ndim != 1 or q.ndim != 1 or len(x) != len(q) or len(x) < 2:
        raise ValueError(
            "rate_loading.tabulated requires equally sized E_over_E0 and "
            "q_pC arrays with at least two points"
        )
    if np.any(np.diff(x) <= 0.0):
        raise ValueError("rate_loading.tabulated.E_over_E0 must increase strictly")
    if np.any(q < 0.0):
        raise ValueError("rate_loading.tabulated.q_pC must be non-negative")
    if low_policy not in {"clamp", "zero"}:
        raise ValueError(
            "rate_loading.tabulated.low_field_extrapolation must be "
            "'clamp' or 'zero'"
        )

    left_value = 0.0 if low_policy == "zero" else float(q[0])
    values = np.interp(E_over_E0, x, q, left=left_value, right=q[-1])

    slopes = np.diff(q) / np.diff(x)
    idx = np.searchsorted(x, E_over_E0, side="right") - 1
    idx = np.clip(idx, 0, len(slopes) - 1)
    deriv = slopes[idx]
    deriv = np.where(
        (E_over_E0 <= x[0]) | (E_over_E0 >= x[-1]),
        0.0,
        deriv,
    )
    return values, deriv


CHARGE_MODELS: dict[str, ChargeModel] = {
    "zero": _zero_charge,
    "constant": _constant_charge,
    "normalized_logistic": _normalized_logistic_charge,
    "tabulated": _tabulated_charge,
}


def deposited_charge_and_derivative_C(
    E_over_E0,
    cfg: dict,
) -> tuple[np.ndarray, np.ndarray]:
    """Return q_dep and dq_dep/d(E/E0) for the configured charge closure."""

    ratio = _as_array(E_over_E0)
    model_name = cfg.get("rate_loading", {}).get(
        "deposited_charge_model",
        "normalized_logistic",
    )
    try:
        model = CHARGE_MODELS[model_name]
    except KeyError as exc:
        choices = ", ".join(sorted(CHARGE_MODELS))
        raise ValueError(
            f"unknown deposited-charge model {model_name!r}; choose {choices}"
        ) from exc
    return model(ratio, cfg)


def deposited_charge_per_event_C(E_over_E0, cfg: dict):
    """Mean charge deposited/transferred to gas-facing glass per event."""

    q, _ = deposited_charge_and_derivative_C(E_over_E0, cfg)
    return q


def deposited_charge_derivative_C_per_ratio(E_over_E0, cfg: dict):
    """Derivative dq_dep/d(E/E0), used only by nonlinear Newton linearization."""

    _, dq = deposited_charge_and_derivative_C(E_over_E0, cfg)
    return dq


def current_density_A_cm2(
    flux_Hz_cm2: float,
    E_over_E0,
    cfg: dict,
):
    """Average loading current density from j = Phi * q_dep(E)."""

    return float(flux_Hz_cm2) * deposited_charge_per_event_C(E_over_E0, cfg)


def current_density_derivative_A_cm2_per_ratio(
    flux_Hz_cm2: float,
    E_over_E0,
    cfg: dict,
):
    """Derivative dj/d(E/E0) implied by j = Phi*q_dep(E)."""

    return (
        float(flux_Hz_cm2)
        * deposited_charge_derivative_C_per_ratio(E_over_E0, cfg)
    )
