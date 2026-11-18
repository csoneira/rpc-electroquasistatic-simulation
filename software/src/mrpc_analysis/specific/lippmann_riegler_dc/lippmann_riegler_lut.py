from __future__ import annotations

"""Diagnostic reconstruction of the specialized Lippmann-Riegler q(E,g) fit.

This module is retained for independent reference comparisons only. The
production solver reads the common q(E,P,g) table through ``rate_loading``.
The diagnostic fit reads the original digitized source under ``data/``. Inside
each native field range, interpolation is performed with a monotone
PCHIP in log10(q), so every source point is recovered exactly. Outside the
native field ranges, the three source curves use shared low-field and
high-field log-q slopes. The shared tails keep the native family ordered and
prevent unphysical crossings during extrapolation.

Between native gaps, log10(q) is interpolated linearly. Gap extrapolation
outside 0.1--0.3 mm uses a fitted field-scaling exponent. The latter remains
intentionally provisional, especially for millimetre-scale gaps far outside
the microscopic source range.

The unsupported low-field continuation is additionally multiplied by a finite-
width C-infinity smooth turn-off. The gate is exactly one at and above the
lowest field supported by the source family, transitions continuously to zero
over ``DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM``, and has all derivatives equal
to zero at both ends of the transition. This avoids both an unphysical hard
step and an indefinitely non-zero avalanche tail. Native source points are
therefore unchanged exactly.
"""

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator

SOURCE_PRESSURE_MBAR = 970.0
DEFAULT_PRESSURE_MBAR = 1013.0
DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM = 10.0
SOURCE_CSV = (
    Path(__file__).resolve().parents[5]
    / "data"
    / "simulations"
    / "lippmann_riegler_2004_nima_517_54"
    / "source_curves.csv"
)

# The closure is evaluated repeatedly inside every Newton iteration. Constructing
# a PCHIP there dominates the 2D transient solve, so retain one interpolator per
# immutable source curve loaded by ``source_curves``.
_LOGQ_INTERPOLATORS = {}


@lru_cache(maxsize=16)
def source_curves(pressure_mbar: float = DEFAULT_PRESSURE_MBAR):
    df = pd.read_csv(SOURCE_CSV)
    curves = {}
    scale = float(pressure_mbar) / SOURCE_PRESSURE_MBAR
    for gap_mm, sub in df.groupby("gap_mm"):
        sub = sub.sort_values("field_kV_per_mm")
        curves[float(gap_mm)] = (
            sub["field_kV_per_mm"].to_numpy(float) * 10.0 * scale,
            sub["mean_total_signal_charge_pC"].to_numpy(float),
        )
    return curves


@lru_cache(maxsize=16)
def family_tail_slopes(pressure_mbar: float = DEFAULT_PRESSURE_MBAR) -> tuple[float, float]:
    """Return shared low/high d(log10 q)/dE slopes for the native family."""
    curves = source_curves(float(pressure_mbar))
    low = []
    high = []
    for E, q in curves.values():
        y = np.log10(q)
        low.append((y[1] - y[0]) / (E[1] - E[0]))
        high.append((y[-1] - y[-2]) / (E[-1] - E[-2]))
    return float(np.median(low)), float(np.median(high))


def _logq_on_curve(E_kV_cm, curve, low_slope: float, high_slope: float):
    E, q = curve
    x = np.asarray(E_kV_cm, dtype=float)
    cache_key = (id(E), id(q))
    cached = _LOGQ_INTERPOLATORS.get(cache_key)
    if cached is None or cached[0] is not E or cached[1] is not q:
        ytab = np.log10(q)
        pchip = PchipInterpolator(E, ytab, extrapolate=False)
        _LOGQ_INTERPOLATORS[cache_key] = (E, q, ytab, pchip)
    else:
        _, _, ytab, pchip = cached

    y = np.empty_like(x, dtype=float)
    left = x < E[0]
    middle = (x >= E[0]) & (x <= E[-1])
    right = x > E[-1]

    y[left] = ytab[0] + low_slope * (x[left] - E[0])
    y[middle] = pchip(x[middle])
    y[right] = ytab[-1] + high_slope * (x[right] - E[-1])
    return y


def _E_from_q(q_pC: float, curve) -> float:
    E, q = curve
    x = np.log10(q)
    target = float(np.log10(q_pC))
    if target < x[0]:
        return float(E[0] + (E[1] - E[0]) / (x[1] - x[0]) * (target - x[0]))
    if target > x[-1]:
        return float(E[-1] + (E[-1] - E[-2]) / (x[-1] - x[-2]) * (target - x[-1]))
    return float(np.interp(target, x, E))


@lru_cache(maxsize=16)
def fitted_gap_field_scaling_alpha(pressure_mbar: float = DEFAULT_PRESSURE_MBAR) -> float:
    curves = source_curves(float(pressure_mbar))
    gaps = np.array(sorted(curves), dtype=float)
    qlo = max(curves[g][1].min() for g in gaps)
    qhi = min(curves[g][1].max() for g in gaps)
    values = []
    for qref in np.logspace(np.log10(qlo), np.log10(qhi), 100):
        fields = np.array([_E_from_q(qref, curves[g]) for g in gaps])
        slope = np.polyfit(np.log(gaps), np.log(fields), 1)[0]
        values.append(-slope)
    return float(np.median(values))


@lru_cache(maxsize=16)
def _low_field_edge_powerlaw(pressure_mbar: float = DEFAULT_PRESSURE_MBAR) -> tuple[float, float]:
    """Fit E_edge = A * gap**beta through the first native source fields."""
    curves = source_curves(float(pressure_mbar))
    gaps = np.array(sorted(curves), dtype=float)
    edges = np.array([curves[g][0][0] for g in gaps], dtype=float)
    beta, log_A = np.polyfit(np.log(gaps), np.log(edges), 1)
    return float(np.exp(log_A)), float(beta)


def low_field_support_edge_kV_cm(
    gap_mm: float,
    pressure_mbar: float = DEFAULT_PRESSURE_MBAR,
) -> float:
    """Return the provisional low-field support edge for a requested gap.

    At 0.1, 0.2 and 0.3 mm this is exactly the first digitized field of that
    native curve. For other gaps the first-field locus is extrapolated with a
    simple log-log power law. This is an explicitly provisional geometric
    continuation, not a measured avalanche threshold.
    """
    gap = float(gap_mm)
    if gap <= 0.0:
        raise ValueError("gap_mm must be positive")
    curves = source_curves(float(pressure_mbar))
    for native_gap, (E, _) in curves.items():
        if np.isclose(gap, native_gap):
            return float(E[0])
    A, beta = _low_field_edge_powerlaw(float(pressure_mbar))
    return float(A * gap**beta)


def _cinf_smoothstep(t):
    """Standard C-infinity step: 0 for t<=0, 1 for t>=1."""
    x = np.asarray(t, dtype=float)
    out = np.zeros_like(x, dtype=float)
    out = np.where(x >= 1.0, 1.0, out)
    mask = (x > 0.0) & (x < 1.0)
    eps = np.finfo(float).eps
    safe = np.clip(x, eps, 1.0 - eps)
    with np.errstate(over="ignore", under="ignore", divide="ignore", invalid="ignore"):
        a = np.exp(-1.0 / safe)
        b = np.exp(-1.0 / (1.0 - safe))
        middle = a / (a + b)
    return np.where(mask, middle, out)


def _base_charge_pC(E_kV_cm, gap_mm: float, pressure_mbar: float):
    """Evaluate the ordered q(E,gap) surface before the low-field turn-off."""
    gap = float(gap_mm)
    if gap <= 0.0:
        raise ValueError("gap_mm must be positive")

    curves = source_curves(float(pressure_mbar))
    gaps = np.array(sorted(curves), dtype=float)
    E = np.asarray(E_kV_cm, dtype=float)
    alpha = fitted_gap_field_scaling_alpha(float(pressure_mbar))
    low_slope, high_slope = family_tail_slopes(float(pressure_mbar))

    def logq(field, g):
        return _logq_on_curve(field, curves[g], low_slope, high_slope)

    if gap < gaps[0]:
        Eeq = E * (gap / gaps[0]) ** alpha
        return 10.0 ** logq(Eeq, gaps[0])
    if gap > gaps[-1]:
        Eeq = E * (gap / gaps[-1]) ** alpha
        return 10.0 ** logq(Eeq, gaps[-1])

    for g in gaps:
        if np.isclose(gap, g):
            return 10.0 ** logq(E, g)

    hi = int(np.searchsorted(gaps, gap))
    g0, g1 = gaps[hi - 1], gaps[hi]
    w = (gap - g0) / (g1 - g0)
    log_value = (1.0 - w) * logq(E, g0) + w * logq(E, g1)
    return 10.0 ** log_value


def charge_pC(
    E_kV_cm,
    gap_mm: float,
    pressure_mbar: float = DEFAULT_PRESSURE_MBAR,
    low_field_turnoff_width_kV_cm: float | None = DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
):
    """Evaluate the provisional q(E,gap) plane in pC.

    By default the unsupported low-field tail is smoothly turned off over a
    finite 10 kV/cm interval below the first-field locus. Set
    ``low_field_turnoff_width_kV_cm=None`` to inspect the ungated extrapolated
    LUT. No native digitized point is altered by the gate.
    """
    E = np.asarray(E_kV_cm, dtype=float)
    base = _base_charge_pC(E, gap_mm, float(pressure_mbar))
    if low_field_turnoff_width_kV_cm is None:
        return base

    width = float(low_field_turnoff_width_kV_cm)
    if not np.isfinite(width) or width <= 0.0:
        raise ValueError("low_field_turnoff_width_kV_cm must be positive or None")

    edge = low_field_support_edge_kV_cm(gap_mm, float(pressure_mbar))
    off_field = edge - width
    gate = _cinf_smoothstep((E - off_field) / width)
    return base * gate


def build_lut(
    gaps_mm=None,
    fields_kV_cm=None,
    pressure_mbar: float = DEFAULT_PRESSURE_MBAR,
    low_field_turnoff_width_kV_cm: float | None = DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
) -> pd.DataFrame:
    if gaps_mm is None:
        gaps_mm = np.arange(0.05, 2.0001, 0.05)
    if fields_kV_cm is None:
        fields_kV_cm = np.arange(0.0, 200.0001, 1.0)
    rows = []
    for gap in np.asarray(gaps_mm, dtype=float):
        q = charge_pC(
            fields_kV_cm,
            gap,
            pressure_mbar,
            low_field_turnoff_width_kV_cm,
        )
        for field, value in zip(fields_kV_cm, q):
            rows.append((float(gap), float(field), float(value)))
    return pd.DataFrame(rows, columns=["gap_mm", "field_kV_cm", "q_pC"])
