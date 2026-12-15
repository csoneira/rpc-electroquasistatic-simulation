"""RPC-122: isolated historical split HV event and exact stored-pair charge diagnostics."""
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
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import (
    apply_split_capacitive_jump, _jump_edge_balance,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitance_reporting import CapacitanceSolveHistory
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.backends.serialization import jsonable

root, out = map(Path, sys.argv[1:3])
prior = Path.home() / "rpc-eqs-audit-artifacts"
history = prior / "rpc046-aaa9bf9-20261209"
before = history / "shutdown/ramp_002_before.npz"
seed = prior / "rpc041-UZoM7OfN/segment_point/final_state.npz"
def check(path, expected):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, str(path)
check(before, "31958d9ac35a27b92d1f0d9da235f702d595ed14f180416d252c3a02790248eb")
check(seed, "8eeb0f752ee5b2e7c6db5e03e1b4376bb0625c462b41301545e229ce9756bd67")
assert simulation_code_digest() == "9fc66764c7566db6b559e08c92ff4d246ed22e0727f59ec17ddeab972a1fb57a"
plan = build_proposal_plan(root / "configs/specific/proposals", "disk_spacer_active_solver_assessment",
                           abstract_experiment_ids={"disk_spacers_direct"}, dimensions={"2D"})
assert len(plan.region.points) == 1
point = plan.region.points[0]
assert point.point_id == "disk_spacers_direct__p0001"
model = SlowRPCSimulation(point).model
assert model.N == 4680 and len(model.free_idx) == 4678
with np.load(seed, allow_pickle=False) as saved:
    assert np.array_equal(saved["x_nodes_m"], model.x)
    assert np.array_equal(saved["z_nodes_m"], model.z)
# Also verify current assembly against the captured RPC-116 native model.
p116 = prior / "rpc116-2026-12-15_09-02-44"
for name, digest in (
    ("C", "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"),
    ("G", "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"),
):
    path = p116 / f"frame2_self_{name}.npz"
    check(path, digest)
    actual, saved = getattr(model, name), sparse.load_npz(path)
    assert actual.shape == saved.shape and (actual != saved).nnz == 0, name
with np.load(before, allow_pickle=False) as saved:
    print("RPC122_STATE_KEYS", list(saved.files), flush=True)
    def read(names):
        keys = [k for k in names if k in saved.files]
        assert keys, f"missing explicit state component: {names}"
        value = saved[keys[0]]
        assert all(np.array_equal(value, saved[k]) for k in keys)
        return value
    old = SplitVoltageState(
        read(("potential_reference_V", "reference_V", "reference", "ref")),
        read(("potential_correction_V", "correction_V", "correction", "corr")),
    )
    rounded_keys = [k for k in ("potential_V", "rounded_potential_V", "rounded_V", "rounded", "V") if k in saved.files]
    for k in rounded_keys:
        assert np.array_equal(saved[k], old.rounded_potential_V()), k
assert old.reference_V.shape == (model.N,)
model.apply_operations(hv_scale=0.999702, flux_scale=0.)
assert np.array_equal(model.nominal_fixed_V(), [0., 2000.])
assert np.array_equal(old.reference_V[model.fixed_idx], model.fixed_V)
assert np.all(old.correction_V[model.fixed_idx] == 0.)
assert not np.any(model.local_flux_Hz_cm2)
next_fixed = model.nominal_fixed_V() * 0.998816
assert np.isclose(model.fixed_V[1] - next_fixed[1], 1.772, rtol=0., atol=1e-10)
# Check historical grouping size and flat reference.
gedges = sparse.triu(model.G, k=1, format="coo")
selected = -gedges.data >= 1.
u, v = gedges.row[selected], gedges.col[selected]
assert len(u) == 277 and len(np.unique(np.r_[u, v])) == 184
assert np.all(old.reference_V[u] == old.reference_V[v])
print("RPC122_PRE_EVENT " + json.dumps({"fixed_V": model.fixed_V.tolist(),
      "next_fixed_V": next_fixed.tolist(), "grouped_edges": len(u),
      "grouped_nodes": len(np.unique(np.r_[u, v])),
      "comparison_scope": "historical pair/axes/grouping; current G/C equal RPC116, historical G/C not archived"}), flush=True)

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
    print("RPC122_CHARGE " + json.dumps(result, allow_nan=False), flush=True)
    return result

solves = CapacitanceSolveHistory(model._solve_capacitance)
stages = []
error_text = None
try:
    after, metrics = apply_split_capacitive_jump(model, old, next_fixed, solves, min_conductance_S=1.)
except RuntimeError as error:
    error_text = str(error)
    traceback.print_exc()
    frames = [f for f, _ in traceback.walk_tb(error.__traceback__)]
    locs = [f.f_locals for f in frames if f.f_code.co_name == "apply_split_capacitive_jump"]
    assert len(locs) == 1
    loc = locs[0]
    for label, key, inc in (("ideal_increment", "jump", True),
                            ("combined", "updated", False),
                            ("rebased", "transferred", False)):
        if key in loc:
            stages.append(diagnose(label, loc[key], increment=inc))
    if not stages:
        print("RPC122_NO_STORED_TRIAL: failure occurred before a split jump was returned", flush=True)
else:
    stages.append(diagnose("returned", after))
    print("RPC122_BACKEND_METRICS " + json.dumps(jsonable(metrics)), flush=True)
assert np.array_equal(model.fixed_V, old.reference_V[model.fixed_idx])
summary = {"operation_returned": error_text is None, "error": error_text, "stages": stages,
           "capacitance_work": jsonable(solves.diagnostics())}
(out / "shutdown_summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
print("RPC122_SUMMARY " + json.dumps(summary, allow_nan=False), flush=True)
