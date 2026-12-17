"""Optional physical-field charge response with no nominal-field coordinate."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .charge_closures import evaluate_charge_closure
from .deposition_contracts import DepositionError
from .step_01_optional_electric_field import _real, _readonly


@dataclass(frozen=True, eq=False)
class ChargeResponse:
    """Per-event charge (C) and magnitude-field derivative (C m/V)."""
    charge_C_per_event: np.ndarray
    dcharge_dfield_C_m_V: np.ndarray


def evaluate_charge_response(*, E_abs_V_m, cfg):
    """Evaluate the selected closure at physical |E|, without source masking.

    cfg supplies the selected closure and its constitutive parameters, e.g.
    numeric gap and pressure. No solver object or reference field is needed.
    Per-event quantities are not weighted by flux or area. Zero-field signed
    current/Jacobian conventions are handled by subsequent transport stages.
    """
    q, dq = _charge_response_values(E_abs_V_m, cfg)
    return ChargeResponse(_readonly(q), _readonly(dq))


def _charge_response_values(E_abs_V_m, cfg):
    """Validated numerical response, without the public owned snapshot."""
    field = _real(E_abs_V_m, "absolute electric field")
    if np.any(field < 0.):
        raise DepositionError("absolute electric field must be nonnegative")
    return evaluate_charge_closure(field, cfg)
