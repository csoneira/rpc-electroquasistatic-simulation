"""RPC-133: bounded continuation of RPC-132 with exact dark current and impulse checks."""
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import sys
import traceback

import numpy as np
from scipy import sparse
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitVoltageState, SplitEQSSolver, rebase_split_reference,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import (
    apply_split_capacitive_jump, _jump_edge_balance, _recover_grouped_jump_storage,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitance_reporting import CapacitanceSolveHistory
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.backends.serialization import jsonable

root, out = map(Path, sys.argv[1:3])
prior = Path.home() / "rpc-eqs-audit-artifacts"
# Continue the exact returned pair from the successful RPC-132 event.
# This is a new bounded dark relaxation/shutdown experiment, not a native
# restart or reconstruction of RPC-046.
p125 = prior / "rpc125-2026-12-15_13-32-28"
p132 = prior / "rpc132-2026-12-15_14-46-41"
p116 = prior / "rpc116-2026-12-15_09-02-44"
requirements = {
    "seed": (p125 / "seed.npz", "cd06d57ccde182b3f448374133ebbd6c92a3cac3212298da052aa843b4cde1c8"),
    "pair": (p132 / "corrected_returned.npz", "690202812864d9faf261386f10a7d9cb4496a72941c975848ad36b8ff3446f62"),
    "C": (p116 / "frame2_self_C.npz", "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"),
    "G": (p116 / "frame2_self_G.npz", "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"),
}
resolved = {}
for key, (path, expected) in requirements.items():
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise RuntimeError(f"artifact hash mismatch: {path}")
    resolved[key] = path
print("RPC133_INPUTS " + json.dumps({k: {"path": str(v[0]), "sha256": v[1]}
                                      for k, v in requirements.items()}), flush=True)
assert simulation_code_digest() == "bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58"
plan = build_proposal_plan(root / "configs/specific/proposals", "disk_spacer_active_solver_assessment",
                           abstract_experiment_ids={"disk_spacers_direct"}, dimensions={"2D"})
assert len(plan.region.points) == 1
point = plan.region.points[0]
assert point.point_id == "disk_spacers_direct__p0001"
model = SlowRPCSimulation(point).model
assert model.N == 4680 and len(model.free_idx) == 4678
for name in ("C", "G"):
    actual, saved = getattr(model, name), sparse.load_npz(resolved[name])
    assert actual.shape == saved.shape and (actual != saved).nnz == 0, name
    assert (actual != actual.T).nnz == 0, name
with np.load(resolved["seed"], allow_pickle=False) as saved:
    assert np.array_equal(saved["x_nodes_m"], model.x)
    assert np.array_equal(saved["z_nodes_m"], model.z)
    assert np.array_equal(saved["free_idx"], model.free_idx)
    assert np.array_equal(saved["fixed_idx"], model.fixed_idx)
    assert np.array_equal(saved["fixed_V"], [0., 1999.404])
model.apply_operations(hv_scale=0.95, flux_scale=0.)
assert np.array_equal(model.nominal_fixed_V, [0., 2000.])
assert np.array_equal(model.fixed_V, model.nominal_fixed_V * 0.95)
with np.load(resolved["pair"], allow_pickle=False) as saved:
    state = SplitVoltageState(saved["reference_V"], saved["correction_V"])
assert state.reference_V.shape == (model.N,)
assert np.array_equal(state.reference_V[model.fixed_idx], model.fixed_V)
assert np.all(state.correction_V[model.fixed_idx] == 0.)
assert not np.any(model.local_flux_Hz_cm2)
gedges = sparse.triu(model.G, k=1, format="coo")
selected = -gedges.data >= 1.
gu, gv = gedges.row[selected], gedges.col[selected]
assert len(gu) == 277 and len(np.unique(np.r_[gu, gv])) == 184
assert np.all(state.reference_V[gu] == state.reference_V[gv])
np.savez_compressed(out / "initial_pair.npz", reference_V=state.reference_V,
                    correction_V=state.correction_V, fixed_V=model.fixed_V)
edges = sparse.triu(model.C, k=1, format="coo")
keep = edges.data < 0.
assert np.all(edges.data <= 0.) and np.all(np.isfinite(edges.data))
u, v, weights = edges.row[keep], edges.col[keep], -edges.data[keep]
free = model.free_idx
def Q(x):
    return Fraction.from_float(float(x))

def diagnose(label, after, *, increment=False):
    # Exact rational arithmetic on stored binary64 inputs, not an
    # independent spatial discretization or a higher-precision solution.
    if increment:
        ref, corr = after.reference_V, after.correction_V
        dv = [Q(x) + Q(y) for x, y in zip(ref, corr)]
        dr, dc = ref.astype(np.longdouble), corr.astype(np.longdouble)
    else:
        dv = [Q(r1)-Q(r0)+Q(c1)-Q(c0)
              for r1, r0, c1, c0 in zip(after.reference_V, old.reference_V,
                                        after.correction_V, old.correction_V)]
        dr = after.reference_V.astype(np.longdouble) - old.reference_V
        dc = after.correction_V.astype(np.longdouble) - old.correction_V
    balance = [Fraction(0) for _ in range(model.N)]
    scale = [Fraction(0) for _ in range(model.N)]
    for i, j, w in zip(u, v, weights):
        q = Q(w) * (dv[i] - dv[j])
        balance[i] += q
        balance[j] -= q
        scale[i] += abs(q)
        scale[j] += abs(q)
    limit = [Q(1e-30) + Q(1e-6)*x for x in scale]
    ratios = [abs(balance[i])/limit[i] for i in free]
    worst = int(free[max(range(len(free)), key=lambda k: ratios[k])])
    ld, ls = _jump_edge_balance(model, dr, dc)
    ld_ratio = np.abs(ld[free]) / (np.longdouble(1e-30) + np.longdouble(1e-6)*ls[free])
    def at(i):
        return {"node": int(i), "exact_balance_C": float(balance[i]), "exact_limit_C": float(limit[i]),
                "exact_ratio": float(abs(balance[i])/limit[i]), "longdouble_balance_C": float(ld[i]),
                "longdouble_limit_C": float(np.longdouble(1e-30)+np.longdouble(1e-6)*ls[i])}
    result = {"stage": label, "strict_exact_pass": all(x <= 1 for x in ratios),
              "strict_longdouble_pass": bool(np.all(ld_ratio <= 1)),
              "exact_failed_rows": sum(x > 1 for x in ratios),
              "worst_exact": at(worst), "historical_node_103": at(103),
              "worst_longdouble": at(int(free[np.argmax(ld_ratio)])),
              "terminal_charge_C": [float(balance[i]) for i in model.fixed_idx],
              "exact_net_charge_C": float(sum(balance)),
              "max_evaluation_difference_C": float(np.max(np.abs(ld-np.asarray([float(x) for x in balance], dtype=np.longdouble))))}
    np.savez_compressed(out / f"{label}.npz", reference_V=after.reference_V,
                        correction_V=after.correction_V, longdouble_balance_C=ld,
                        exact_balance_C=np.asarray([float(x) for x in balance]),
                        exact_limit_C=np.asarray([float(x) for x in limit]))
    print("RPC133_CHARGE " + json.dumps(result, allow_nan=False), flush=True)
    return result

# Exact rational reconstruction of the dark backward-Euler current:
# every discrete edge contributes opposite currents to its two endpoints.
# Same spatial network, independent arithmetic, not continuum validation.
assert np.all(gedges.data <= 0.) and np.all(np.isfinite(gedges.data))
gkeep = gedges.data < 0.
ge = [(int(i), int(j), Q(w)) for i, j, w in zip(
    gedges.row[gkeep], gedges.col[gkeep], -gedges.data[gkeep])]
ce = [(int(i), int(j), Q(w)) for i, j, w in zip(u, v, weights)]
def current_check(label, before, after, dt, result):
    assert np.array_equal(before.reference_V, after.reference_V)
    assert np.all(result.deposition_current_A == 0.)
    voltage = [Q(r)+Q(c) for r, c in zip(after.reference_V, after.correction_V)]
    change = [(Q(c1)-Q(c0))/Q(dt) for c1, c0 in
              zip(after.correction_V, before.correction_V)]
    balance = [Fraction(0) for _ in range(model.N)]
    scale = [Fraction(0) for _ in range(model.N)]
    for es, vector in ((ge, voltage), (ce, change)):
        for i, j, w in es:
            current = w * (vector[i] - vector[j])
            balance[i] += current
            balance[j] -= current
            scale[i] += abs(current)
            scale[j] += abs(current)
    atol, rtol = Q(1e-18), Q(1e-8)
    ratios = [abs(balance[i])/(atol+rtol*scale[i]) for i in free]
    k = max(range(len(free)), key=lambda k: ratios[k])
    worst = int(free[k])
    terminal = sum(balance[i] for i in model.fixed_idx)
    terminal_ratio = abs(terminal)/(atol+rtol*sum(scale[i] for i in model.fixed_idx))
    exact_pass = max(ratios[k], terminal_ratio) <= 1
    assert sum(balance) == 0
    payload = {"step": label, "dt_s": dt, "exact_pass": bool(exact_pass),
               "worst_node": worst, "max_free_normalized_error": float(ratios[k]),
               "worst_free_residual_A": float(balance[worst]),
               "worst_free_limit_A": float(atol+rtol*scale[worst]),
               "terminal_normalized_error": float(terminal_ratio),
               "terminal_current_A": [float(balance[i]) for i in model.fixed_idx],
               "terminal_net_A": float(terminal),
               "backend_normalized_error": result.max_normalized_current_error,
               "backend_free_residual_inf_A": result.free_residual_inf_A,
               "iterations": result.iterations}
    np.savez_compressed(out / f"{label}_after.npz", reference_V=after.reference_V,
                        correction_V=after.correction_V,
                        exact_balance_A=np.asarray([float(x) for x in balance]),
                        exact_limit_A=np.asarray([float(atol+rtol*x) for x in scale]),
                        backend_reaction_A=result.reaction_A)
    print("RPC133_CURRENT " + json.dumps(payload, allow_nan=False), flush=True)
    return payload

# Capture actual immutable objects from the existing event code.
captured = {}
def local_trace(frame, event, arg):
    if event in ("line", "return", "exception"):
        for key in ("jump", "updated", "transferred", "recovered"):
            value = frame.f_locals.get(key)
            if isinstance(value, SplitVoltageState):
                captured.setdefault(key, value)
    return local_trace
def transfer_trace(frame, event, arg):
    if event in ("line", "return", "exception"):
        key = ("recovered" if frame.f_code is _recover_grouped_jump_storage.__code__
               else "transferred")
        value = frame.f_locals.get(key)
        if isinstance(value, SplitVoltageState):
            captured.setdefault("inner_"+key, value)
    return transfer_trace
def trace(frame, event, arg):
    if event == "call":
        if frame.f_code is apply_split_capacitive_jump.__code__:
            return local_trace
        if frame.f_code in (_recover_grouped_jump_storage.__code__,
                            rebase_split_reference.__code__):
            return transfer_trace
    return None

currents, events = [], []
failure = None
# Four remaining prescribed coarse ramp levels are evaluated, with a single
# 0.1 s backward-Euler relaxation at the preceding fixed setpoint.
# No adaptive or temporal-accuracy claim is made for this prescribed step.
for k, hv in ((7, 0.8), (8, 0.5), (9, 0.2), (10, 0.0)):
    label = f"step_{k:03d}"
    dt = 0.1
    np.savez_compressed(out / f"{label}_before.npz", reference_V=state.reference_V,
                        correction_V=state.correction_V, fixed_V=model.fixed_V)
    try:
        # Construct a new solver at each changed boundary, using the
        # unchanged split defaults (strict 1e-18 A and 1e-8 relative).
        result = SplitEQSSolver(model).step(state, dt)
    except (RuntimeError, ValueError) as error:
        traceback.print_exc()
        failure = {"stage": label, "error": str(error)}
        frames = [f.f_locals for f, _ in traceback.walk_tb(error.__traceback__)
                  if f.f_code.co_name == "_solve"]
        if frames and isinstance(frames[-1].get("state"), SplitVoltageState):
            trial = frames[-1]["state"]
            np.savez_compressed(out / f"{label}_failed.npz", reference_V=trial.reference_V,
                                correction_V=trial.correction_V)
        break
    diagnostic = current_check(label, state, result.state, dt, result)
    currents.append(diagnostic)
    state = result.state
    if not diagnostic["exact_pass"]:
        failure = {"stage": label, "error": "independent exact current certificate failed"}
        break
    old = state
    next_fixed = model.nominal_fixed_V * hv
    assert np.all(old.reference_V[gu] == old.reference_V[gv])
    label = f"event_{k:03d}"
    np.savez_compressed(out / f"{label}_before.npz", reference_V=old.reference_V,
                        correction_V=old.correction_V, fixed_V=model.fixed_V,
                        next_fixed_V=next_fixed)
    captured.clear()
    solves = CapacitanceSolveHistory(model._solve_capacitance)
    stages = []
    error_text = None
    failed_ideal = None
    metrics = {}
    after = None
    try:
        sys.settrace(trace)
        try:
            after, metrics = apply_split_capacitive_jump(
                model, old, next_fixed, solves, min_conductance_S=1.)
        finally:
            sys.settrace(None)
    except (RuntimeError, ValueError) as error:
        error_text = str(error)
        traceback.print_exc()
        refined = [f.f_locals for f, _ in traceback.walk_tb(error.__traceback__)
                   if f.f_code.co_name == "_refine_split_capacitance"]
        if refined and "jump" not in captured:
            last = refined[-1]
            failed_ideal = SplitVoltageState(last["ref"], last["corr"])
    if failed_ideal is not None:
        stages.append(diagnose(label+"_failed_ideal_increment", failed_ideal, increment=True))
    for stage, key, inc in (("ideal_increment", "jump", True),
                            ("combined", "updated", False),
                            ("rebased", "transferred", False),
                            ("recovery_trial", "recovered", False),
                            ("inner_rebase_trial", "inner_transferred", False),
                            ("inner_recovery_trial", "inner_recovered", False)):
        if key in captured:
            stages.append(diagnose(label+"_"+stage, captured[key], increment=inc))
    final = None
    if after is not None:
        assert "jump" in captured and "updated" in captured
        chosen = "recovered" if metrics.get("split_storage_recovered") else "transferred"
        assert chosen in captured
        assert np.array_equal(after.reference_V, captured[chosen].reference_V)
        assert np.array_equal(after.correction_V, captured[chosen].correction_V)
        assert np.array_equal(after.reference_V[model.fixed_idx], next_fixed)
        assert np.all(after.correction_V[model.fixed_idx] == 0.)
        assert np.all(after.reference_V[gu] == after.reference_V[gv])
        final = diagnose(label+"_returned", after)
    companion_check = None
    if after is not None and metrics.get("split_storage_recovered"):
        # Independently check the exceptional rounded companion rule.
        increment = captured["jump"]
        target = [Q(r0)+Q(c0)+Q(rj)+Q(cj) for r0,c0,rj,cj in zip(
            old.reference_V,old.correction_V,increment.reference_V,increment.correction_V)]
        rounded = np.asarray([float(x) for x in target])
        companion = after.rounded_potential_V()
        changed = np.flatnonzero(companion != rounded)
        grouped = set(np.r_[gu,gv].tolist())
        nearest_ok = all(int(i) in grouped
                         and np.nextafter(rounded[i],companion[i]) == companion[i]
                         and float(target[i]-Q(after.reference_V[i])) == after.correction_V[i]
                         for i in changed)
        change_inf = float(np.max(np.abs(companion[changed]-rounded[changed]),initial=0.))
        companion_check = {"changed_nodes":changed.tolist(),"nearest_adjacent_pass":bool(nearest_ok),
                           "change_inf_V":change_inf,
                           "metrics_match":bool(metrics.get("split_storage_rounded_changed_nodes")==len(changed)
                             and metrics.get("split_storage_rounded_change_inf_V")==change_inf)}
    ideal_ok = any(s["stage"] == label+"_ideal_increment"
                   and s["strict_exact_pass"] and s["strict_longdouble_pass"] for s in stages)
    # A rejected intermediate is diagnostic evidence, not an accepted
    # state. Only the ideal increment and actual returned pair are gates.
    accepted = bool(ideal_ok and final is not None
                    and final["strict_exact_pass"] and final["strict_longdouble_pass"]
                    and (companion_check is None or (companion_check["nearest_adjacent_pass"]
                                                    and companion_check["metrics_match"])))
    event = {"event": label, "old_fixed_V": model.fixed_V.tolist(),
             "next_fixed_V": next_fixed.tolist(), "operation_returned": after is not None,
             "accepted": accepted, "error": error_text, "stages": stages,
             "final": final, "companion_check":companion_check, "metrics": jsonable(metrics),
             "capacitance_work": jsonable(solves.diagnostics())}
    events.append(event)
    print("RPC133_EVENT " + json.dumps(event, allow_nan=False), flush=True)
    if not accepted:
        failure = {"stage": label, "error": error_text or "independent exact charge certificate failed"}
        break
    # The pure jump helper intentionally does not mutate boundary setpoints.
    assert np.array_equal(model.fixed_V, old.reference_V[model.fixed_idx])
    model.apply_operations(hv_scale=hv, flux_scale=0.)
    assert np.array_equal(model.fixed_V, next_fixed)
    state = after
# At zero applied HV the dark network has no external electrical work.
# Record a single additional backward-Euler step, independently certify
# current and compare stored electrostatic energies. Not an equilibrium test.
post_off = None
def energy_J(pair):
    voltage = [Q(r)+Q(c) for r,c in zip(pair.reference_V,pair.correction_V)]
    return sum(w*(voltage[i]-voltage[j])**2 for i,j,w in ce)/2

if failure is None and len(events) == 4 and len(currents) == 4:
    assert np.array_equal(model.fixed_V, [0.,0.])
    label = "step_011"
    dt = 0.1
    np.savez_compressed(out / f"{label}_before.npz", reference_V=state.reference_V,
                        correction_V=state.correction_V, fixed_V=model.fixed_V)
    try:
        result = SplitEQSSolver(model).step(state, dt)
    except (RuntimeError, ValueError) as error:
        traceback.print_exc()
        failure = {"stage": label, "error": str(error)}
        frames = [f.f_locals for f, _ in traceback.walk_tb(error.__traceback__)
                  if f.f_code.co_name == "_solve"]
        if frames and isinstance(frames[-1].get("state"), SplitVoltageState):
            trial = frames[-1]["state"]
            np.savez_compressed(out / f"{label}_failed.npz", reference_V=trial.reference_V,
                                correction_V=trial.correction_V)
    else:
        diagnostic = current_check(label, state, result.state, dt, result)
        currents.append(diagnostic)
        e0, e1 = energy_J(state), energy_J(result.state)
        post_off = {"dt_s":dt, "energy_before_J":float(e0), "energy_after_J":float(e1),
                    "energy_nonincreasing":bool(e1 <= e0),
                    "max_abs_rounded_potential_V":float(np.max(np.abs(result.state.rounded_potential_V())))}
        print("RPC133_POST_OFF " + json.dumps(post_off, allow_nan=False), flush=True)
        if not diagnostic["exact_pass"] or not post_off["energy_nonincreasing"]:
            failure = {"stage":label, "error":"independent zero-HV current or energy check failed"}
        else:
            state = result.state
summary = {"seed_kind":"exact_retained_RPC132_corrected_pair",
           "completed": failure is None and len(events) == 4 and len(currents) == 5
           and post_off is not None, "failure":failure,
           "last_accepted_fixed_V":model.fixed_V.tolist(),
           "currents":currents, "events":events, "post_off":post_off}
(out / "shutdown_summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
print("RPC133_SUMMARY " + json.dumps(summary, allow_nan=False), flush=True)
