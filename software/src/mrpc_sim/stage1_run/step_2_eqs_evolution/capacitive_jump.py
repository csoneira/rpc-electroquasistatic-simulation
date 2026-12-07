"""Independent physical charge certificate for instantaneous capacitive jumps."""
from __future__ import annotations

import numpy as np
from scipy.sparse import triu


from .split_eqs import SplitVoltageState


def _jump_edge_balance(model, increment_V, correction_increment_V=None):
    """Physical impulse balance and incident absolute charge scale."""
    increment = np.asarray(increment_V, dtype=np.longdouble)
    if increment.shape != (model.N,) or not np.all(np.isfinite(increment)):
        raise ValueError("capacitive jump requires finite nodal increments")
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
    return balance, scale


def certify_capacitive_jump(model, increment_V, correction_increment_V=None,
                            *, rtol=1e-6, atol_C=1e-30):
    """Certify zero free-node charge impulse from temporal edge increments."""
    if not np.isfinite(rtol) or not 0 < rtol < 1 or not np.isfinite(atol_C) or atol_C < 0:
        raise ValueError("invalid capacitive jump charge tolerances")
    balance, scale = _jump_edge_balance(model, increment_V, correction_increment_V)
    return _certify_balance(model, balance, scale, rtol, atol_C)


def _certify_balance(model, balance, scale, rtol, atol_C):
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


def _two_sum(a, b):
    """Error-free float64 sum for finite operands without overflow."""
    total = a + b
    part = total - a
    return total, (a - (total - part)) + (b - part)


def solve_split_capacitive_jump(model, next_fixed, solve_free, *, max_refinements=4):
    """Solve an ideal voltage increment with bounded edge-residual refinement.

    Reuse the backend's original Cff solve as a correction operator. This
    cannot repair a singular factorization or guarantee convergence for
    arbitrary contrast. Each accepted result must satisfy the same physical
    charge certificate as an ordinary jump.
    """
    next_fixed = np.asarray(next_fixed, dtype=float)
    if (next_fixed.shape != model.fixed_V.shape or not np.all(np.isfinite(next_fixed))
            or not isinstance(max_refinements, int) or max_refinements < 0):
        raise ValueError("invalid split capacitive jump settings")
    ref = np.zeros(model.N)
    corr = np.zeros(model.N)
    fixed, free = model.fixed_idx, model.free_idx
    ref[fixed], corr[fixed] = _two_sum(next_fixed, -model.fixed_V)
    if not np.any(ref[fixed]) and not np.any(corr[fixed]):
        return SplitVoltageState(ref, corr), {"hv_jump_refinements": 0}
    ref[free] = solve_free(-(model.Cfb @ ref[fixed]))
    for count in range(max_refinements + 1):
        balance, scale = _jump_edge_balance(model, ref, corr)
        try:
            certificate = _certify_balance(model, balance, scale, 1e-6, 1e-30)
        except RuntimeError:
            if count == max_refinements:
                raise
            increment = solve_free(-np.asarray(balance[free], dtype=float))
            if not np.all(np.isfinite(increment)):
                raise RuntimeError("split HV jump refinement produced nonfinite correction")
            corr[free] += increment
        else:
            return SplitVoltageState(ref, corr), {**certificate, "hv_jump_refinements": count}
    raise AssertionError("unreachable split jump refinement")


def apply_split_capacitive_jump(model, state, next_fixed, solve_free):
    """Apply a certified split jump without rounding the absolute state."""
    fixed, free = model.fixed_idx, model.free_idx
    if (state.reference_V.shape != (model.N,)
            or not np.array_equal(state.reference_V[fixed], model.fixed_V)
            or np.any(state.correction_V[fixed] != 0.)):
        raise ValueError("split operation state does not match prescribed voltages")
    jump, metrics = solve_split_capacitive_jump(model, next_fixed, solve_free)
    if np.array_equal(next_fixed, model.fixed_V):
        return state, metrics
    reference = state.reference_V.copy()
    correction = state.correction_V.copy()
    # Add the reference jumps using TwoSum, then preserve the small
    # remainder alongside both correction components. A final physical
    # certificate catches precision lost when storing the two-component sum.
    reference[free], remainder = _two_sum(reference[free], jump.reference_V[free])
    correction[free] = np.asarray(
        correction[free].astype(np.longdouble) + remainder.astype(np.longdouble)
        + jump.correction_V[free].astype(np.longdouble), dtype=float)
    reference[fixed] = next_fixed
    correction[fixed] = 0.
    updated = SplitVoltageState(reference, correction)
    # Use exact two-part temporal differences of each stored component.
    # Combine the large components only after computing spatial drops.
    ref_delta = updated.reference_V.astype(np.longdouble) - state.reference_V
    corr_delta = updated.correction_V.astype(np.longdouble) - state.correction_V
    certificate = certify_capacitive_jump(model, ref_delta, corr_delta)
    return updated, {**metrics, **{f"realized_{k}": v for k, v in certificate.items()}}
