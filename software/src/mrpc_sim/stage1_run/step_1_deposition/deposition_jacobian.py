from __future__ import annotations

"""Sparse Step 1 contribution to the coupled EQS residual Jacobian."""

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import (
    DepositionError, DepositionResult, LocalGapColumnGeometry,
)


def deposition_residual_jacobian(
    *,
    result: DepositionResult,
    geometry: LocalGapColumnGeometry,
    E0_V_m: float,
    gap_m: float,
    global_to_free,
) -> csc_matrix:
    """Return the Step-1 contribution to d(base*V - I_dep)/dV.

    The implementation is nonlocal: ``dcurrent_dratio_A_per_source`` may
    populate arbitrary EQS-backed receiver nodes. Physical K receivers with no
    EQS node are intentionally absent from this Jacobian until a dedicated
    surface-charge state is added.
    """

    if not np.isfinite(E0_V_m) or E0_V_m <= 0.0:
        raise DepositionError("E0_V_m must be finite and positive")
    if not np.isfinite(gap_m) or gap_m <= 0.0:
        raise DepositionError("gap_m must be finite and positive")

    mapping = np.asarray(global_to_free, dtype=int)
    if mapping.shape != (geometry.n_eqs_nodes,):
        raise DepositionError("global_to_free has incompatible shape")

    n_sources = int(np.prod(geometry.source_shape))
    D = csc_matrix(result.dcurrent_dratio_A_per_source, dtype=float)
    if D.shape != (geometry.n_eqs_nodes, n_sources):
        raise DepositionError("dcurrent_dratio_A_per_source has incompatible shape")

    sign = np.asarray(result.field_sign, dtype=float).reshape(-1)
    charge = np.asarray(result.charge_C_per_event).reshape(-1)
    derivative = np.asarray(result.dcharge_dratio_C).reshape(-1)
    # The producer encodes a common zero-field slope in D using positive
    # orientation, or leaves the column zero for its nonsmooth convention.
    # Do not infer this policy from the configured backend name.
    sign = np.where((sign == 0.0) & (charge == 0.0)
                    & (derivative != 0.0), 1.0, sign)
    scale = sign / (float(E0_V_m) * float(gap_m))
    source = np.arange(n_sources, dtype=int)
    lower = geometry.lower_nodes.reshape(-1)
    upper = geometry.upper_nodes.reshape(-1)

    source_to_voltage = coo_matrix(
        (
            np.r_[-scale, scale],
            (
                np.r_[source, source],
                np.r_[lower, upper],
            ),
        ),
        shape=(n_sources, geometry.n_eqs_nodes),
    ).tocsc()

    dI_dV = (D @ source_to_voltage).tocsc()
    free_global = np.flatnonzero(mapping >= 0)
    if free_global.size == 0:
        return csc_matrix((0, 0), dtype=float)
    order = np.argsort(mapping[free_global])
    free_global = free_global[order]
    return (-dI_dV[free_global, :][:, free_global]).tocsc()

def local_gap_column_residual_jacobian(
    *,
    result: DepositionResult,
    geometry: LocalGapColumnGeometry,
    E0_V_m: float,
    gap_m: float,
    global_to_free,
) -> csc_matrix:
    """Backward-compatible alias for the generalized Step-1 Jacobian."""

    return deposition_residual_jacobian(
        result=result,
        geometry=geometry,
        E0_V_m=E0_V_m,
        gap_m=gap_m,
        global_to_free=global_to_free,
    )
