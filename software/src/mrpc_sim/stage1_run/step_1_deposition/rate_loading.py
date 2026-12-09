from __future__ import annotations

"""Rate-loading closure for the MRPC field models.

The intended physical chain is

    incident flux Phi
        -> mean deposited charge per event q_dep(E_eff, P, g)
        -> current density j = Phi * q_dep
        -> interface current loading
        -> electroquasistatic field response.

Within this rate-loading chain, q_dep(E,P,g) is the detector-response closure that
contains the strong phenomenology. The identity j = Phi * q_dep is not itself
an empirical current law. The field solver downstream of the current source is
the electroquasistatic RC/FV model.

Built-in closures include the passive zero-source limit, constant charge,
ordinary tabulated data, and prepared empirical q(E,P,g) tables. The Alice,
Abbrescia, and Lippmann-Riegler tables share one CSV schema and evaluator.
Custom charge models can be registered without modifying the EQS solver.
"""

from collections.abc import Callable
import warnings

import numpy as np

from mrpc_sim.stage1_run.step_1_deposition.closure_inputs import (
    charge_closure_table_file,
    load_numeric_charge_closure_input,
)
from mrpc_sim.shared.physics import toy_avalanche_reference_charge_C


ChargeModel = Callable[[np.ndarray, dict], tuple[np.ndarray, np.ndarray]]
ChargeValueFunction = Callable[[np.ndarray, dict], np.ndarray]
ChargeDerivativeFunction = Callable[[np.ndarray, dict], np.ndarray]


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

    del cfg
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
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(q)):
        raise ValueError("rate_loading.tabulated coordinates and charges must be finite")
    if np.any(x < 0.0) or np.any(np.diff(x) <= 0.0):
        raise ValueError("rate_loading.tabulated.E_over_E0 must be non-negative and increase strictly")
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
    # The origin has only a right derivative in the magnitude coordinate.
    # When q(0)=0 this is also the derivative of the signed zero-spread law
    # at E=0. Preserve legacy endpoint conventions at all other boundaries.
    if x[0] == 0.0 and q[0] == 0.0:
        deriv = np.where(E_over_E0 == 0.0, slopes[0], deriv)
    return values, deriv


class ChargeClosureDomainWarning(UserWarning):
    """The numerical lookup extends beyond its tabulated coordinates."""


def _qeg_axis_outside(value, axis):
    return ((value < axis[0] and not np.isclose(value, axis[0], rtol=0, atol=1e-12))
            or (value > axis[-1] and not np.isclose(value, axis[-1], rtol=0, atol=1e-12)))


def _qeg_table_context(cfg, closure_id):
    """Resolve and validate the same table and coordinates for all consumers."""
    table = cfg.get("rate_loading", {}).get("tabulated_qEg_lut", {})
    table_file = table.get("table_file")
    if not isinstance(table_file, str) or not table_file.strip():
        table_file = charge_closure_table_file(closure_id)
    loaded = load_numeric_charge_closure_input(
        table_file,
        ("gap_mm", "pressure_mbar", "field_kV_cm", "q_pC_per_gap"),
    )
    gaps = loaded["gap_mm"]
    pressures = loaded["pressure_mbar"]
    fields = loaded["field_kV_cm"]
    charges = loaded["q_pC_per_gap"]
    if (
        np.any(gaps <= 0.0)
        or np.any(pressures <= 0.0)
        or np.any(fields < 0.0)
        or np.any(charges < 0.0)
    ):
        raise ValueError("q(E,P,g) LUT coordinates and charges must be non-negative")

    gap_values = np.unique(gaps)
    pressure_values = np.unique(pressures)
    curves = {}
    for pressure in pressure_values:
        for gap in gap_values:
            mask = (pressures == pressure) & (gaps == gap)
            curve_fields = fields[mask]
            curve_charges = charges[mask]
            order = np.argsort(curve_fields)
            curve_fields = curve_fields[order]
            curve_charges = curve_charges[order]
            if len(curve_fields) < 2 or np.any(np.diff(curve_fields) <= 0.0):
                raise ValueError(
                    f"q(E,P,g) LUT at P={pressure:g} mbar, g={gap:g} mm "
                    "needs at least two increasing field points"
                )
            curves[(float(pressure), float(gap))] = (curve_fields, curve_charges)


    gap_mm = float(cfg["geometry"]["gap_mm"])
    voltage_per_gap_V = float(cfg["electrical"]["voltage_per_gap_V"])
    if (not np.isfinite(gap_mm) or not np.isfinite(voltage_per_gap_V)
            or gap_mm <= 0.0 or voltage_per_gap_V <= 0.0):
        raise ValueError("gap_mm and voltage_per_gap_V must be finite and positive")
    nominal_field_kV_cm = voltage_per_gap_V / gap_mm / 100.0
    if not np.isfinite(nominal_field_kV_cm) or nominal_field_kV_cm <= 0.0:
        raise ValueError("nominal field must be finite and positive")
    environment = cfg.get("environment", {})
    pressure_requested = environment.get("internal_pressure_mbar")
    if pressure_requested is None:
        pressure_requested = table.get("pressure_mbar", 1013.0)
    pressure_requested = float(pressure_requested)
    if not np.isfinite(pressure_requested) or pressure_requested <= 0.0:
        raise ValueError("q(E,P,g) pressure_mbar must be finite and positive")

    return gap_values, pressure_values, curves, gap_mm, pressure_requested, nominal_field_kV_cm


def _qeg_interpolate_axis(value, axis):
    if len(axis) == 1 or value <= axis[0]:
        return float(axis[0]), float(axis[0]), 0.0
    if value >= axis[-1]:
        return float(axis[-1]), float(axis[-1]), 0.0
    upper = int(np.searchsorted(axis, value))
    lower = upper - 1
    weight = float((value - axis[lower]) / (axis[upper] - axis[lower]))
    return float(axis[lower]), float(axis[upper]), weight


def _qeg_weighted_coordinates(value, axis):
    lo, hi, weight = _qeg_interpolate_axis(value, axis)
    if lo == hi or weight == 0:
        return ((lo, 1.0),)
    if weight == 1:
        return ((hi, 1.0),)
    return ((lo, 1.0 - weight), (hi, weight))


def _qeg_contributing_curves(context):
    gaps, pressures, curves, gap, pressure, _ = context
    return tuple(
        (curves[(p, g)], wp * wg)
        for p, wp in _qeg_weighted_coordinates(pressure, pressures)
        for g, wg in _qeg_weighted_coordinates(gap, gaps)
        if wp * wg > 0.
    )


def _qeg_field_support(context):
    """Common field interval of the positively weighted field curves."""
    active = _qeg_contributing_curves(context)
    return max(curve[0][0] for curve, _ in active), min(curve[0][-1] for curve, _ in active)


def _tabulated_qeg_lut_charge(
    E_over_E0: np.ndarray,
    cfg: dict,
    *,
    closure_id: str = "tabulated_qEg_lut",
) -> tuple[np.ndarray, np.ndarray]:
    """Evaluate a prepared q(E, P, g) table with shared linear interpolation.

    CSV columns are ``gap_mm``, ``pressure_mbar``, ``field_kV_cm`` and
    ``q_pC_per_gap``. Field curves are linearly interpolated; below the first
    tabulated field the value is zero, and above the last field it is clamped.
    Gap and pressure are linearly interpolated between tabulated coordinates
    and clamped outside their tabulated ranges. Singleton gap or pressure axes
    therefore extend constantly. The optional out_of_support policy is warn
    (default), error, or allow. It controls diagnostics, not the numerical
    clamping rule. Low-field zero is the declared turnoff convention, including
    during HV startup, and is not rejected by this policy. The returned
    derivative is with respect to E/E0 and is used by the nonlinear solver.
    """

    table = cfg.get("rate_loading", {}).get("tabulated_qEg_lut", {})
    out_of_support = table.get("out_of_support", "warn")
    if out_of_support not in {"allow", "warn", "error"}:
        raise ValueError("tabulated_qEg_lut.out_of_support must be allow, warn, or error")

    def outside(message):
        if out_of_support == "error":
            raise ValueError(message)
        if out_of_support == "warn":
            warnings.warn(message, ChargeClosureDomainWarning, stacklevel=2)

    context = _qeg_table_context(cfg, closure_id)
    gap_values, pressure_values, curves, gap_mm, pressure_requested, nominal_field_kV_cm = context
    with np.errstate(over="ignore", invalid="ignore"):
        field_requested = np.maximum(np.asarray(E_over_E0, dtype=float), 0.0).reshape(-1) * nominal_field_kV_cm
    if not np.all(np.isfinite(field_requested)):
        raise ValueError("requested absolute field must be finite")

    def report_axis(value, axis, name, unit):
        if _qeg_axis_outside(value, axis):
            outside(f"closure {closure_id}: {name} {value:g} {unit} outside table "
                    f"[{axis[0]:g}, {axis[-1]:g}] {unit}; endpoint extension")

    report_axis(gap_mm, gap_values, "gap", "mm")
    report_axis(pressure_requested, pressure_values, "pressure", "mbar")

    _, max_supported_field = _qeg_field_support(context)
    if np.any(field_requested > max_supported_field + 1e-10):
        outside(f"closure {closure_id}: requested field exceeds a contributing "
                f"table curve's upper limit ({max_supported_field:g} kV/cm); endpoint extension")

    def evaluate_field_curve(pressure, gap):
        curve_field, curve_charge = curves[(float(pressure), float(gap))]
        values = np.interp(
            field_requested, curve_field, curve_charge, left=0.0, right=curve_charge[-1]
        )
        slopes = np.diff(curve_charge) / np.diff(curve_field)
        index = np.searchsorted(curve_field, field_requested, side="right") - 1
        index = np.clip(index, 0, len(slopes) - 1)
        derivative = slopes[index]
        derivative = np.where(
            (field_requested <= curve_field[0]) | (field_requested >= curve_field[-1]),
            0.0,
            derivative,
        )
        if curve_field[0] == 0.0 and curve_charge[0] == 0.0:
            derivative = np.where(field_requested == 0.0, slopes[0], derivative)
        return values, derivative * nominal_field_kV_cm

    def evaluate_pressure(pressure):
        gap_lo, gap_hi, weight = _qeg_interpolate_axis(gap_mm, gap_values)
        if weight == 1.:
            return evaluate_field_curve(pressure, gap_hi)
        q_lo, dq_lo = evaluate_field_curve(pressure, gap_lo)
        if gap_hi == gap_lo or weight == 0.:
            return q_lo, dq_lo
        q_hi, dq_hi = evaluate_field_curve(pressure, gap_hi)
        return (1.0 - weight) * q_lo + weight * q_hi, (1.0 - weight) * dq_lo + weight * dq_hi

    pressure_lo, pressure_hi, pressure_weight = _qeg_interpolate_axis(
        pressure_requested, pressure_values
    )
    if pressure_weight == 1.:
        q, dq = evaluate_pressure(pressure_hi)
    else:
        q_lo, dq_lo = evaluate_pressure(pressure_lo)
        if pressure_hi == pressure_lo or pressure_weight == 0.:
            q, dq = q_lo, dq_lo
        else:
            q_hi, dq_hi = evaluate_pressure(pressure_hi)
            q = (1.0 - pressure_weight) * q_lo + pressure_weight * q_hi
            dq = (1.0 - pressure_weight) * dq_lo + pressure_weight * dq_hi

    shape = np.asarray(E_over_E0).shape
    return (q * 1e-12).reshape(shape), (dq * 1e-12).reshape(shape)


def _closure_table_alias(closure_id: str):
    def evaluate(E_over_E0: np.ndarray, cfg: dict):
        return _tabulated_qeg_lut_charge(E_over_E0, cfg, closure_id=closure_id)

    return evaluate


CHARGE_MODELS: dict[str, ChargeModel] = {
    "zero": _zero_charge,
    "constant": _constant_charge,
    "tabulated": _tabulated_charge,
    "tabulated_qEg_lut": _tabulated_qeg_lut_charge,
    # Provenance-named closures share exactly the same q(E,P,g) evaluator.
    "alice_250um_empirical": _closure_table_alias("alice_250um_empirical"),
    "lippmann_riegler_qEg_lut": _closure_table_alias("lippmann_riegler_qEg_lut"),
    "abbrescia_2024_alice_std_anchor": _closure_table_alias(
        "abbrescia_2024_alice_std_anchor"
    ),
}


def register_deposited_charge_model(
    name: str,
    function: ChargeValueFunction,
    derivative: ChargeDerivativeFunction | None = None,
) -> None:
    """Register a custom deposited-charge closure without changing the solver.

    ``function`` receives ``(E_over_E0, cfg)`` and returns charge in coulombs per
    incident event and modeled gap. ``derivative``, when supplied, returns
    ``dq/d(E/E0)``. When omitted, a centered finite-difference derivative is
    constructed for the Newton Jacobian.
    """

    if not name:
        raise ValueError("Deposited-charge model name must be non-empty")
    if name in CHARGE_MODELS:
        raise ValueError(f"Deposited-charge model {name!r} is already registered")

    def wrapped(ratio: np.ndarray, cfg: dict) -> tuple[np.ndarray, np.ndarray]:
        x = np.asarray(ratio, dtype=float)
        q = np.asarray(function(x, cfg), dtype=float)
        if derivative is not None:
            dq = np.asarray(derivative(x, cfg), dtype=float)
        else:
            h = 1e-6
            lo = np.maximum(x - h, 0.0)
            hi = x + h
            q_lo = np.asarray(function(lo, cfg), dtype=float)
            q_hi = np.asarray(function(hi, cfg), dtype=float)
            dq = (q_hi - q_lo) / (hi - lo)
        return q, dq

    CHARGE_MODELS[name] = wrapped


def deposited_charge_and_derivative_C(
    E_over_E0,
    cfg: dict,
) -> tuple[np.ndarray, np.ndarray]:
    """Return q_dep and dq_dep/d(E/E0) for the configured charge closure."""

    ratio = _as_array(E_over_E0)
    if np.any(~np.isfinite(ratio)):
        raise ValueError("charge-closure field ratios must be finite")
    model_name = cfg.get("rate_loading", {}).get(
        "deposited_charge_model",
        "constant",
    )
    try:
        model = CHARGE_MODELS[model_name]
    except KeyError as exc:
        choices = ", ".join(sorted(CHARGE_MODELS))
        raise ValueError(
            f"unknown deposited-charge model {model_name!r}; choose {choices}"
        ) from exc
    q, dq = model(ratio, cfg)
    q = np.asarray(q, dtype=float)
    dq = np.asarray(dq, dtype=float)
    if q.shape != ratio.shape or dq.shape != ratio.shape:
        raise ValueError(
            f"deposited-charge model {model_name!r} must preserve the input shape"
        )
    if np.any(~np.isfinite(q)) or np.any(q < 0.0):
        raise ValueError(
            f"deposited-charge model {model_name!r} returned invalid charge"
        )
    if np.any(~np.isfinite(dq)):
        raise ValueError(
            f"deposited-charge model {model_name!r} returned invalid derivative"
        )
    return q, dq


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
