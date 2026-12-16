"""RPC-136: controlled irradiation onset, independent discrete current reconstruction."""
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
    SplitVoltageState, SplitEQSSolver, equipotential_reference_state,
)
from mrpc_sim.storage.timing_log import simulation_code_digest

root, out = map(Path, sys.argv[1:3])
prior = Path.home() / "rpc-eqs-audit-artifacts"
# The unscaled ordinary pre-irradiation vector retained by RPC125 is a
# controlled initial condition, not a split cold-start trajectory.
p125 = prior / "rpc125-2026-12-15_13-32-28"
p116 = prior / "rpc116-2026-12-15_09-02-44"
requirements = {
    "seed": (p125 / "seed.npz", "cd06d57ccde182b3f448374133ebbd6c92a3cac3212298da052aa843b4cde1c8"),
    "source": (p116 / "failed_iterate.npz", "ab58656f100b40f3f191eaecc88eee302427495a4b75f0696cc226e632ef211c"),
    "C": (p116 / "frame2_self_C.npz", "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"),
    "G": (p116 / "frame2_self_G.npz", "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"),
}
resolved = {}
for key, (path, expected) in requirements.items():
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise RuntimeError(f"artifact hash mismatch: {path}")
    resolved[key] = path
print("RPC136_INPUTS " + json.dumps({k: {"path": str(v[0]), "sha256": v[1]}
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
model.apply_operations(hv_scale=1., flux_scale=0.)
assert np.array_equal(model.nominal_fixed_V, [0.,2000.])
assert np.array_equal(model.fixed_V, model.nominal_fixed_V)
with np.load(resolved["source"], allow_pickle=False) as saved:
    raw = saved["frame0_old_state"].copy()
    assert np.array_equal(saved["frame2_self_free_idx"], model.free_idx)
    assert np.array_equal(saved["frame2_self_fixed_idx"], model.fixed_idx)
    assert np.array_equal(saved["frame2_self_fixed_V"], model.fixed_V)
with np.load(resolved["seed"], allow_pickle=False) as saved:
    assert np.array_equal(saved["source_potential_V"], raw)
    assert np.array_equal(saved["x_nodes_m"], model.x)
    assert np.array_equal(saved["z_nodes_m"], model.z)
    assert np.array_equal(saved["free_idx"], model.free_idx)
    assert np.array_equal(saved["fixed_idx"], model.fixed_idx)
assert raw.shape == (model.N,) and np.all(np.isfinite(raw))
assert np.array_equal(raw[model.fixed_idx], model.fixed_V)
state = equipotential_reference_state(model, raw, 1.)
assert np.array_equal(state.rounded_potential_V(), raw)
assert np.array_equal(state.reference_V[model.fixed_idx], model.fixed_V)
assert np.all(state.correction_V[model.fixed_idx] == 0.)
assert not np.any(model.local_flux_Hz_cm2)
gedges = sparse.triu(model.G, k=1, format="coo")
selected = -gedges.data >= 1.
gu, gv = gedges.row[selected], gedges.col[selected]
assert len(gu) == 277 and len(np.unique(np.r_[gu, gv])) == 184
assert np.all(state.reference_V[gu] == state.reference_V[gv])
# Flux onset at unchanged HV: this setpoint update must not change the pair.
model.apply_operations(hv_scale=1., flux_scale=1.)
assert np.array_equal(state.reference_V[model.fixed_idx], model.fixed_V)
assert model.flux_Hz_cm2 == 1000.
assert np.all(np.isfinite(model.local_flux_Hz_cm2))
assert np.max(model.local_flux_Hz_cm2) > 0.
np.savez_compressed(out / "initial_pair.npz", reference_V=state.reference_V,
                    correction_V=state.correction_V, fixed_V=model.fixed_V,
                    local_flux_Hz_cm2=model.local_flux_Hz_cm2)
edges = sparse.triu(model.C, k=1, format="coo")
keep = edges.data < 0.
assert np.all(edges.data <= 0.) and np.all(np.isfinite(edges.data))
u, v, weights = edges.row[keep], edges.col[keep], -edges.data[keep]
free = model.free_idx
def Q(x):
    return Fraction.from_float(float(x))

# Exact rational reconstruction of active backward-Euler current:
# every discrete edge contributes opposite currents to its two endpoints.
# Same spatial network, independent arithmetic, not continuum validation.
assert np.all(gedges.data <= 0.) and np.all(np.isfinite(gedges.data))
gkeep = gedges.data < 0.
ge = [(int(i), int(j), Q(w)) for i, j, w in zip(
    gedges.row[gkeep], gedges.col[gkeep], -gedges.data[gkeep])]
ce = [(int(i), int(j), Q(w)) for i, j, w in zip(u, v, weights)]
def current_check(label, before, after, dt, result):
    assert np.array_equal(before.reference_V, after.reference_V)
    assert np.array_equal(after.reference_V[model.fixed_idx],model.fixed_V)
    assert np.all(after.correction_V[model.fixed_idx] == 0.)
    field = solver.fields(after)
    source = np.asarray(model.deposition_from_gap_fields(field).current_A)
    assert source.dtype == np.float64 and source.shape == (model.N,)
    assert np.all(np.isfinite(source))
    assert np.array_equal(source,result.deposition_current_A)
    assert np.any(source != 0.)
    exact_source = [Q(x) for x in source]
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
    # Exact edge currents minus the freshly re-evaluated configured
    # deposition vector. This checks balance, not microscopic closure.
    for i, current in enumerate(exact_source):
        balance[i] -= current
        scale[i] += abs(current)
    atol, rtol = Q(1e-18), Q(1e-8)
    ratios = [abs(balance[i])/(atol+rtol*scale[i]) for i in free]
    k = max(range(len(free)), key=lambda k: ratios[k])
    worst = int(free[k])
    terminal = sum(balance[i] for i in model.fixed_idx)
    terminal_ratio = abs(terminal)/(atol+rtol*sum(scale[i] for i in model.fixed_idx))
    exact_pass = max(ratios[k], terminal_ratio) <= 1
    assert sum(balance) == -sum(exact_source)
    payload = {"step": label, "dt_s": dt, "exact_pass": bool(exact_pass),
               "worst_node": worst, "max_free_normalized_error": float(ratios[k]),
               "worst_free_residual_A": float(balance[worst]),
               "worst_free_limit_A": float(atol+rtol*scale[worst]),
               "terminal_normalized_error": float(terminal_ratio),
               "terminal_current_A": [float(balance[i]) for i in model.fixed_idx],
               "terminal_net_A": float(terminal),
               "backend_normalized_error": result.max_normalized_current_error,
               "backend_free_residual_inf_A": result.free_residual_inf_A,
               "iterations": result.iterations,
               "source_net_A":float(sum(exact_source)),
               "source_abs_sum_A":float(sum(map(abs,exact_source))),
               "source_max_abs_A":float(np.max(np.abs(source))),
               "source_nonzero_nodes":int(np.count_nonzero(source)),
               "gap_field_min_V_m":float(np.min(field)),
               "gap_field_max_V_m":float(np.max(field))}
    np.savez_compressed(out / f"{label}_after.npz", reference_V=after.reference_V,
                        correction_V=after.correction_V,
                        exact_balance_A=np.asarray([float(x) for x in balance]),
                        exact_limit_A=np.asarray([float(atol+rtol*x) for x in scale]),
                        backend_reaction_A=result.reaction_A, deposition_current_A=source,
                        gap_field_V_m=field)
    print("RPC136_CURRENT " + json.dumps(payload, allow_nan=False), flush=True)
    return payload

solver = SplitEQSSolver(model)
# Three predetermined short advances, including the historical 1 ms
# failing half-step size. Not a replay of the native adaptive driver.
initial_source = np.asarray(model.deposition_from_gap_fields(solver.fields(state)).current_A)
assert np.any(initial_source != 0.) and np.all(np.isfinite(initial_source))
print("RPC136_ONSET "+json.dumps({"fixed_V":model.fixed_V.tolist(),
      "flux_Hz_cm2":model.flux_Hz_cm2,"source_abs_sum_A":float(np.sum(np.abs(initial_source)))},
      allow_nan=False),flush=True)
records=[]
failure=None
elapsed=0.
for k,dt in enumerate((0.001,0.001,0.002),start=1):
    label=f"step_00_{k:03d}"
    np.savez_compressed(out/f"{label}_before.npz",reference_V=state.reference_V,
                        correction_V=state.correction_V,fixed_V=model.fixed_V)
    try:
        result=solver.step(state,dt)
    except (RuntimeError,ValueError) as error:
        traceback.print_exc()
        failure={"step":k,"dt_s":dt,"error":str(error)}
        frames=[f.f_locals for f,_ in traceback.walk_tb(error.__traceback__)
                if f.f_code.co_name=="_solve"]
        if frames:
            last=frames[-1]
            data={}
            for key in ("state","old","trial"):
                pair=last.get(key)
                if isinstance(pair,SplitVoltageState):
                    data[key+"_reference_V"]=pair.reference_V
                    data[key+"_correction_V"]=pair.correction_V
            for key in ("residual","delta","cond","disp","rhs"):
                if isinstance(last.get(key),np.ndarray):
                    data[key]=last[key]
            dep=last.get("dep")
            if dep is not None:
                data["deposition_current_A"]=np.asarray(dep.current_A)
            for key in ("iteration","k","error","merit","trial_merit"):
                if isinstance(last.get(key),(int,float,np.number)):
                    data[key]=last[key]
            matrix=last.get("matrix")
            if sparse.issparse(matrix):
                sparse.save_npz(out/f"{label}_failed_matrix.npz",matrix)
            np.savez_compressed(out/f"{label}_failed.npz",**data)
            failure["captured_keys"]=sorted(data)
        break
    diagnostic=current_check(label,state,result.state,dt,result)
    records.append(diagnostic)
    if not diagnostic["exact_pass"]:
        failure={"step":k,"dt_s":dt,"error":"independent active current certificate failed"}
        break
    state=result.state
    elapsed+=dt
summary={"completed":failure is None and len(records)==3,"failure":failure,
         "certified_elapsed_s":elapsed,"records":records,
         "scope":"controlled active split onset from retained ordinary 100s seed; not native cold start"}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC136_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
