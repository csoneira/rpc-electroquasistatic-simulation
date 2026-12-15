"""RPC-124: new controlled grouped state and exact stored-pair charge diagnostics."""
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
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, equipotential_reference_state
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import (
    apply_split_capacitive_jump, _jump_edge_balance,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitance_reporting import CapacitanceSolveHistory
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.backends.serialization import jsonable

root, out = map(Path, sys.argv[1:3])
prior = Path.home() / "rpc-eqs-audit-artifacts"
# New controlled experiment, not a reconstruction of RPC-046.
# The recorded RPC-116 ordinary pre-irradiation state is an independent,
# provenance-checked starting vector for the new diagnostic.
prior116 = prior / "rpc116-2026-12-15_09-02-44"
requirements = {
    "state": ("failed_iterate.npz", "ab58656f100b40f3f191eaecc88eee302427495a4b75f0696cc226e632ef211c"),
    "C": ("frame2_self_C.npz", "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"),
    "G": ("frame2_self_G.npz", "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"),
}
resolved = {}
for key, (name, expected) in requirements.items():
    path = prior116 / name
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise RuntimeError(f"artifact hash mismatch: {path}")
    resolved[key] = path
print("RPC124_INPUTS " + json.dumps({k: {"path": str(resolved[k]), "sha256": v[1]}
                                      for k, v in requirements.items()}), flush=True)
assert simulation_code_digest() == "9fc66764c7566db6b559e08c92ff4d246ed22e0727f59ec17ddeab972a1fb57a"
plan = build_proposal_plan(root / "configs/specific/proposals", "disk_spacer_active_solver_assessment",
                           abstract_experiment_ids={"disk_spacers_direct"}, dimensions={"2D"})
assert len(plan.region.points) == 1
point = plan.region.points[0]
assert point.point_id == "disk_spacers_direct__p0001"
model = SlowRPCSimulation(point).model
assert model.N == 4680 and len(model.free_idx) == 4678
# Verify identical discrete network and node identity before using the
# earlier ordinary vector. No unavailable historical seed is substituted.
for name in ("C", "G"):
    actual, saved = getattr(model, name), sparse.load_npz(resolved[name])
    assert actual.shape == saved.shape and (actual != saved).nnz == 0, name
model.apply_operations(hv_scale=1., flux_scale=0.)
assert np.array_equal(model.nominal_fixed_V(), [0., 2000.])
with np.load(resolved["state"], allow_pickle=False) as saved:
    raw = saved["frame0_old_state"].copy()
    assert np.array_equal(saved["frame2_self_free_idx"], model.free_idx)
    assert np.array_equal(saved["frame2_self_fixed_idx"], model.fixed_idx)
    assert np.array_equal(saved["frame2_self_fixed_V"], model.fixed_V)
assert raw.shape == (model.N,) and np.all(np.isfinite(raw))
assert np.array_equal(raw[model.fixed_idx], model.fixed_V)
# Create a NEW dark boundary-compatible state by scaling the ordinary
# pre-irradiation vector, then choosing the opt-in flat reference coordinates.
# This is not a stationary solution, a resumed transient or the RPC-046 state.
model.apply_operations(hv_scale=0.999702, flux_scale=0.)
voltage = raw * 0.999702
assert np.array_equal(voltage[model.fixed_idx], model.fixed_V)
old = equipotential_reference_state(model, voltage, 1.)
assert np.array_equal(old.rounded_potential_V(), voltage)
assert np.all(old.correction_V[model.fixed_idx] == 0.)
assert not np.any(model.local_flux_Hz_cm2)
next_fixed = model.nominal_fixed_V() * 0.998816
assert np.isclose(model.fixed_V[1] - next_fixed[1], 1.772, rtol=0., atol=1e-10)
np.savez_compressed(out / "seed.npz", source_potential_V=raw,
                    scaled_potential_V=voltage, reference_V=old.reference_V,
                    correction_V=old.correction_V, x_nodes_m=model.x,
                    z_nodes_m=model.z, fixed_idx=model.fixed_idx,
                    free_idx=model.free_idx, fixed_V=model.fixed_V)
# Check historical grouping size and flat reference.
gedges = sparse.triu(model.G, k=1, format="coo")
selected = -gedges.data >= 1.
u, v = gedges.row[selected], gedges.col[selected]
assert len(u) == 277 and len(np.unique(np.r_[u, v])) == 184
assert np.all(old.reference_V[u] == old.reference_V[v])
print("RPC124_PRE_EVENT " + json.dumps({"fixed_V": model.fixed_V.tolist(),
      "next_fixed_V": next_fixed.tolist(), "grouped_edges": len(u),
      "grouped_nodes": len(np.unique(np.r_[u, v])),
      "comparison_scope": "new scaled/grouped RPC116 ordinary pre-irradiation seed; exact current G/C and node indices verified; not historical replay"}), flush=True)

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
    print("RPC124_CHARGE " + json.dumps(result, allow_nan=False), flush=True)
    return result

# Capture the actual immutable stage objects, including on successful
# return. Trace only this one function; no monkeypatch or extra solve.
captured = {}
def local_trace(frame, event, arg):
    if event in ("line", "return", "exception"):
        for key in ("jump", "updated", "transferred"):
            value = frame.f_locals.get(key)
            if isinstance(value, SplitVoltageState):
                captured.setdefault(key, value)
    return local_trace
def trace(frame, event, arg):
    if event == "call" and frame.f_code is apply_split_capacitive_jump.__code__:
        return local_trace
    return None

solves = CapacitanceSolveHistory(model._solve_capacitance)
stages = []
error_text = None
failed_ideal = None
metrics = {}
after = None
try:
    sys.settrace(trace)
    try:
        after, metrics = apply_split_capacitive_jump(model, old, next_fixed, solves, min_conductance_S=1.)
    finally:
        sys.settrace(None)
except RuntimeError as error:
    error_text = str(error)
    traceback.print_exc()
    refined = [f.f_locals for f, _ in traceback.walk_tb(error.__traceback__)
               if f.f_code.co_name == "_refine_split_capacitance"]
    if refined and "jump" not in captured:
        last = refined[-1]
        failed_ideal = SplitVoltageState(last["ref"], last["corr"])
if failed_ideal is not None:
    stages.append(diagnose("failed_ideal_increment", failed_ideal, increment=True))
for label, key, inc in (("ideal_increment", "jump", True),
                        ("combined", "updated", False),
                        ("rebased", "transferred", False)):
    if key in captured:
        stages.append(diagnose(label, captured[key], increment=inc))
if after is not None:
    assert all(k in captured for k in ("jump", "updated", "transferred"))
    assert np.array_equal(after.reference_V, captured["transferred"].reference_V)
    assert np.array_equal(after.correction_V, captured["transferred"].correction_V)
    print("RPC124_BACKEND_METRICS " + json.dumps(jsonable(metrics)), flush=True)
assert np.array_equal(model.fixed_V, old.reference_V[model.fixed_idx])
summary = {"seed_kind": "new_scaled_grouped_RPC116_ordinary_state",
           "operation_returned": error_text is None, "error": error_text, "stages": stages,
           "capacitance_work": jsonable(solves.diagnostics())}
(out / "shutdown_summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
print("RPC124_SUMMARY " + json.dumps(summary, allow_nan=False), flush=True)
