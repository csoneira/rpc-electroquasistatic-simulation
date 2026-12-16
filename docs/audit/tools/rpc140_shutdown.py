"""RPC-140: unseeded native grouped split cycle with validated experimental growth setting and retained checkpoint."""
import hashlib
import json
from pathlib import Path
import sys
import traceback
from collections import Counter
from copy import deepcopy
from unittest.mock import patch

import numpy as np
from scipy import sparse
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, SplitEQSSolver
from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
from mrpc_sim.shared.operations import OperationSchedule
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.backends.serialization import jsonable

root,out = map(Path,sys.argv[1:3])
prior = Path.home()/"rpc-eqs-audit-artifacts"
requirements = {
    "matched_growth_evidence":(prior/"rpc139-2026-12-15_15-45-23"/"shutdown_summary.json","f580e8ef658c30b49f58277d0645bb227c748623e1ee4e80e9591df2076aeccf"),
    "original_split_config":(prior/"rpc137-2026-12-15_15-25-11"/"resolved_config.json","cea5a5905271243bbe1f8b88159793573eb767d829e2bd026ef2be212b4384d2"),
    "seed_identity":(prior/"rpc125-2026-12-15_13-32-28"/"seed.npz","cd06d57ccde182b3f448374133ebbd6c92a3cac3212298da052aa843b4cde1c8"),
    "C":(prior/"rpc116-2026-12-15_09-02-44"/"frame2_self_C.npz","2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"),
    "G":(prior/"rpc116-2026-12-15_09-02-44"/"frame2_self_G.npz","4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"),
}
for path,expected in requirements.values():
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected,str(path)
print("RPC140_INPUTS "+json.dumps({k:{"path":str(v[0]),"sha256":v[1]} for k,v in requirements.items()}),flush=True)
assert simulation_code_digest()=="bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58"
plan=build_proposal_plan(root/"configs/specific/proposals","disk_spacer_active_solver_assessment",
                         abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
assert len(plan.region.points)==1
point=plan.region.points[0]
assert point.point_id=="disk_spacers_direct__p0001"
schedule=plan.operation_schedule
assert isinstance(schedule,OperationSchedule)
assert isinstance(plan.stop_policy,FixedTimeStop) and plan.stop_policy.end_time_s==11000.
assert schedule.initial_hv_scale==schedule.initial_flux_scale==0.
assert [(e.time_s,e.hv_scale,e.flux_scale) for e in schedule.events]==[
    (10.,1.,None),(100.,None,1.),(1000.,None,0.),(10000.,0.,None)]
assert schedule.equilibrium_hv_off is None and schedule.equilibrium_stop_after_hv_off is None
# Match RPC137's opt-in split and grouping settings, then change only the
# growth threshold justified by the local RPC139 experiment.
original=deepcopy(point.cfg)
settings=point.cfg["temporal2d"]["newton"]
assert settings.get("potential_representation","absolute")=="absolute"
assert settings.get("split_reference_min_conductance_S") is None
assert not settings.get("split_newton",{})
settings["potential_representation"]="split"
settings["split_reference_min_conductance_S"]=1.
restored=deepcopy(point.cfg)
for k in ("potential_representation","split_reference_min_conductance_S"):
    if k in original["temporal2d"]["newton"]:
        restored["temporal2d"]["newton"][k]=original["temporal2d"]["newton"][k]
    else:
        restored["temporal2d"]["newton"].pop(k)
assert restored==original
assert jsonable(point.cfg)==json.loads(requirements["original_split_config"][0].read_text())
evidence=json.loads(requirements["matched_growth_evidence"][0].read_text())
assert evidence["completed"] and evidence["agreement_pass"] and evidence["performance_target_pass"]
assert evidence["step_reduction_factor"]>=1.5
ctl=point.cfg["temporal2d"]["adaptive_time"]
assert ctl["grow_below_fraction"]==.001 and ctl["max_gap_field_change_fraction"]==.01
ctl["grow_below_fraction"]=.01
(out/"resolved_config.json").write_text(json.dumps(jsonable(point.cfg),indent=2,allow_nan=False)+"\n")
print("RPC140_PLAN "+json.dumps({"operations":schedule.as_dict(),
    "physical_horizon_s":11000.,"wall_budget_s":150.,
    "recording":jsonable(vars(plan.recording_policy)),
    "newton":settings,"adaptive_time":point.cfg["temporal2d"]["adaptive_time"]},
    allow_nan=False),flush=True)
sim=SlowRPCSimulation(point)
model=sim.model
assert model.N==4680 and len(model.free_idx)==4678
for name in ("C","G"):
    actual=getattr(model,name)
    saved=sparse.load_npz(requirements[name][0])
    assert actual.shape==saved.shape and (actual!=saved).nnz==0
    assert (actual!=actual.T).nnz==0
with np.load(requirements["seed_identity"][0],allow_pickle=False) as data:
    assert np.array_equal(data["x_nodes_m"],model.x)
    assert np.array_equal(data["z_nodes_m"],model.z)
    assert np.array_equal(data["free_idx"],model.free_idx)
    assert np.array_equal(data["fixed_idx"],model.fixed_idx)
assert np.array_equal(model.nominal_fixed_V,[0.,2000.])
assert model.flux_Hz_cm2==1000.
# Retain node identity only. No prior potential is read or supplied.
np.savez(out/"network_identity.npz",x_nodes_m=model.x,z_nodes_m=model.z,
         free_idx=model.free_idx,fixed_idx=model.fixed_idx)
gedges=sparse.triu(model.G,k=1,format="coo")
keep=-gedges.data>=1.
gu,gv=gedges.row[keep],gedges.col[keep]
assert len(gu)==277 and len(np.unique(np.r_[gu,gv]))==184

counts=Counter()
epochs=Counter()
attempt_status=Counter()
advance_status=Counter()
pending=[]
operation_rows=[]
captured=[]
epoch=0
last_attempt=None
max_backend_error=0.
step_original=SplitEQSSolver.step
operation_original=model.apply_operations_report

def write_pair(data,prefix,pair):
    if isinstance(pair,SplitVoltageState):
        data[prefix+"_reference_V"]=pair.reference_V
        data[prefix+"_correction_V"]=pair.correction_V

def observed_step(self,old,dt,**kwargs):
    global max_backend_error
    counts["advances"]+=1
    ident=counts["advances"]
    epochs[epoch]+=1
    pending.append(ident)
    retain=epochs[epoch]<=6
    data={}
    try:
        result=step_original(self,old,dt,**kwargs)
    except (RuntimeError,ValueError) as error:
        counts["failed_advances"]+=1
        if counts["failed_advances"]<=16:
            write_pair(data,"before",old)
            frames=[f.f_locals for f,_ in traceback.walk_tb(error.__traceback__)
                    if f.f_code.co_name=="_solve"]
            if frames:
                last=frames[-1]
                for key in ("state","old","trial"):
                    write_pair(data,key,last.get(key))
                for key in ("residual","delta","cond","disp","rhs"):
                    if isinstance(last.get(key),np.ndarray):
                        data[key]=last[key]
                dep=last.get("dep")
                if dep is not None:
                    data["deposition_current_A"]=np.asarray(dep.current_A)
                matrix=last.get("matrix")
                if sparse.issparse(matrix):
                    sparse.save_npz(out/f"advance_{ident:06d}_failed_matrix.npz",matrix)
            np.savez(out/f"advance_{ident:06d}_failed.npz",**data,
                     dt_s=dt,fixed_V=self.model.fixed_V,flux_Hz_cm2=self.model.flux_Hz_cm2)
        raise
    counts["returned_advances"]+=1
    max_backend_error=max(max_backend_error,float(result.max_normalized_current_error))
    if retain:
        write_pair(data,"before",old)
        write_pair(data,"after",result.state)
        np.savez(out/f"advance_{ident:06d}.npz",**data,dt_s=dt,
                 fixed_V=self.model.fixed_V,flux_Hz_cm2=self.model.flux_Hz_cm2,
                 deposition_current_A=result.deposition_current_A,
                 reaction_A=result.reaction_A,
                 gap_field_V_m=self.fields(result.state))
        captured.append({"id":ident,"epoch":epoch,"dt_s":dt})
    return result

def observed_operation(*,hv_scale,flux_scale,potential_V=None):
    global epoch
    counts["operation_calls"]+=1
    ident=counts["operation_calls"]
    data={"old_fixed_V":model.fixed_V.copy(),"hv_scale":hv_scale,"flux_scale":flux_scale}
    write_pair(data,"before",potential_V)
    try:
        result=operation_original(hv_scale=hv_scale,flux_scale=flux_scale,potential_V=potential_V)
    except (RuntimeError,ValueError) as error:
        counts["failed_operations"]+=1
        frames=[f.f_locals for f,_ in traceback.walk_tb(error.__traceback__)]
        for frame in frames:
            for key in ("jump","updated","transferred","recovered"):
                write_pair(data,key,frame.get(key))
        np.savez(out/f"operation_{ident:03d}_failed.npz",**data)
        raise
    write_pair(data,"after",result.state)
    np.savez(out/f"operation_{ident:03d}.npz",**data,new_fixed_V=model.fixed_V)
    epoch=ident
    return result

timing=(out/"timing.jsonl").open("w",encoding="utf-8",buffering=1)
def observe(row):
    global last_attempt
    row=dict(row)
    if row["event"]=="solver_attempt":
        row["observed_advance_ids"]=pending.copy()
        pending.clear()
        attempt_status[str(row["status"])]+=1
        for advance in row.get("details",{}).get("implicit_advances",[]):
            advance_status[str(advance["status"])]+=1
        last_attempt={"step_index":row.get("step_index"),
                      "time_s":row.get("simulated_time_s"),"dt_s":row.get("dt_s"),
                      "status":row["status"]}
    elif row["event"]=="operation_update":
        operation_rows.append(row)
        print("RPC140_OPERATION "+json.dumps(jsonable(row),allow_nan=False),flush=True)
    timing.write(json.dumps(jsonable(row),allow_nan=False)+"\n")

result=None
failure=None
try:
    with patch.object(SplitEQSSolver,"step",observed_step),patch.object(model,"apply_operations_report",observed_operation):
        result=sim.run_transient(
            stop_policy=WallClockStop(max_wall_time_s=150.,max_time_s=11000.,
                                      target_policy=plan.stop_policy),
            operation_schedule=schedule,recording_policy=plan.recording_policy,
            timing_callback=observe)
except (RuntimeError,ValueError) as error:
    traceback.print_exc()
    failure={"type":type(error).__name__,"message":str(error)}
finally:
    timing.close()

native=None
if result is not None:
    assert result.simulation_input_digest=="bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58"
    assert result.initial_state_source=="model_default"
    assert result.effective_solver_settings["potential_representation"]=="split"
    pair=SplitVoltageState(result.potential_reference_V,result.potential_correction_V)
    assert np.array_equal(pair.rounded_potential_V(),result.final_potential_V)
    assert np.array_equal(pair.reference_V[model.fixed_idx],model.fixed_V)
    assert np.all(pair.correction_V[model.fixed_idx]==0.)
    assert np.all(pair.reference_V[gu]==pair.reference_V[gv])
    np.savez(out/"final_pair.npz",reference_V=pair.reference_V,correction_V=pair.correction_V,
             rounded_V=result.final_potential_V,fixed_V=model.fixed_V,
             flux_Hz_cm2=model.flux_Hz_cm2,times_s=result.times_s,accepted_dt_s=result.accepted_dt_s,
             max_gap_field_change_fraction=result.max_gap_field_change_fraction)
    assert result.effective_solver_settings["integration"]["grow_below_fraction"]==.01
    # Save the actual controller and primitive arrays, not a reconstruction
    # from the rounded companion. This particular native recording policy has
    # no full histories, terminal history or stability-epoch history.
    if result.resume_checkpoint is not None:
        controller=jsonable(result.resume_checkpoint)
        assert controller["version"]==2
        assert controller["time_s"]==result.end_time_s
        assert controller["accepted_steps"]==result.supersteps
        assert controller["applied_operation_events"]==jsonable(result.applied_operation_events)
        assert controller["operation_hv_scale"]*model.nominal_fixed_V[1]==model.fixed_V[1]
        assert controller["operation_flux_scale"]*1000.==model.flux_Hz_cm2
        assert result.potential_history_V is None
        assert result.stability_correction_history_V is None
        assert result.terminal_reaction_history is None
        (out/"checkpoint_controller.json").write_text(json.dumps(controller,indent=2,allow_nan=False)+"\n")
        times=sorted(result.snapshots)
        snapshots=np.stack([result.snapshots[t] for t in times]) if times else np.empty((0,model.N))
        np.savez(out/"checkpoint_snapshots.npz",times_s=np.asarray(times,dtype=float),potential_V=snapshots)
        assert json.loads((out/"checkpoint_controller.json").read_text())==controller
        with np.load(out/"checkpoint_snapshots.npz",allow_pickle=False) as saved:
            assert np.array_equal(saved["times_s"],times)
            assert np.array_equal(saved["potential_V"],snapshots)
        with np.load(out/"final_pair.npz",allow_pickle=False) as saved:
            assert np.array_equal(saved["reference_V"],pair.reference_V)
            assert np.array_equal(saved["correction_V"],pair.correction_V)
            assert np.array_equal(saved["rounded_V"],result.final_potential_V)
            assert np.array_equal(saved["times_s"],result.times_s)
            assert np.array_equal(saved["accepted_dt_s"],result.accepted_dt_s)
            assert np.array_equal(saved["max_gap_field_change_fraction"],result.max_gap_field_change_fraction)
        print("RPC140_CHECKPOINT "+json.dumps({"time_s":controller["time_s"],"next_dt_s":controller["next_dt_s"],
            "version":controller["version"],"snapshots":len(times),"readback_verified":True},allow_nan=False),flush=True)
    native={"completed":bool(result.completed),"time_s":float(result.end_time_s),
            "stop_reason":result.stop_reason,"supersteps":int(result.supersteps),
            "initial_state_source":result.initial_state_source,
            "applied_events":jsonable(result.applied_operation_events),
            "effective_solver_settings":jsonable(result.effective_solver_settings),
            "resume_checkpoint_present":result.resume_checkpoint is not None,
            "audit_checkpoint_saved":result.resume_checkpoint is not None and
                (out/"checkpoint_controller.json").is_file() and (out/"checkpoint_snapshots.npz").is_file()}
summary={"native":native,"failure":failure,
         "full_cycle_completed":bool(native is not None and native["completed"]
             and native["time_s"]==11000. and len(native["applied_events"])==4
             and np.array_equal(model.fixed_V,[0.,0.]) and model.flux_Hz_cm2==0.),
         "last_attempt":last_attempt,"counts":dict(counts),
         "attempt_status":dict(attempt_status),"advance_status":dict(advance_status),
         "max_backend_normalized_current_error":max_backend_error,
         "operation_rows":jsonable(operation_rows),"captured_advances":captured,
         "final_fixed_V":model.fixed_V.tolist(),"final_flux_Hz_cm2":model.flux_Hz_cm2,
         "scope":"native cold start with experimental growth threshold .01; selected raw pairs and actual controller checkpoint retained; not full-cycle independent arithmetic or product-store certification"}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC140_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
