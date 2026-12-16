"""Optional source-work selection, independent of geometry and q(E)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .deposition_contracts import DepositionError
from .step_01_optional_electric_field import _real, _readonly


@dataclass(frozen=True, eq=False)
class SourceActivity:
    """Boolean masks indexed by (gap, *lateral_shape).

    physical_support describes available source area, independent of flux.
    irradiated_support, current_required and jacobian_required are work
    masks for the flux-weighted coupling, not validity masks for a universal
    per-event kernel and not receiver masks.
    """
    physical_support: np.ndarray
    irradiated_support: np.ndarray
    current_required: np.ndarray
    jacobian_required: np.ndarray


def evaluate_source_activity(*, E_eff_V_m, flux_Hz_m2, patch_area_m2,
                             blocked, zero_field_current_is_zero=False,
                             zero_field_jacobian_is_zero=False):
    """Select work without evaluating a charge closure or changing physics.

    Flux is prescribed and voltage independent, on the lateral axes only
    (or a uniform scalar). Area and blocked flags use the full gap shape.
    At exactly zero signed field, omission requires an explicit guarantee
    from the caller's complete response/transport convention, separately
    for current and the selected implicit Jacobian. Conservative defaults
    retain both; there is no tolerance, threshold or inferred derivative.
    An unevaluated source is not a universally zero physical K column.
    """
    E = _real(E_eff_V_m, "signed field")
    if E.ndim < 2 or any(n == 0 for n in E.shape):
        raise DepositionError("signed field requires nonempty gap and lateral axes")
    area = _real(patch_area_m2, "patch area")
    blocked = np.asarray(blocked)
    if area.shape != E.shape or blocked.shape != E.shape or blocked.dtype.kind != "b":
        raise DepositionError("patch area and boolean blocked mask must match signed field shape")
    flux = _real(flux_Hz_m2, "incident flux")
    if flux.ndim != 0 and flux.shape != E.shape[1:]:
        raise DepositionError("incident flux must be scalar or match lateral shape")
    if np.any(area < 0) or np.any(flux < 0):
        raise DepositionError("patch area and incident flux must be nonnegative")
    if not all(isinstance(v, (bool, np.bool_)) for v in
               (zero_field_current_is_zero, zero_field_jacobian_is_zero)):
        raise DepositionError("zero-field guarantees must be boolean")
    physical = (~blocked) & (area > 0)
    irradiated = physical & (flux > 0)
    current = irradiated & (E != 0) if zero_field_current_is_zero else irradiated
    jacobian = irradiated & (E != 0) if zero_field_jacobian_is_zero else irradiated
    return SourceActivity(*(_readonly(v) for v in
                            (physical, irradiated, current, jacobian)))
