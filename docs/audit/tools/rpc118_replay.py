"""RPC-118: replay retained active attempts, diagnose cancellation without a new cold start."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import traceback

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu

from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    newton_current_tolerance, normalized_newton_merit,
)
from mrpc_sim.storage.timing_log import simulation_code_digest

root, out = map(Path, sys.argv[1:3])
prior = Path.home() / "rpc-eqs-audit-artifacts"
a = prior / "rpc116-2026-12-15_09-02-44"
b = prior / "rpc117-2026-12-15_09-29-22"
def verify(path, expected):
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != expected:
        raise RuntimeError(f"artifact hash mismatch: {path}")
verify(a / "failed_iterate.npz", "ab58656f100b40f3f191eaecc88eee302427495a4b75f0696cc226e632ef211c")
verify(a / "frame2_self_C.npz", "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe")
verify(a / "frame2_self_G.npz", "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2")
verify(b / "metadata/execution_timing.csv", "fc59d432c5e0595a37070205f15e82948f8507f81ad77a8527bf015016463559")
verify(b / "run/region_manifest.json", "ef24854d58838a80dcac4a3608acd6a40ffb33cb336287e39bad913cdd8fe66f")
assert simulation_code_digest() == "e752562afc1ac1acf99213738bb08f0ad963c7ded1ab30a9b7658cf6177019f0"
plan = build_proposal_plan(root / "configs/specific/proposals", "disk_spacer_active_solver_assessment",
                           abstract_experiment_ids={"disk_spacers_direct"}, dimensions={"2D"})
assert len(plan.region.points) == 1
point = plan.region.points[0]
assert point.point_id == "disk_spacers_direct__p0001"
model = SlowRPCSimulation(point).model
model.apply_operations(hv_scale=1., flux_scale=1.)
assert model.N == 4680 and len(model.free_idx) == 4678
for name in ("C", "G"):
    saved = sparse.load_npz(a / f"frame2_self_{name}.npz")
    actual = getattr(model, name)
    assert saved.shape == actual.shape and (saved != actual).nnz == 0, name
with np.load(a / "failed_iterate.npz", allow_pickle=False) as saved:
    state = saved["frame0_old_state"].copy()
    assert np.array_equal(saved["frame2_self_free_idx"], model.free_idx)
    assert np.array_equal(saved["frame2_self_fixed_idx"], model.fixed_idx)
    assert np.array_equal(saved["frame2_self_fixed_V"], model.fixed_V)
assert np.array_equal(state[model.fixed_idx], model.fixed_V)
assert np.all(np.isfinite(state))

with (b / "metadata/execution_timing.csv").open(newline="") as handle:
    rows = [r for r in csv.DictReader(handle) if r["event"] == "solver_attempt"
            and float(r["simulated_time_s"]) >= 100.]
assert len(rows) == 11
assert sum(r["status"] == "accepted" for r in rows) == 9
assert sum(r["status"] == "solver_error" for r in rows) == 2

def graph(matrix, voltage):
    # Evaluate the discrete Laplacian from off-diagonal edges, not absolute
    # sparse row products. Check the original diagonal/row-sum discrepancy
    # separately; this is not an independent spatial discretization.
    coo = sparse.triu(matrix, k=1, format="coo")
    w = -coo.data.astype(np.longdouble)
    assert np.all(w >= 0)
    assert (matrix != matrix.T).nnz == 0
    d = voltage[coo.row] - voltage[coo.col]
    contribution = w * d
    bal = np.zeros(model.N, dtype=np.longdouble)
    scale = np.zeros_like(bal)
    np.add.at(bal, coo.row, contribution)
    np.add.at(bal, coo.col, -contribution)
    np.add.at(scale, coo.row, w)
    np.add.at(scale, coo.col, w)
    diagonal_error = matrix.diagonal().astype(np.longdouble) - scale
    return bal, float(np.max(np.abs(diagonal_error)))

def capture(error, label):
    inner = error.__cause__ or error
    frames = [f for f, _ in traceback.walk_tb(inner.__traceback__)
              if f.f_code.co_name == "_implicit_step"]
    assert len(frames) == 1
    loc = frames[0].f_locals
    V, Vold, F, delta, J, I, base, rhs, vf = (
        loc[k] for k in ("V", "Vold", "F", "delta", "J", "I", "base", "rhs_const", "vf")
    )
    dt = float(loc["dt"])
    free = model.free_idx
    tol = newton_current_tolerance(base, vf, rhs, I[free])
    def edge_residual(v, current):
        conduction, gd = graph(model.G, v.astype(np.longdouble))
        displacement, cd = graph(model.C, (v.astype(np.longdouble) - Vold.astype(np.longdouble)) / dt)
        return (conduction + displacement - current.astype(np.longdouble))[free], gd, cd
    edge, gd, cd = edge_residual(V, I)
    # Diagnostic alternative Newton RHS only, no state advancement.
    correction = splu(J.tocsc()).solve(-np.asarray(edge, dtype=float))
    trials = []
    for k in range(8):
        lam = 0.5**k
        trial = V.copy()
        trial[free] += lam * delta
        it = model.deposition_result(trial).current_A
        raw = base @ trial[free] - rhs - it[free]
        e, _, _ = edge_residual(trial, it)
        trials.append({"lambda": lam, "changed_nodes": int(np.count_nonzero(trial != V)),
                       "raw_inf_A": float(np.max(np.abs(raw))),
                       "normalized_merit": normalized_newton_merit(raw, tol),
                       "edge_inf_A": float(np.max(np.abs(e)))})
    result = {
        "attempt": label, "dt_s": dt, "error": str(error),
        "raw_inf_A": float(np.max(np.abs(F))),
        "normalized_merit": normalized_newton_merit(F, tol),
        "voltage_tolerance_V": float(loc["tol"]),
        "delta_inf_V": float(np.max(np.abs(delta))),
        "edge_inf_A": float(np.max(np.abs(edge))),
        "edge_vs_assembled_inf_A": float(np.max(np.abs(edge - F))),
        "edge_rhs_correction_inf_V": float(np.max(np.abs(correction))),
        "correction_difference_inf_V": float(np.max(np.abs(correction - delta))),
        "G_diagonal_edge_sum_difference_S": gd,
        "C_diagonal_edge_sum_difference_F": cd,
        "trials": trials,
    }
    np.savez_compressed(out / f"{label}.npz", V=V, Vold=Vold, F=F, delta=delta,
                        edge=edge, edge_correction=correction, row_tolerance=tol,
                        current=I, free_idx=free)
    sparse.save_npz(out / f"{label}_J.npz", J)
    print("RPC118_FAILURE " + json.dumps(result, allow_nan=False), flush=True)
    return result

failures = []
accepted = 0
for row in rows:
    dt = float(row["dt_s"])
    stage = "full"
    label = f"step{row['step_index']}_attempt{row['attempt_index']}"
    expected = json.loads(row["details_json"])["implicit_advances"]
    try:
        full = model.implicit_step_report(state, dt)
        stage = "first_half"
        mid = model.implicit_step_report(state, dt / 2)
        stage = "second_half"
        end = model.implicit_step_report(mid.potential_V, dt / 2)
    except RuntimeError as error:
        print("RPC118_REPLAY " + json.dumps({"attempt": label, "status": "solver_error",
               "stage": stage, "error": str(error)}), flush=True)
        assert row["status"] == "solver_error" and expected[-1]["stage"] == stage
        failures.append(capture(error, label))
    else:
        assert row["status"] == "accepted", f"replay status differs: {label}"
        state = end.potential_V
        accepted += 1
        print("RPC118_REPLAY " + json.dumps({"attempt": label, "status": "accepted",
               "dt_s": dt, "iterations": [int(r.diagnostics["nonlinear_iterations"])
               for r in (full, mid, end)]}), flush=True)

# Compare the actual final persisted voltage; do not infer equality from status.
final = b / "run/points/disk_spacers_direct__p0001/final_state.npz"
manifest = final.with_name("manifest.json")
# Verify retained artifact inventory, including the final payload, before use.
inventory = (b / "SHA256SUMS").read_text().splitlines()
for p in (final, manifest):
    relative = "./" + str(p.relative_to(b))
    matches = [line.split()[0] for line in inventory if line.split(maxsplit=1)[-1].strip() == relative]
    assert len(matches) == 1, relative
    verify(p, matches[0])
with np.load(final, allow_pickle=False) as saved:
    reference = saved["potential_V"]
    assert np.array_equal(saved["x_nodes_m"], model.x)
    assert np.array_equal(saved["z_nodes_m"], model.z)
summary = {"accepted": accepted, "failures": len(failures),
           "final_exact": bool(np.array_equal(state, reference)),
           "final_max_abs_difference_V": float(np.max(np.abs(state - reference)))}
(out / "replay_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print("RPC118_SUMMARY " + json.dumps(summary), flush=True)
assert accepted == 9 and len(failures) == 2 and summary["final_exact"]
