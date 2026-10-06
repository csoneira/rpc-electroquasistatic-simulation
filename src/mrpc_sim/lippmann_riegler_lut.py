from __future__ import annotations

"""Provisional Lippmann-Riegler q(E, gap) lookup surface.

The source of truth is the digitized 0.1, 0.2 and 0.3 mm Fig. 11a data.
Interpolation is performed in log10(q). Field extrapolation continues the
endpoint log-q slopes so lower fields give progressively lower, non-zero
charges. Gap extrapolation outside 0.1--0.3 mm uses a fitted field-scaling
exponent. This is intentionally provisional, especially for millimetre-scale
gaps far outside the microscopic source range.
"""

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

SOURCE_PRESSURE_MBAR = 970.0
DEFAULT_PRESSURE_MBAR = 1013.0
SOURCE_CSV = (
    Path(__file__).resolve().parents[2]
    / "docs/publication/reference_data/lippmann_riegler_2004_fig11a_digitized.csv"
)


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


def _logq_on_curve(E_kV_cm, curve):
    E, q = curve
    x = np.asarray(E_kV_cm, dtype=float)
    ytab = np.log10(q)
    y = np.interp(x, E, ytab)
    slo = (ytab[1] - ytab[0]) / (E[1] - E[0])
    shi = (ytab[-1] - ytab[-2]) / (E[-1] - E[-2])
    y = np.where(x < E[0], ytab[0] + slo * (x - E[0]), y)
    y = np.where(x > E[-1], ytab[-1] + shi * (x - E[-1]), y)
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


def charge_pC(E_kV_cm, gap_mm: float, pressure_mbar: float = DEFAULT_PRESSURE_MBAR):
    """Evaluate the provisional q(E,gap) plane in pC.

    Native 0.1/0.2/0.3 mm curves are exact in log-space. Between native gaps,
    log10(q) is linearly interpolated. Outside that range the nearest boundary
    curve is evaluated at E_equiv = E*(gap/gap_boundary)**alpha.
    """
    gap = float(gap_mm)
    if gap <= 0.0:
        raise ValueError("gap_mm must be positive")
    curves = source_curves(float(pressure_mbar))
    gaps = np.array(sorted(curves), dtype=float)
    E = np.asarray(E_kV_cm, dtype=float)
    alpha = fitted_gap_field_scaling_alpha(float(pressure_mbar))

    if gap < gaps[0]:
        Eeq = E * (gap / gaps[0]) ** alpha
        return 10.0 ** _logq_on_curve(Eeq, curves[gaps[0]])
    if gap > gaps[-1]:
        Eeq = E * (gap / gaps[-1]) ** alpha
        return 10.0 ** _logq_on_curve(Eeq, curves[gaps[-1]])

    for g in gaps:
        if np.isclose(gap, g):
            return 10.0 ** _logq_on_curve(E, curves[g])

    hi = int(np.searchsorted(gaps, gap))
    g0, g1 = gaps[hi - 1], gaps[hi]
    w = (gap - g0) / (g1 - g0)
    logq = (1.0 - w) * _logq_on_curve(E, curves[g0]) + w * _logq_on_curve(E, curves[g1])
    return 10.0 ** logq


def build_lut(
    gaps_mm=None,
    fields_kV_cm=None,
    pressure_mbar: float = DEFAULT_PRESSURE_MBAR,
) -> pd.DataFrame:
    if gaps_mm is None:
        gaps_mm = np.arange(0.05, 2.0001, 0.05)
    if fields_kV_cm is None:
        fields_kV_cm = np.arange(20.0, 200.0001, 1.0)
    rows = []
    for gap in np.asarray(gaps_mm, dtype=float):
        q = charge_pC(fields_kV_cm, gap, pressure_mbar)
        for field, value in zip(fields_kV_cm, q):
            rows.append((float(gap), float(field), float(value)))
    return pd.DataFrame(rows, columns=["gap_mm", "field_kV_cm", "q_pC"])
