"""Optional numerical gap-field preprocessing; no geometry or charge closure."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .deposition_contracts import DepositionError


def _real(value, name):
    """Validate without prematurely rounding extended-precision differences."""
    a = np.asarray(value)
    if a.dtype.kind not in "iuf" or not np.all(np.isfinite(a)):
        raise DepositionError(f"{name} must be finite real numeric data")
    return a


def _readonly(value):
    a = np.ascontiguousarray(value)
    return np.frombuffer(a.tobytes(), dtype=a.dtype).reshape(a.shape)


def _gap_parameter(value, shape, name):
    """Accept scalar, explicit per-gap vector, or complete gap-indexed array."""
    a = _real(value, name)
    if a.ndim == 0:
        pass
    elif a.shape == (shape[0],):
        a = a.reshape((shape[0],) + (1,)*(len(shape)-1))
    elif a.shape != shape:
        raise DepositionError(f"{name} must be scalar, per-gap or full gap shape")
    if np.any(a <= 0):
        raise DepositionError(f"{name} must be positive")
    return np.broadcast_to(a, shape)


def _signed_gap_field(dv, length):
    """Numerical core for already validated drops and positive denominators."""
    with np.errstate(over="ignore", invalid="ignore", divide="ignore", under="ignore"):
        E = np.asarray(dv / length, dtype=float)
    if not np.all(np.isfinite(E)):
        raise DepositionError("electrical preprocessing output must be finite")
    return E


@dataclass(frozen=True, eq=False)
class GapElectricField:
    """Immutable outputs indexed (gap, *lateral_shape), with global x,y in SI.

    E_eff is the historical signed gap voltage gradient, not the physical
    Cartesian vector E=-grad(V). E_abs_V_m is its physical magnitude.
    The gap axis retains the caller's ordering; no geometry is inferred.
    """
    lateral_xy_m: np.ndarray
    E_eff_V_m: np.ndarray
    E_abs_V_m: np.ndarray
    field_sign: np.ndarray


def evaluate_gap_electric_field(*, gap_voltage_drop_V, gap_length_m,
                                lateral_xy_m):
    """Compute signed (V_upper - V_lower)/d and its magnitude in V/m.

    Supply the precision-safe voltage differences directly from the input
    boundary (or an equivalent external provider). Divide before rounding
    to the existing solver float64 field convention. Denominators must be
    finite and positive; no clipping or activity-dependent field masking.
    No nominal operating field or voltage enters this calculation.
    Both 2D and 3D use this same numerical interface.
    """
    dv = _real(gap_voltage_drop_V, "gap voltage drop")
    if dv.ndim < 2 or any(n == 0 for n in dv.shape):
        raise DepositionError("voltage drop requires nonempty gap and lateral axes")
    xy = _real(lateral_xy_m, "lateral coordinates")
    if xy.shape != dv.shape[1:] + (2,):
        raise DepositionError("lateral coordinates must match lateral shape with final x,y axis")
    length = _gap_parameter(gap_length_m, dv.shape, "gap length")
    E = _signed_gap_field(dv, length)
    with np.errstate(over="ignore", invalid="ignore"):
        xy = np.asarray(xy, dtype=float)
    if not np.all(np.isfinite(xy)):
        raise DepositionError("electrical preprocessing output must be finite")
    return GapElectricField(_readonly(xy), _readonly(E), _readonly(np.abs(E)),
                            _readonly(np.sign(E)))
