"""Independent physical charge certificate for instantaneous capacitive jumps."""
from __future__ import annotations

import math
from fractions import Fraction

import numpy as np
from scipy.sparse import triu


from .split_eqs import (
    SplitVoltageState, equipotential_reference_state, rebase_split_reference,
    _equipotential_reference_coordinates,
)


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


def certify_ordinary_capacitive_jump(model, increment_V, *, voltage_scale_V=None):
    """Check an ordinary float64 jump to its attainable charge accuracy.

    Nearly equipotential nodes can have a tiny incident edge-charge scale,
    even at large absolute voltage. Include a local float64 backward-error
    allowance based on |C| times voltage magnitude, rather than demanding
    sub-resolution cancellation of those edge charges. The fixed factor
    is a numerical margin, not a physical charge tolerance or a rigorous
    forward-error bound. Keep the strict certificate result visible.
    For realized updates the caller supplies the magnitudes of both states.
    """
    increment = np.asarray(increment_V, dtype=np.longdouble)
    balance, scale = _jump_edge_balance(model, increment)
    voltage_scale = (np.abs(increment) if voltage_scale_V is None
                     else np.asarray(voltage_scale_V, dtype=np.longdouble))
    if (voltage_scale.shape != (model.N,) or not np.all(np.isfinite(voltage_scale))
            or np.any(voltage_scale < np.abs(increment))):
        raise ValueError("invalid ordinary jump voltage scale")
    free = model.free_idx
    allowance = 64 * np.finfo(float).eps * (abs(model.C) @ voltage_scale)[free]
    if not np.all(np.isfinite(allowance)):
        raise RuntimeError("nonfinite ordinary HV jump charge allowance")
    metrics = _certify_balance(model, balance, scale, 1e-6, 1e-30 + allowance)
    return {
        **metrics,
        "hv_jump_strict_charge_certified": bool(
            np.all(np.abs(balance[free]) <= 1e-30 + 1e-6 * scale[free])
        ),
        "hv_jump_roundoff_allowance_inf_C": float(np.max(allowance, initial=0.)),
    }


def _certify_balance(model, balance, scale, rtol, atol_C, *, context="ideal HV jump"):
    free = model.free_idx
    error = np.abs(balance[free])
    limit = atol_C + rtol * scale[free]
    if (not np.all(np.isfinite(balance)) or not np.all(np.isfinite(scale))
            or np.any(error > limit)):
        worst = int(np.argmax(np.divide(error, limit, out=np.full_like(error, np.inf),
                                        where=limit > 0))) if error.size else 0
        raise RuntimeError(
            f"{context} failed free-node charge conservation"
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
    return _refine_split_capacitance(model, ref, corr, solve_free, max_refinements)


def _refine_split_capacitance(model, ref, corr, solve_free, max_refinements,
                              *, context="ideal HV jump"):
    """Shared edge-residual correction of a zero-free-charge problem."""
    free = model.free_idx
    for count in range(max_refinements + 1):
        balance, scale = _jump_edge_balance(model, ref, corr)
        try:
            certificate = _certify_balance(model, balance, scale, 1e-6, 1e-30, context=context)
        except RuntimeError:
            if count == max_refinements:
                raise
            increment = solve_free(-np.asarray(balance[free], dtype=float))
            if not np.all(np.isfinite(increment)):
                raise RuntimeError(f"{context} refinement produced nonfinite correction")
            corr[free] += increment
        else:
            return SplitVoltageState(ref, corr), {**certificate, "hv_jump_refinements": count}
    raise AssertionError("unreachable split jump refinement")


def _certify_realized_split_jump(model, before, after):
    """Certify the actual stored components against the pre-event pair."""
    ref_delta = after.reference_V.astype(np.longdouble) - before.reference_V
    corr_delta = after.correction_V.astype(np.longdouble) - before.correction_V
    balance, scale = _jump_edge_balance(model, ref_delta, corr_delta)
    return _certify_balance(model, balance, scale, 1e-6, 1e-30,
                            context="realized HV jump")


def _certify_recovery_companion(terms, recovered, rounded, nodes):
    """Allow only demonstrably nearest-residual, adjacent grouped exports.

    A rounded companion is not the authoritative voltage state. At a
    rounding midpoint, rounding the correction then adding the reference
    can legitimately change the exported value by one adjacent float.
    Check exact binary64 operands on exceptional nodes; the caller must
    still certify the physical charge of the returned pair.
    """
    actual = recovered.rounded_potential_V()
    if not np.all(np.isfinite(actual)):
        raise RuntimeError("grouped HV storage recovery produced nonfinite companion")
    changed = np.flatnonzero(actual != rounded)
    if not len(changed):
        return 0, 0.
    if not np.all(np.isin(changed, nodes)):
        raise RuntimeError("grouped HV storage recovery changed ungrouped rounded target")
    q = lambda value: Fraction.from_float(float(value))
    for i in changed:
        i = int(i)
        target = sum((q(x) for x in terms[i]), Fraction(0))
        residual = target - q(recovered.reference_V[i])
        if (float(target) != rounded[i]
                or float(residual) != recovered.correction_V[i]
                or np.nextafter(rounded[i], actual[i]) != actual[i]):
            raise RuntimeError("grouped HV storage recovery changed rounded target beyond certified nearest residual")
    return int(len(changed)), float(np.max(np.abs(actual[changed] - rounded[changed])))


def _recover_grouped_jump_storage(model, state, jump, next_fixed, min_conductance_S):
    """Reconstruct from the original four terms, not a rounded failed pair.

    Select normalized reference coordinates outside the conductive groups;
    inside them retain the same flat-coordinate policy as ordinary rebasing.
    Compensated summation preserves small terms through coordinate selection
    and residual formation. This is a bounded storage alternative, not a
    charge correction, another capacitance solve or a tolerance relaxation.
    A two-component representation is not guaranteed to suffice.
    """
    terms = tuple(zip(state.reference_V, state.correction_V,
                      jump.reference_V, jump.correction_V))
    rounded = np.fromiter((math.fsum(t) for t in terms), dtype=float, count=model.N)
    fixed = model.fixed_idx
    if not np.array_equal(rounded[fixed], next_fixed):
        raise RuntimeError("grouped HV storage recovery changed prescribed voltages")
    flat, nodes = _equipotential_reference_coordinates(
        model, rounded, min_conductance_S, fixed_V=next_fixed,
    )
    reference = rounded.copy()
    reference[nodes] = flat[nodes]
    correction = np.fromiter(
        (math.fsum((*t, -r)) for t, r in zip(terms, reference)),
        dtype=float, count=model.N,
    )
    if np.any(correction[fixed] != 0.):
        raise RuntimeError("grouped HV storage recovery changed fixed corrections")
    recovered = SplitVoltageState(reference, correction)
    changed_count, changed_inf = _certify_recovery_companion(
        terms, recovered, rounded, nodes,
    )
    # Compare the stored representation against the four original terms,
    # including loss at grouped nodes. This is a diagnostic, not a bound.
    error = max((abs(math.fsum((*t, -r, -c)))
                 for t, r, c in zip(terms, reference, correction)), default=0.)
    return recovered, {
        "split_storage_recovered": True,
        "split_storage_rounded_changed_nodes": changed_count,
        "split_storage_rounded_change_inf_V": changed_inf,
        "split_storage_recovery_error_inf_V": error,
        "split_reference_rebased_nodes": int(np.count_nonzero(reference != rounded)),
        "split_reference_transfer_error_inf_V": error,
    }


def apply_split_capacitive_jump(model, state, next_fixed, solve_free, *,
                                min_conductance_S=None):
    """Apply a certified split jump without rounding the absolute state.

    When conductive reference grouping is enabled, restore its coordinate
    convention after HV changes, before the next fixed-reference solve.
    The same physical charge certificate applies to the actual returned
    state. Flux-only operations return the original pair unchanged.
    """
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
    # Retain the previous successful path. Only a failed realized storage
    # certificate can authorize an alternative grouped coordinate choice.
    # The ideal increment has already passed its unchanged strict gate.
    try:
        certificate = _certify_realized_split_jump(model, state, updated)
        if min_conductance_S is not None:
            transferred = rebase_split_reference(
                model, updated, float(min_conductance_S), fixed_V=next_fixed,
            )
            transfer_delta = (
                transferred.reference_V.astype(np.longdouble) - updated.reference_V
                + (transferred.correction_V.astype(np.longdouble) - updated.correction_V)
            )
            certificate = _certify_realized_split_jump(model, state, transferred)
            metrics = {
                **metrics,
                "split_reference_rebased_nodes": int(np.count_nonzero(
                    transferred.reference_V != updated.reference_V)),
                "split_reference_transfer_error_inf_V": float(np.max(
                    np.abs(transfer_delta), initial=0.)),
            }
            updated = transferred
    except RuntimeError as storage_error:
        if min_conductance_S is None:
            raise
        # Recover from the untouched old state and certified ideal increment,
        # not from a failed intermediate pair. No additional solve is allowed.
        try:
            recovered, recovery_metrics = _recover_grouped_jump_storage(
                model, state, jump, next_fixed, float(min_conductance_S),
            )
            certificate = _certify_realized_split_jump(model, state, recovered)
        except RuntimeError as recovery_error:
            raise recovery_error from storage_error
        updated = recovered
        metrics = {**metrics, **recovery_metrics}
    return updated, {**metrics, **{f"realized_{k}": v for k, v in certificate.items()}}


def _initial_metrics(metrics):
    return {key.replace("hv_jump_", "initial_"): value for key, value in metrics.items()}


def electrostatic_initial_charge_diagnostics(model, voltage):
    """Report the strict physical certificate for a legacy ordinary state.

    Ordinary callers retain their algebraic-solve contract. In near-flat
    regions, ordinary rounding alone can defeat a local relative charge
    criterion. Report failure rather than label that state certified or
    silently relax the split certificate.
    """
    balance, scale = _jump_edge_balance(model, voltage)
    if not np.all(np.isfinite(balance)) or not np.all(np.isfinite(scale)):
        raise RuntimeError("electrostatic initialization produced nonfinite edge charge")
    error = np.abs(balance[model.free_idx])
    local_scale = scale[model.free_idx]
    relative = np.divide(error, local_scale, out=np.zeros_like(error), where=local_scale > 0)
    return {
        "initial_free_charge_residual_inf_C": float(np.max(error, initial=0.)),
        "initial_free_charge_relative_error": float(np.max(relative, initial=0.)),
        "initial_free_charge_certified": bool(np.all(error <= 1e-30 + 1e-6 * local_scale)),
    }


def certify_electrostatic_initial_state(model, voltage, correction=None):
    """Certify the uncharged model-default state, not an arbitrary seed."""
    balance, scale = _jump_edge_balance(model, voltage, correction)
    return {**_initial_metrics(_certify_balance(
        model, balance, scale, 1e-6, 1e-30, context="electrostatic initialization",
    )), "initial_free_charge_certified": True}


def solve_split_electrostatic_state(model, solve_free, *, min_conductance_S=None):
    """Zero free-node charge with the model's actual fixed potentials.

    Select optional flat conductive reference coordinates before refinement.
    Never change material coefficients or mutate the prescribed setpoints.
    """
    voltage = np.zeros(model.N)
    voltage[model.fixed_idx] = model.fixed_V
    if np.any(model.fixed_V) and model.free_idx.size:
        voltage[model.free_idx] = solve_free(-(model.Cfb @ model.fixed_V))
    state = (SplitVoltageState.from_reference(voltage) if min_conductance_S is None
             else equipotential_reference_state(model, voltage, min_conductance_S))
    state, metrics = _refine_split_capacitance(
        model, state.reference_V.copy(), state.correction_V.copy(),
        solve_free, 4, context="electrostatic initialization",
    )
    return state, {**_initial_metrics(metrics), "initial_free_charge_certified": True}
