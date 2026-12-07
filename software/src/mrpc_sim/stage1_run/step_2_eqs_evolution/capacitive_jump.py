"""Independent physical charge certificate for instantaneous capacitive jumps."""
from __future__ import annotations

import numpy as np
from scipy.sparse import triu


def certify_capacitive_jump(model, increment_V, correction_increment_V=None,
                            *, rtol=1e-6, atol_C=1e-30):
    """Check zero free-node charge impulse from the original crossing edges.

    The inputs are *temporal* nodal increments, optionally split into
    reference and correction increments. No assembled diagonal or rounded
    absolute potential is used. The local scale is the sum of magnitudes of
    incident edge charge increments, not the norm of the entire network.
    A failure is explicit; this function does not modify or repair a state.
    """
    increment = np.asarray(increment_V, dtype=np.longdouble)
    if increment.shape != (model.N,) or not np.all(np.isfinite(increment)):
        raise ValueError("capacitive jump requires finite nodal increments")
    if not np.isfinite(rtol) or not 0 < rtol < 1 or not np.isfinite(atol_C) or atol_C < 0:
        raise ValueError("invalid capacitive jump charge tolerances")
    edges = triu(model.C, k=1, format="coo")
    if np.any(edges.data > 0) or not np.all(np.isfinite(edges.data)):
        raise ValueError("capacitive jump requires finite nonnegative capacitance edges")
    keep = edges.data < 0
    u, v = edges.row[keep], edges.col[keep]
    drop = increment[u] - increment[v]
    if correction_increment_V is not None:
        corr = np.asarray(correction_increment_V, dtype=np.longdouble)
        if corr.shape != increment.shape or not np.all(np.isfinite(corr)):
            raise ValueError("capacitive jump requires finite split correction increments")
        drop += corr[u] - corr[v]
    edge_charge = -edges.data[keep].astype(np.longdouble) * drop
    balance = np.zeros(model.N, dtype=np.longdouble)
    scale = np.zeros_like(balance)
    np.add.at(balance, u, edge_charge)
    np.add.at(balance, v, -edge_charge)
    np.add.at(scale, u, np.abs(edge_charge))
    np.add.at(scale, v, np.abs(edge_charge))
    free = model.free_idx
    error = np.abs(balance[free])
    limit = atol_C + rtol * scale[free]
    if (not np.all(np.isfinite(balance)) or not np.all(np.isfinite(scale))
            or np.any(error > limit)):
        worst = int(np.argmax(np.divide(error, limit, out=np.full_like(error, np.inf),
                                        where=limit > 0))) if error.size else 0
        raise RuntimeError(
            "ideal HV jump failed free-node charge conservation"
            + (f" at node {free[worst]}: residual={float(error[worst]):.6e} C, "
               f"limit={float(limit[worst]):.6e} C" if error.size else "")
        )
    relative = np.divide(error, scale[free], out=np.zeros_like(error), where=scale[free] > 0)
    return {
        "hv_jump_free_charge_residual_inf_C": float(np.max(error, initial=0.0)),
        "hv_jump_free_charge_relative_error": float(np.max(relative, initial=0.0)),
    }
