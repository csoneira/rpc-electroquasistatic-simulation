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
  q_dep(E/E0) data;
- "alice_250um_empirical": piecewise-linear interpolation in absolute effective
  field |E_eff| [kV/cm] through digitized ALICE-TOF 250 um MRPC total-charge
  measurements mapped explicitly to a per-gap deposited-charge closure;
- "lippmann_riegler_qEg_lut": the provisional non-crossing q(E,gap) surface
  reconstructed from the 0.1, 0.2 and 0.3 mm Lippmann-Riegler source curves,
  including the configured smooth low-field avalanche turn-off.

To add another phenomenological or microscopic closure, implement one function
returning q_dep and dq_dep/d(E/E0), then register it in CHARGE_MODELS.
"""

from collections.abc import Callable

import numpy as np

from .lippmann_riegler_lut import (
    DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
    DEFAULT_PRESSURE_MBAR,
    charge_pC,
)
from .physics import toy_avalanche_reference_charge_C


ChargeModel = Callable[[np.ndarray, dict], tuple[np.ndarray, np.ndarray]]


def _as_array(E_over_E0):
    return np.asarray(E_over_E0, dtype=float)


def _reference_charge_C(cfg: dict) -> float:
    """Return the reference deposited charge used by simple q(E) models."""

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
    """Piecewise-linear empirical q_dep(E/E0) table."""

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


def _absolute_field_table_charge(
    E_over_E0: np.ndarray,
    cfg: dict,
    *,
    block_name: str,
) -> tuple[np.ndarray, np.ndarray]:
    """Piecewise-linear q_dep(|E_eff|) table in absolute field units.

    The nonlinear solver parameterizes the closure by E/E0, so the derivative
    returned here is dq_dep/d(E/E0), not dq_dep/dE. Endpoint extrapolation is
    deliberately clamped and therefore has zero derivative.
    """

    table = cfg.get("rate_loading", {}).get(block_name, {})
    field_table = np.asarray(table.get("E_kVcm", []), dtype=float)
    q = np.asarray(table.get("q_pC_per_gap", []), dtype=float) * 1e-12

    if (
        field_table.ndim != 1
        or q.ndim != 1
        or len(field_table) != len(q)
        or len(field_table) < 2
    ):
        raise ValueError(
            f"rate_loading.{block_name} requires equally sized E_kVcm and "
            "q_pC_per_gap arrays with at least two points"
        )
    if np.any(np.diff(field_table) <= 0.0):
        raise ValueError(
            f"rate_loading.{block_name}.E_kVcm must increase strictly"
        )
    if np.any(q < 0.0):
        raise ValueError(
            f"rate_loading.{block_name}.q_pC_per_gap must be non-negative"
        )

    gap_mm = float(cfg["geometry"]["gap_mm"])
    voltage_per_gap_V = float(cfg["electrical"]["voltage_per_gap_V"])
    if gap_mm <= 0.0 or voltage_per_gap_V <= 0.0:
        raise ValueError("gap_mm and voltage_per_gap_V must be positive")

    nominal_field_kVcm = voltage_per_gap_V / gap_mm / 100.0
    field_kVcm = E_over_E0 * nominal_field_kVcm
    flat_field = field_kVcm.reshape(-1)
    values = np.interp(
        flat_field,
        field_table,
        q,
        left=q[0],
        right=q[-1],
    )

    slopes_C_per_kVcm = np.diff(q) / np.diff(field_table)
    idx = np.searchsorted(field_table, flat_field, side="right") - 1
    idx = np.clip(idx, 0, len(slopes_C_per_kVcm) - 1)
    dq_dratio = slopes_C_per_kVcm[idx] * nominal_field_kVcm
    dq_dratio = np.where(
        (flat_field <= field_table[0]) | (flat_field >= field_table[-1]),
        0.0,
        dq_dratio,
    )
    return (
        values.reshape(E_over_E0.shape),
        dq_dratio.reshape(E_over_E0.shape),
    )


def _alice_250um_empirical_charge(
    E_over_E0: np.ndarray,
    cfg: dict,
) -> tuple[np.ndarray, np.ndarray]:
    """Digitized ALICE-TOF 250 um MRPC charge closure versus absolute field.

    The configured table stores intended experimental field setpoints and the
    corresponding total 10-gap charge divided by ten. That division is an
    explicit macroscopic per-gap mapping assumption for this repository, not a
    quantity directly reported by the experiment.
    """

    return _absolute_field_table_charge(
        E_over_E0,
        cfg,
        block_name="alice_250um_empirical",
    )


def _lippmann_riegler_qeg_lut_charge(
    E_over_E0: np.ndarray,
    cfg: dict,
) -> tuple[np.ndarray, np.ndarray]:
    """Absolute-field q(E,gap) LUT closure used by the production EQS solver.

    ``RPC2DNodalTemporal`` supplies E/E0. The LUT is defined in absolute field,
    so this closure reconstructs E from the configured nominal field. A small
    central finite difference in physical field supplies dq/d(E/E0) for the
    production Newton Jacobian. This numerical derivative is part of the
    constitutive closure only; it does not alter the EQS discretization.
    """

    ratio = np.asarray(E_over_E0, dtype=float)
    gap_mm = float(cfg["geometry"]["gap_mm"])
    if gap_mm <= 0.0:
        raise ValueError("geometry.gap_mm must be positive")

    voltage_per_gap = float(cfg["electrical"]["voltage_per_gap_V"])
    E0_kV_cm = voltage_per_gap / (gap_mm * 1e-3) / 1e5

    params = cfg.get("rate_loading", {}).get("lippmann_riegler_qEg_lut", {})
    pressure = float(params.get("pressure_mbar", DEFAULT_PRESSURE_MBAR))
    turnoff = params.get(
        "low_field_turnoff_width_kV_cm",
        DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
    )
    if turnoff is not None:
        turnoff = float(turnoff)

    E_kV_cm = np.maximum(ratio, 0.0) * E0_kV_cm
    q = charge_pC(
        E_kV_cm,
        gap_mm,
        pressure_mbar=pressure,
        low_field_turnoff_width_kV_cm=turnoff,
    ) * 1e-12

    h = float(params.get("derivative_step_kV_cm", 1e-3))
    if not np.isfinite(h) or h <= 0.0:
        raise ValueError("lippmann_riegler_qEg_lut.derivative_step_kV_cm must be positive")
    E_minus = np.maximum(E_kV_cm - h, 0.0)
    E_plus = E_kV_cm + h
    q_minus = charge_pC(
        E_minus,
        gap_mm,
        pressure_mbar=pressure,
        low_field_turnoff_width_kV_cm=turnoff,
    ) * 1e-12
    q_plus = charge_pC(
        E_plus,
        gap_mm,
        pressure_mbar=pressure,
        low_field_turnoff_width_kV_cm=turnoff,
    ) * 1e-12
    dq_dE = (q_plus - q_minus) / (E_plus - E_minus)
    dq_dratio = dq_dE * E0_kV_cm
    return q, dq_dratio


CHARGE_MODELS: dict[str, ChargeModel] = {
    "zero": _zero_charge,
    "constant": _constant_charge,
    "normalized_logistic": _normalized_logistic_charge,
    "tabulated": _tabulated_charge,
    "alice_250um_empirical": _alice_250um_empirical_charge,
    "lippmann_riegler_qEg_lut": _lippmann_riegler_qeg_lut_charge,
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
