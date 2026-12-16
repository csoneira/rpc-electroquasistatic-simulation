"""RPC-134: matched zero-HV temporal refinement with exact dark-current checks."""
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
    SplitVoltageState, SplitEQSSolver,
)
from mrpc_sim.storage.timing_log import simulation_code_digest

root, out = map(Path, sys.argv[1:3])
prior = Path.home() / "rpc-eqs-audit-artifacts"
# Continue the exact returned pair from the successful RPC-133 final dark step.
# This is a new bounded dark relaxation/shutdown experiment, not a native
# restart or reconstruction of RPC-046.
p125 = prior / "rpc125-2026-12-15_13-32-28"
p133 = prior / "rpc133-2026-12-15_14-51-00"
p116 = prior / "rpc116-2026-12-15_09-02-44"
requirements = {
    "seed": (p125 / "seed.npz", "cd06d57ccde182b3f448374133ebbd6c92a3cac3212298da052aa843b4cde1c8"),
    "pair": (p133 / "step_011_after.npz", "f9a614a856c6895530f67010a2f1ff69a54ce2dd947344d032438166b3ee5f24"),
    "C": (p116 / "frame2_self_C.npz", "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"),
    "G": (p116 / "frame2_self_G.npz", "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"),
}
resolved = {}
for key, (path, expected) in requirements.items():
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise RuntimeError(f"artifact hash mismatch: {path}")
    resolved[key] = path
print("RPC134_INPUTS " + json.dumps({k: {"path": str(v[0]), "sha256": v[1]}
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
model.apply_operations(hv_scale=0.0, flux_scale=0.)
assert np.array_equal(model.nominal_fixed_V, [0., 2000.])
assert np.array_equal(model.fixed_V, model.nominal_fixed_V * 0.0)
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
    print("RPC134_CURRENT " + json.dumps(payload, allow_nan=False), flush=True)
    return payload

# Fixed dyadic timesteps, identical initial state and common times.
# The separate integrations are required for matched refinement, not retries.
# The time origin is local to this new passive experiment.
def exact_voltage(pair):
    return [Q(r)+Q(c) for r,c in zip(pair.reference_V,pair.correction_V)]
def energy(v):
    return sum(w*(v[i]-v[j])**2 for i,j,w in ce)/2

def energy_check(before, after, dt):
    v0,v1 = exact_voltage(before),exact_voltage(after)
    dv = [b-a for a,b in zip(v0,v1)]
    e0,e1 = energy(v0),energy(v1)
    numerical = energy(dv)
    joule = Q(dt)*sum(w*(v1[i]-v1[j])**2 for i,j,w in ge)
    defect = e1-e0+numerical+joule
    scale = abs(e1-e0)+numerical+joule
    relative = abs(defect)/scale if scale else abs(defect)
    return {"before_J":float(e0),"after_J":float(e1),
            "joule_J":float(joule),"backward_euler_dissipation_J":float(numerical),
            "balance_defect_J":float(defect),"relative_defect":float(relative),
            "pass":bool(e1<=e0 and relative<=Q(1e-6))}

seed = state
levels = [(0.125,2),(0.0625,4),(0.03125,8)]
branches = []
samples = {}
failure = None
for level,(dt,count) in enumerate(levels):
    state = seed
    solver = SplitEQSSolver(model)
    integrated = np.zeros(len(model.fixed_idx))
    records = []
    samples[level] = {}
    for k in range(1,count+1):
        label=f"step_{level:02d}_{k:03d}"
        np.savez_compressed(out/f"{label}_before.npz",reference_V=state.reference_V,
                            correction_V=state.correction_V,fixed_V=model.fixed_V)
        try:
            result = solver.step(state,dt)
        except (RuntimeError,ValueError) as error:
            traceback.print_exc()
            failure={"level":level,"step":k,"error":str(error)}
            frames=[f.f_locals for f,_ in traceback.walk_tb(error.__traceback__)
                    if f.f_code.co_name=="_solve"]
            if frames and isinstance(frames[-1].get("state"),SplitVoltageState):
                trial=frames[-1]["state"]
                np.savez_compressed(out/f"{label}_failed.npz",reference_V=trial.reference_V,
                                    correction_V=trial.correction_V)
            break
        diagnostic=current_check(label,state,result.state,dt,result)
        ec=energy_check(state,result.state,dt)
        integrated += dt*np.asarray(diagnostic["terminal_current_A"])
        state=result.state
        t=k*dt
        record={"step":k,"time_s":t,"current":diagnostic,"energy":ec,
                "integrated_terminal_charge_C":integrated.tolist()}
        records.append(record)
        print("RPC134_STEP "+json.dumps(record,allow_nan=False),flush=True)
        if not diagnostic["exact_pass"] or not ec["pass"]:
            failure={"level":level,"step":k,"error":"independent current or energy gate failed"}
            break
        if t in (0.125,0.25):
            field=np.asarray(solver.fields(state),dtype=float)
            assert field.size>0 and np.all(np.isfinite(field))
            # Signed gap-column fields, using split differences, not a
            # rounded absolute potential or a spatial convergence study.
            samples[level][t]={"field":field.copy(),"energy":ec["after_J"],
                               "charge":integrated.copy(),
                               "current":np.asarray(diagnostic["terminal_current_A"])}
            np.savez_compressed(out/f"sample_{level:02d}_{k:03d}.npz",
                time_s=t,field_V_m=field,reference_V=state.reference_V,
                correction_V=state.correction_V,energy_J=ec["after_J"],
                integrated_terminal_charge_C=integrated,
                terminal_current_A=diagnostic["terminal_current_A"])
    branches.append({"level":level,"dt_s":dt,"requested_steps":count,
                     "completed_steps":len(records),"records":records})
    if failure is not None:
        break
comparisons=[]
if failure is None:
    for t in (0.125,0.25):
        comparison={"time_s":t,"observables":{}}
        for key in ("field","energy","charge","current"):
            coarse,medium,fine=(np.asarray(samples[i][t][key]) for i in range(3))
            dcm=float(np.linalg.norm((coarse-medium).ravel()))
            dmf=float(np.linalg.norm((medium-fine).ravel()))
            scale=float(np.linalg.norm(fine.ravel()))
            relative=dmf/scale if scale>0. else None
            order=float(np.log2(dcm/dmf)) if dcm>0. and dmf>0. else None
            limit={"field":.01,"energy":.01,"charge":.02,"current":.02}[key]
            # Current is the last BE interval reaction, not an instantaneous
            # point sample. Report it but do not use it as an accuracy gate.
            gate=(relative is not None and relative<=limit and
                  order is not None and .7<=order<=1.3) if key!="current" else None
            comparison["observables"][key]={"coarse_medium_L2":dcm,"medium_fine_L2":dmf,
                "fine_L2":scale,"relative_medium_fine":relative,"observed_order":order,
                "relative_limit":limit if key!="current" else None,"pass":gate}
        comparisons.append(comparison)
        print("RPC134_COMPARISON "+json.dumps(comparison,allow_nan=False),flush=True)
completed=failure is None and len(branches)==3 and len(comparisons)==2
accuracy_pass=completed and all(c["observables"][key]["pass"]
                               for c in comparisons for key in ("field","energy","charge"))
summary={"completed":completed,"accuracy_pass":accuracy_pass,"failure":failure,
         "branches":branches,"comparisons":comparisons,
         "scope":"new 0.25 s passive zero-HV fixed-step refinement; not native-cycle convergence"}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC134_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
