"""RPC-132: one corrected event on retained RPC-130 input, exact charge checks."""
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
import hashlib
import json
import math
import os
import traceback
import sys

import numpy as np
from scipy import sparse
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitVoltageState, _equipotential_reference_coordinates, rebase_split_reference,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import _jump_edge_balance, apply_split_capacitive_jump
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitance_reporting import CapacitanceSolveHistory
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.backends.serialization import jsonable
from mrpc_sim.storage.timing_log import simulation_code_digest

root, out = map(Path, sys.argv[1:3])
prior = Path.home() / "rpc-eqs-audit-artifacts"
p130 = prior / "rpc130-2026-12-15_14-12-19"
p125 = prior / "rpc125-2026-12-15_13-32-28"
p116 = prior / "rpc116-2026-12-15_09-02-44"
p131 = prior / "rpc131-2026-12-15_14-21-55"
inputs = {
    "expected_recovered": (p131 / "direct_grouped_fsum.npz", "690202812864d9faf261386f10a7d9cb4496a72941c975848ad36b8ff3446f62"),
    "before": (p130 / "event_006_before.npz", "f2efdf02461be773571409fc5bbb9db07ec8fbb4ab204801c7e01040aae3a47f"),
    "ideal": (p130 / "event_006_ideal_increment.npz", "796c68a77aa18f3f286b73be105f41ae682cbcc7c2b80bea9c7f8e0d74251545"),
    "combined": (p130 / "event_006_combined.npz", "77c7515eecd7edbcb4f6b5cfb6fac521a822f69cf51bac27156273adeaaa150a"),
    "seed": (p125 / "seed.npz", "cd06d57ccde182b3f448374133ebbd6c92a3cac3212298da052aa843b4cde1c8"),
    "C": (p116 / "frame2_self_C.npz", "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"),
    "G": (p116 / "frame2_self_G.npz", "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"),
}
for path, digest in inputs.values():
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, str(path)
assert simulation_code_digest() == os.environ["RPC_EXPECTED_DIGEST"]
print("RPC132_INPUTS " + json.dumps({k: {"path": str(v[0]), "sha256": v[1]}
                                      for k, v in inputs.items()}), flush=True)
def load_pair(key):
    with np.load(inputs[key][0], allow_pickle=False) as data:
        assert data["reference_V"].dtype == data["correction_V"].dtype == np.float64
        return SplitVoltageState(data["reference_V"], data["correction_V"])
old, ideal, combined = (load_pair(k) for k in ("before", "ideal", "combined"))
with np.load(inputs["before"][0], allow_pickle=False) as data:
    fixed_V, next_fixed = data["fixed_V"].copy(), data["next_fixed_V"].copy()
with np.load(inputs["seed"][0], allow_pickle=False) as data:
    fixed, free = data["fixed_idx"].copy(), data["free_idx"].copy()
C = sparse.load_npz(inputs["C"][0])
G = sparse.load_npz(inputs["G"][0])
n = 4680
assert C.shape == G.shape == (n, n)
assert (C != C.T).nnz == (G != G.T).nnz == 0
assert len(fixed) == 2 and len(free) == n - 2
assert np.array_equal(np.sort(np.r_[fixed, free]), np.arange(n))
assert old.reference_V.shape == ideal.reference_V.shape == combined.reference_V.shape == (n,)
assert np.array_equal(fixed_V, [0., 1985.5])
assert np.allclose(next_fixed, [0., 1900.], rtol=0., atol=1e-12)
assert np.array_equal(old.reference_V[fixed], fixed_V)
assert np.all(old.correction_V[fixed] == 0.)
assert np.array_equal(combined.reference_V[fixed], next_fixed)
assert np.all(combined.correction_V[fixed] == 0.)
plan = build_proposal_plan(root / "configs/specific/proposals", "disk_spacer_active_solver_assessment",
                           abstract_experiment_ids={"disk_spacers_direct"}, dimensions={"2D"})
assert len(plan.region.points) == 1
point = plan.region.points[0]
assert point.point_id == "disk_spacers_direct__p0001"
model = SlowRPCSimulation(point).model
assert model.N == n
assert np.array_equal(model.free_idx, free) and np.array_equal(model.fixed_idx, fixed)
assert (model.C != C).nnz == (model.G != G).nnz == 0
with np.load(inputs["seed"][0], allow_pickle=False) as data:
    assert np.array_equal(data["x_nodes_m"], model.x)
    assert np.array_equal(data["z_nodes_m"], model.z)
model.apply_operations(hv_scale=0.992750, flux_scale=0.)
assert np.array_equal(model.fixed_V, fixed_V)
assert not np.any(model.local_flux_Hz_cm2)
assert np.array_equal(model.nominal_fixed_V * 0.95, next_fixed)
gedges = sparse.triu(G, k=1, format="coo")
gkeep = -gedges.data >= 1.
gu, gv = gedges.row[gkeep], gedges.col[gkeep]
assert len(gu) == 277 and len(np.unique(np.r_[gu, gv])) == 184
assert np.all(old.reference_V[gu] == old.reference_V[gv])
edges = sparse.triu(C, k=1, format="coo")
assert np.all(edges.data <= 0.) and np.all(np.isfinite(edges.data))
keep = edges.data < 0.
u, v, weights = edges.row[keep], edges.col[keep], -edges.data[keep]

def Q(x):
    return Fraction.from_float(float(x))

def values(pair):
    return [Q(r)+Q(c) for r, c in zip(pair.reference_V, pair.correction_V)]

old_v, delta_v, combined_v = map(values, (old, ideal, combined))
target = [a+b for a,b in zip(old_v, delta_v)]
assert all(target[i] == Q(x) for i,x in zip(fixed,next_fixed))
rounded = np.asarray([float(x) for x in target])
flat, nodes = _equipotential_reference_coordinates(model, rounded, 1., next_fixed)
assert len(nodes) == 184
grouped_ref = rounded.copy()
grouped_ref[nodes] = flat[nodes]
atol, rtol = Q(1e-30), Q(1e-6)

def charge(vector):
    balance = [Fraction(0) for _ in range(n)]
    scale = [Fraction(0) for _ in range(n)]
    for i,j,w in zip(u,v,weights):
        q = Q(w)*(vector[i]-vector[j])
        balance[i] += q
        balance[j] -= q
        scale[i] += abs(q)
        scale[j] += abs(q)
    assert sum(balance) == 0
    limit = [atol+rtol*x for x in scale]
    return balance, limit

ideal_balance, ideal_limit = charge(delta_v)
results = []
def evaluate(label, pair, *, increment=False):
    val = values(pair)
    if increment:
        dv = val
        err = [a-b for a,b in zip(val,delta_v)]
        dr = pair.reference_V.astype(np.longdouble)
        dc = pair.correction_V.astype(np.longdouble)
    else:
        dv = [a-b for a,b in zip(val,old_v)]
        err = [a-b for a,b in zip(val,target)]
        dr = pair.reference_V.astype(np.longdouble)-old.reference_V
        dc = pair.correction_V.astype(np.longdouble)-old.correction_V
    balance, limit = charge(dv)
    ratios = [abs(balance[i])/limit[i] for i in free]
    worst = int(free[max(range(len(free)),key=lambda k:ratios[k])])
    ld, ls = _jump_edge_balance(model, dr, dc)
    ld_ratio = np.abs(ld[free])/(np.longdouble(1e-30)+np.longdouble(1e-6)*ls[free])
    def at(i):
        return {"node": int(i), "balance_C": float(balance[i]), "limit_C": float(limit[i]),
                "ratio": float(abs(balance[i])/limit[i]),
                "storage_error_V": float(err[i]), "grouped": bool(i in nodes),
                "reference_V": float(pair.reference_V[i]),
                "correction_V": float(pair.correction_V[i])}
    incident = []
    for i,j,w in zip(u,v,weights):
        if i == 103 or j == 103:
            other = int(j if i == 103 else i)
            incident.append({"neighbor": other, "capacitance_F": float(w),
                             "neighbor_storage_error_V": float(err[other]),
                             "charge_error_C": float(Q(w)*(err[103]-err[other]))})
    assert sum(Q(w)*(err[103]-err[int(j if i == 103 else i)])
               for i,j,w in zip(u,v,weights) if i == 103 or j == 103) == balance[103]-ideal_balance[103]
    result = {"variant":label, "exact_pass":all(x<=1 for x in ratios),
              "longdouble_pass":bool(np.all(ld_ratio<=1)),
              "failed_free_rows":sum(x>1 for x in ratios),
              "worst":at(worst), "node_103":at(103),
              "node_103_incident":incident,
              "longdouble_max_ratio":float(np.max(ld_ratio)),
              "max_storage_error_V":float(max(map(abs,err))),
              "max_storage_error_node":max(range(n),key=lambda i:abs(err[i])),
              "flat_group_reference":bool(np.all(pair.reference_V[gu]==pair.reference_V[gv])),
              "fixed_match":bool(np.array_equal(pair.reference_V[fixed],next_fixed)
                                 and np.all(pair.correction_V[fixed]==0.)),
              "rounded_target_match":bool(np.array_equal(pair.rounded_potential_V(),rounded)),
              "terminal_charge_C":[float(balance[i]) for i in fixed]}
    np.savez_compressed(out / f"{label}.npz", reference_V=pair.reference_V,
                        correction_V=pair.correction_V,
                        storage_error_V=np.asarray([float(x) for x in err]),
                        exact_balance_C=np.asarray([float(x) for x in balance]),
                        exact_limit_C=np.asarray([float(x) for x in limit]),
                        longdouble_balance_C=ld)
    results.append(result)
    print("RPC132_VARIANT " + json.dumps(result,allow_nan=False),flush=True)
    return result

baseline_ideal = evaluate("ideal_increment",ideal,increment=True)
baseline = evaluate("existing_combined",combined)
assert baseline_ideal["exact_pass"] and baseline_ideal["longdouble_pass"]
assert baseline["exact_pass"] and baseline["longdouble_pass"]
assert baseline["worst"]["node"] == 4679
assert abs(baseline["worst"]["ratio"]-0.20931364816309125)<1e-9

# Execute only the corrected product event, not the previous dark step.
# Capture the actual computed ideal pair and the attempted/recovered states.
captured = {}
def local_trace(frame, event, arg):
    if event in ("line", "return", "exception"):
        for key in ("jump", "updated", "transferred", "recovered"):
            value = frame.f_locals.get(key)
            if isinstance(value, SplitVoltageState):
                captured.setdefault(key, value)
    return local_trace
def trace(frame, event, arg):
    if event == "call" and frame.f_code is apply_split_capacitive_jump.__code__:
        return local_trace
    return None

solves = CapacitanceSolveHistory(model._solve_capacitance)
after = None
metrics = {}
error_text = None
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
def same(a,b):
    return np.array_equal(a.reference_V,b.reference_V) and np.array_equal(a.correction_V,b.correction_V)

ideal_match = "jump" in captured and same(captured["jump"],ideal)
combined_match = "updated" in captured and same(captured["updated"],combined)
for key, value in captured.items():
    np.savez_compressed(out / f"actual_{key}.npz", reference_V=value.reference_V,
                        correction_V=value.correction_V)
# The comparison with the retained target is meaningful only if the
# unchanged ideal increment was reproduced. Preserve mismatches first.
expected = load_pair("expected_recovered")
recovered_match = after is not None and same(after,expected)
final = evaluate("corrected_returned",after) if after is not None and ideal_match else None
work = jsonable(solves.diagnostics())
# Independently verify the only allowed rounded discrepancies on the
# actual returned pair, against the exact four-term target.
changed = []
nearest_ok = False
if after is not None and ideal_match:
    companion = after.rounded_potential_V()
    changed = np.flatnonzero(companion != rounded).tolist()
    nearest_ok = all(i in nodes and np.nextafter(rounded[i],companion[i]) == companion[i]
                     and float(target[i]-Q(after.reference_V[i])) == after.correction_V[i]
                     for i in changed)
accepted = bool(after is not None and ideal_match and combined_match
                and recovered_match and metrics.get("split_storage_recovered") is True
                and final is not None and final["exact_pass"] and final["longdouble_pass"]
                and final["fixed_match"] and final["flat_group_reference"]
                and changed == [3366,3771] and nearest_ok
                and metrics.get("split_storage_rounded_changed_nodes") == 2
                and metrics.get("split_storage_rounded_change_inf_V") == 2.2737367544323206e-13
                and work.get("capacitance_solve_count") == 2
                and np.array_equal(model.fixed_V,fixed_V))
summary = {"accepted":accepted,"operation_returned":after is not None,
           "error":error_text,"actual_ideal_matches_retained":ideal_match,
           "actual_combined_matches_retained":combined_match,
           "returned_matches_offline_candidate":recovered_match,
           "rounded_changed_nodes":changed,"nearest_residual_verified":nearest_ok,
           "metrics":jsonable(metrics),"capacitance_work":work,
           "results":results}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC132_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
