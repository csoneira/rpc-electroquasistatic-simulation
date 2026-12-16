"""RPC-139: matched native controller growth-only comparison."""
import hashlib
import json
from pathlib import Path
from fractions import Fraction
from collections import Counter
from copy import deepcopy
from unittest.mock import patch
from time import perf_counter
import sys
import traceback
import numpy as np
from scipy import sparse
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, SplitEQSSolver
from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
from mrpc_sim.shared.operations import OperationSchedule
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.backends.serialization import jsonable

root,out=map(Path,sys.argv[1:3])
prior=Path.home()/"rpc-eqs-audit-artifacts"
art=prior/"rpc137-2026-12-15_15-25-11"
expected={
    "shutdown_summary.json":"162212de8d8832b0fb8f2dbba44826573c81334af22ffc137333101c41dcde3c",
    "network_identity.npz":"0684cfbbfa06d6f3a1d44f49ba6555585e2394042446ccbc6c0f4a342c5c8a63",
    "final_pair.npz":"2868bf56b845b5914bb2d191e1884269b8c63350f52b726b74667601a1cc3da4",
    "resolved_config.json":"cea5a5905271243bbe1f8b88159793573eb767d829e2bd026ef2be212b4384d2",
}
matrix_paths={
    "C":(prior/"rpc116-2026-12-15_09-02-44"/"frame2_self_C.npz","2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"),
    "G":(prior/"rpc116-2026-12-15_09-02-44"/"frame2_self_G.npz","4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"),
}
for name,digest in expected.items():
    assert hashlib.sha256((art/name).read_bytes()).hexdigest()==digest,name
for path,digest in matrix_paths.values():
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest,str(path)
assert simulation_code_digest()=="bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58"
previous=json.loads((art/"shutdown_summary.json").read_text())
assert previous["native"]["time_s"]==12.757999999999916 and previous["failure"] is None
with np.load(art/"network_identity.npz",allow_pickle=False) as d:
    identity={k:d[k].copy() for k in d.files}
free,fixed=identity["free_idx"],identity["fixed_idx"]
n=4680
assert len(free)==4678 and len(fixed)==2
assert np.array_equal(np.sort(np.r_[free,fixed]),np.arange(n))
Q=lambda x:Fraction.from_float(float(x))
def edge_list(name):
    matrix=sparse.load_npz(matrix_paths[name][0])
    assert matrix.shape==(n,n) and (matrix!=matrix.T).nnz==0
    e=sparse.triu(matrix,k=1,format="coo")
    assert np.all(np.isfinite(e.data)) and np.all(e.data<=0)
    return [(int(i),int(j),Q(-w)) for i,j,w in zip(e.row,e.col,e.data) if w<0]
ce,ge=edge_list("C"),edge_list("G")
grouped=[(i,j) for i,j,w in ge if w>=1]
assert len(grouped)==277 and len({x for edge in grouped for x in edge})==184
def pair(data,prefix):
    r,c=data[prefix+"_reference_V"],data[prefix+"_correction_V"]
    assert r.shape==c.shape==(n,) and np.all(np.isfinite(r)) and np.all(np.isfinite(c))
    return r,c
def values(p):
    return [Q(r)+Q(c) for r,c in zip(*p)]
def accum(balance,scale,edges,v):
    for i,j,w in edges:
        z=w*(v[i]-v[j])
        balance[i]+=z
        balance[j]-=z
        scale[i]+=abs(z)
        scale[j]+=abs(z)
def cert(balance,scale,atol,rtol):
    limits=[Q(atol)+Q(rtol)*s for s in scale]
    ratios=[abs(balance[i])/limits[i] for i in free]
    k=max(range(len(free)),key=lambda k:ratios[k])
    i=int(free[k])
    terminal=sum(balance[i] for i in fixed)
    term_ratio=abs(terminal)/(Q(atol)+Q(rtol)*sum(scale[i] for i in fixed))
    return {"free_pass":all(r<=1 for r in ratios),"failed_rows":sum(r>1 for r in ratios),
            "worst_node":i,"max_free_ratio":float(ratios[k]),"worst_residual":float(balance[i]),
            "worst_limit":float(limits[i]),"terminal_ratio":float(term_ratio),
            "terminal_pass":term_ratio<=1,
            "terminal_values":[float(balance[i]) for i in fixed],
            "terminal_net":float(terminal)}
def flat(p):
    return all(p[0][i]==p[0][j] for i,j in grouped)
def energy(v):
    return sum(w*(v[i]-v[j])**2 for i,j,w in ce)/2


with np.load(art/"final_pair.npz",allow_pickle=False) as d:
    seed=SplitVoltageState(d["reference_V"],d["correction_V"])
    assert np.array_equal(seed.rounded_potential_V(),d["rounded_V"])
    assert np.array_equal(d["fixed_V"],[0.,2000.]) and float(d["flux_Hz_cm2"])==0.
    assert np.array_equal(seed.reference_V[fixed],d["fixed_V"])
    assert np.all(seed.correction_V[fixed]==0.) and flat((seed.reference_V,seed.correction_V))
    assert float(d["times_s"][-1])==previous["native"]["time_s"]
original_config=json.loads((art/"resolved_config.json").read_text())
np.savez(out/"initial_pair.npz",reference_V=seed.reference_V,correction_V=seed.correction_V,
         fixed_V=seed.reference_V[fixed])
schedule=OperationSchedule(events=(),initial_hv_scale=1.,initial_flux_scale=0.)
recording=RecordingPolicy.final_only(snapshot_times_s=(.25,.5))
step_original=SplitEQSSolver.step
branches=[]
samples={}
failure=None
for name,growth in (("baseline",.001),("growth",.01)):
    plan=build_proposal_plan(root/"configs/specific/proposals","disk_spacer_active_solver_assessment",
                            abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
    assert len(plan.region.points)==1
    point=plan.region.points[0]
    assert point.point_id=="disk_spacers_direct__p0001"
    settings=point.cfg["temporal2d"]["newton"]
    settings["potential_representation"]="split"
    settings["split_reference_min_conductance_S"]=1.
    assert jsonable(point.cfg)==original_config
    ctl=point.cfg["temporal2d"]["adaptive_time"]
    assert ctl["grow_below_fraction"]==.001 and ctl["max_gap_field_change_fraction"]==.01
    ctl["grow_below_fraction"]=growth
    sim=SlowRPCSimulation(point)
    model=sim.model
    assert model.N==n and np.array_equal(model.free_idx,free) and np.array_equal(model.fixed_idx,fixed)
    assert np.array_equal(model.x,identity["x_nodes_m"]) and np.array_equal(model.z,identity["z_nodes_m"])
    for key in ("C","G"):
        assert (getattr(model,key)!=sparse.load_npz(matrix_paths[key][0])).nnz==0
    pending=[]
    selected={}
    branch_samples={}
    statuses=Counter()
    dts=Counter()
    integrated=np.zeros(len(fixed),dtype=np.longdouble)
    accepted=0
    max_error=0.
    max_temporal=0.
    max_field=0.
    advance_count=0
    last_attempt=None
    def step(self,old,dt,**kwargs):
        global advance_count,max_error
        advance_count+=1
        result=step_original(self,old,dt,**kwargs)
        assert np.all(result.deposition_current_A==0.)
        assert np.array_equal(old.reference_V,result.state.reference_V)
        pending.append((old,result,dt))
        max_error=max(max_error,float(result.max_normalized_current_error))
        return result
    timing=(out/f"{name}_timing.jsonl").open("w",encoding="utf-8",buffering=1)
    def observe(row):
        global accepted,max_temporal,max_field,last_attempt
        timing.write(json.dumps(jsonable(row),allow_nan=False)+"\n")
        if row["event"]!="solver_attempt":
            return
        statuses[str(row["status"])]+=1
        last_attempt={"time_s":row["simulated_time_s"],"dt_s":row["dt_s"],"status":row["status"]}
        if row["status"]=="accepted":
            assert len(pending)==3
            dt=float(row["dt_s"])
            assert pending[0][2]==dt and pending[1][2]==pending[2][2]==dt/2
            assert np.array_equal(pending[0][0].correction_V,pending[1][0].correction_V)
            assert np.array_equal(pending[1][1].state.correction_V,pending[2][0].correction_V)
            accepted+=1
            dts[dt]+=1
            max_temporal=max(max_temporal,float(row["details"]["normalized_temporal_error"]))
            max_field=max(max_field,float(row["details"]["relative_field_change"]))
            for before,report,h in pending[1:]:
                integrated[:]+=np.longdouble(h)*report.reaction_A[fixed].astype(np.longdouble)
            t=float(row["simulated_time_s"])+dt
            sample_time=next((x for x in (.25,.5) if abs(t-x)<1e-12),None)
            if accepted==1:
                selected["first"]=tuple(pending)
            if sample_time is not None:
                selected[f"t{sample_time}"]=tuple(pending)
                s=pending[-1][1].state
                branch_samples[sample_time]=(s,integrated.copy())
        pending.clear()
    result=None
    started=perf_counter()
    try:
        with patch.object(SplitEQSSolver,"step",step):
            result=sim.run_transient(
                stop_policy=WallClockStop(max_wall_time_s=45.,max_time_s=.5,target_policy=FixedTimeStop(.5)),
                operation_schedule=schedule,recording_policy=recording,
                initial_potential_V=seed,initial_state_source="rpc137_retained_pair",
                timing_callback=observe)
    except (RuntimeError,ValueError) as error:
        traceback.print_exc()
        failure={"branch":name,"error":str(error)}
        frames=[f.f_locals for f,_ in traceback.walk_tb(error.__traceback__) if f.f_code.co_name=="_solve"]
        if frames:
            data={}
            for key in ("old","state","trial"):
                p=frames[-1].get(key)
                if isinstance(p,SplitVoltageState):
                    data[key+"_reference_V"]=p.reference_V
                    data[key+"_correction_V"]=p.correction_V
            for key in ("residual","delta","rhs"):
                if isinstance(frames[-1].get(key),np.ndarray):
                    data[key]=frames[-1][key]
            np.savez(out/f"{name}_failed.npz",**data)
    finally:
        wall=perf_counter()-started
        timing.close()
    info={"branch":name,"growth_threshold":growth,"wall_s":wall,"accepted":accepted,
          "advance_count":advance_count,"statuses":dict(statuses),"dt_histogram":dict(sorted(dts.items())),
          "max_backend_error":max_error,"max_temporal_error":max_temporal,
          "max_relative_field_change":max_field,"last_attempt":last_attempt,
          "completed":bool(result is not None and result.completed),"time_s":None if result is None else float(result.end_time_s),
          "stop_reason":None if result is None else result.stop_reason}
    if result is not None:
        effective=result.effective_solver_settings["integration"]
        reference=previous["native"]["effective_solver_settings"]["integration"]
        assert effective=={**reference,"grow_below_fraction":growth}
        assert result.effective_solver_settings["split_newton"]==previous["native"]["effective_solver_settings"]["split_newton"]
        assert result.supersteps==accepted and result.initial_state_source=="rpc137_retained_pair"
        p=SplitVoltageState(result.potential_reference_V,result.potential_correction_V)
        assert np.array_equal(p.rounded_potential_V(),result.final_potential_V)
        np.savez(out/f"{name}_final.npz",reference_V=p.reference_V,correction_V=p.correction_V,
                 times_s=result.times_s,accepted_dt_s=result.accepted_dt_s)
        if result.completed:
            assert result.end_time_s==.5 and set(branch_samples)=={.25,.5}
            assert np.array_equal(p.reference_V,branch_samples[.5][0].reference_V)
            assert np.array_equal(p.correction_V,branch_samples[.5][0].correction_V)
    checks=[]
    for label,triplet in selected.items():
        for stage,(before,report,h) in zip(("full","first_half","second_half"),triplet):
            after=report.state
            a,b=(before.reference_V,before.correction_V),(after.reference_V,after.correction_V)
            assert flat(a) and flat(b) and np.array_equal(a[0],b[0])
            assert np.array_equal(b[0][fixed],[0.,2000.]) and np.all(b[1][fixed]==0.)
            v0,v1=values(a),values(b)
            dv=[y-x for x,y in zip(v0,v1)]
            balance,scale=[Fraction(0)]*n,[Fraction(0)]*n
            accum(balance,scale,ge,v1)
            accum(balance,scale,ce,[x/Q(h) for x in dv])
            check=cert(balance,scale,1e-18,1e-8)
            e0,e1=energy(v0),energy(v1)
            numerical=energy(dv)
            joule=Q(h)*sum(w*(v1[i]-v1[j])**2 for i,j,w in ge)
            work=Q(h)*sum(v1[i]*balance[i] for i in fixed)
            defect=e1-e0+numerical+joule-work
            denom=abs(e1-e0)+numerical+joule+abs(work)
            rel=abs(defect)/denom if denom else abs(defect)
            check.update(label=label,stage=stage,dt_s=h,energy_relative_defect=float(rel),energy_pass=rel<=Q(1e-6))
            checks.append(check)
            np.savez(out/f"{name}_{label}_{stage}.npz",before_reference_V=a[0],before_correction_V=a[1],
                     after_reference_V=b[0],after_correction_V=b[1],dt_s=h,
                     reaction_A=report.reaction_A)
    info["sample_checks"]=checks
    info["sample_pass"]=bool(checks and all(c["free_pass"] and c["terminal_pass"] and c["energy_pass"] for c in checks))
    observer=SplitEQSSolver(model)
    samples[name]={}
    for t,(state,charge) in branch_samples.items():
        field=observer.fields(state)
        e=float(energy(values((state.reference_V,state.correction_V))))
        samples[name][t]={"field":field,"energy":e,"charge":np.asarray(charge,dtype=float)}
        np.savez(out/f"{name}_sample_{t}.npz",reference_V=state.reference_V,correction_V=state.correction_V,
                 field_V_m=field,energy_J=e,integrated_terminal_charge_C=charge)
    branches.append(info)
    print("RPC139_BRANCH "+json.dumps(info,allow_nan=False),flush=True)
    if failure is not None or not info["completed"] or not info["sample_pass"]:
        break
comparisons=[]
if len(branches)==2 and all(b["completed"] and b["sample_pass"] for b in branches):
    for t in (.25,.5):
        row={"time_s":t,"observables":{}}
        for key,limit in (("field",.01),("energy",.01),("charge",.02)):
            a,b=(np.asarray(samples[name][t][key]) for name in ("baseline","growth"))
            den=float(np.linalg.norm(a.ravel()))
            error=float(np.linalg.norm((b-a).ravel()))/den if den else None
            row["observables"][key]={"relative_difference":error,"limit":limit,
                                     "pass":error is not None and error<=limit}
        comparisons.append(row)
        print("RPC139_COMPARISON "+json.dumps(row,allow_nan=False),flush=True)
completed=len(comparisons)==2
agreement_pass=completed and all(v["pass"] for row in comparisons for v in row["observables"].values())
step_reduction=(branches[0]["accepted"]/branches[1]["accepted"] if completed else None)
summary={"completed":completed,"agreement_pass":agreement_pass,"failure":failure,
         "step_reduction_factor":step_reduction,
         "performance_target_pass":bool(completed and step_reduction>=1.5),
         "branches":branches,"comparisons":comparisons,
         "scope":"matched local native charging comparison; baseline agreement, not absolute accuracy or native resume"}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC139_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
