"""RPC-142: instrumented native baseline acquisition for matched temporal refinement."""
import hashlib
import json
from pathlib import Path
import sys
import traceback
import shutil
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
baseline=prior/"rpc140-2026-12-15_15-50-04"
baseline_hashes={
  "advance_000001.npz": "1c466842d0e19c9bbc1907a4f9b62e0672854f43884a8103fd4ccd7888012f82",
  "advance_000002.npz": "8fb82dd3081812657fd2eb941d21e67b4105b52f6e7689667985104c467f2b5b",
  "advance_000003.npz": "8fb82dd3081812657fd2eb941d21e67b4105b52f6e7689667985104c467f2b5b",
  "advance_000004.npz": "acd5f6d52c801a7808ff1b5e2a6a3fa13a4671ecd770e2a51a8e26ec1f82850f",
  "advance_000005.npz": "f12d8a82410bad58506da9019013629aeabfb0b2fa34f3b188a198954d8865db",
  "advance_000006.npz": "e59f7457830d582e799c14a95d3fc96c3f02717651dd9e727ec7e8e2aa662ce1",
  "advance_000040.npz": "61eb4c276cd80e9f204adf59b0283567112431e418d00b8cdfed4bc80fad64fd",
  "advance_000041.npz": "f0781593f59295a972c4b8f20f6df59687319284193b97e3ea40085e01dd0ab3",
  "advance_000042.npz": "70b6943cdc392671744b49201989d43516dac63315e19c999373c39763ae69ef",
  "advance_000043.npz": "271d3967d5d81ea34d59dd6e97daba42ea9416f7a97cece821889090068f74c3",
  "advance_000044.npz": "8c9309ca87b59612291d56493a1c85b543ac5adeec1efa8d78a5d37a1c50109d",
  "advance_000045.npz": "84e226ec78a376729dbd68ef0697237a25c04525c37bfb00bda86fc6d151bc97",
  "advance_000535.npz": "d6c34f34d2a8eaa2cd6f0adda91c317ebdc7bd3a9b9d8908c42f8ff96f319e86",
  "advance_000536.npz": "b4f7dc22249494fe9bad8ed19a53248aca03669871be4e3222bea91f83a249f5",
  "advance_000537.npz": "df7e86e9f27b3b54529eec234620c3a9d0ef640aae1a320d544fb6d506a5fe47",
  "advance_000538.npz": "44ac7c16ada0ab9669f6b79dd5f0f4d5833b248de8a15451b7994c2c90bc60b4",
  "advance_000539.npz": "d13331d88c929784b824736c80e432f5e1692827e6b84ae393d710db2e25a0ed",
  "advance_000540.npz": "d9ab89815e9cee9c0a2ce1e337ed0f0d34f5f10f8dd5f9452046ffc91ad4acf4",
  "advance_000619.npz": "dc2085292b326fc533af8142180c7b43ee6899e66ff39a272f4d3071495b4eee",
  "advance_000620.npz": "a4e6df522a6f962bf19fe7c4f875858a06d45420bbff208dfd1d768e2ef8718b",
  "advance_000621.npz": "3a43799d61b4af174eb6b360514c04384cd59bf5f4253846dc581e25ddaa972d",
  "advance_000622.npz": "3c456745ddbf07498aef6ca0df4670e245521af3d480bfecab75fd1488eaf024",
  "advance_000623.npz": "3bcbef872a002f7948ddf0d2b9135b461cdce82f634c4dbe5a133751a6748ff2",
  "advance_000624.npz": "ddae0aa0c9279f28d098cd56d36bce60de879b81b3dc25dd3292b465c5148fe7",
  "advance_000745.npz": "b66991d464e0adf4cb3db59c9cfb310e639cbd62e8556a09c29840a2525cd3c6",
  "advance_000746.npz": "5471162e56796546836134d2ec29bd6e28b553bb5e416f9cf4b9620cb7dad0af",
  "advance_000747.npz": "bc51f4672f49af79c443eea1b5d6410b23cb6f7f7b69b3b5b94f485e84559837",
  "advance_000748.npz": "792d2dac8e9957c69a8c6e22278a15ce27b65acebc3da48fd3475819ea82c348",
  "advance_000749.npz": "d4d5444adedda1bde128c2b00347616e68ef66cccba7d7dd653529c972454ce7",
  "advance_000750.npz": "9a479dfe657d6037762d1638eaa1f82c5711bcb932d2d4b492b438d72b8e8a87",
  "final_pair.npz": "cb19c6bee57562d7aa592e91c76d64bd700a2af30609b88d84e68d54b98c93d1",
  "network_identity.npz": "0684cfbbfa06d6f3a1d44f49ba6555585e2394042446ccbc6c0f4a342c5c8a63",
  "operation_001.npz": "e48ed1e9369d2fc7e48b66d2c9e08ac753babaf9b2a6cc1050fef6be6be2052e",
  "operation_002.npz": "46aadf528269c46c989396e1c532a218727a6f474a9d300281a774443d8a2035",
  "operation_003.npz": "4a795c9bf45f9fc7d8243470664d95962773e0ca70895e885f7ef77c0b0af5ce",
  "operation_004.npz": "a827d6b0ab6802f00c1f14053be38920aca5f6dc60bfabcfac93ad562ab5129d",
  "operation_005.npz": "9c432da0e8ac1841a91b3de39a5f7c571374866b122a09ca9be40d2cf35a434a",
  "resolved_config.json": "682ac52c9d41ff05faa09b8da678e00cd8403e9deb617df60832de97d81e1279",
  "shutdown_summary.json": "1ea6bb5bafecb4e00eb7b561e97201c0e1c6a1526e49f18859aa926def4cee61",
  "timing.jsonl": "cb1ceba4d55e4bdb805d8a28be91c2feec63b3523e8b1b9875ed8b299620925d"
}
for name,expected in baseline_hashes.items():
    assert hashlib.sha256((baseline/name).read_bytes()).hexdigest()==expected,name
old_summary=json.loads((baseline/"shutdown_summary.json").read_text())
assert old_summary["full_cycle_completed"] and old_summary["native"]["supersteps"]==414
assert shutil.disk_usage(out).free>=1024**3, "need 1 GiB free for raw trajectory evidence"
requirements = {
    "certified_samples":(prior/"rpc141-2026-12-15_15-58-11"/"shutdown_summary.json","d46e8b36fb9db41e8ce328b97eb960070c503ba50a532a8df2e8b0875dac816a"),
    "matched_growth_evidence":(prior/"rpc139-2026-12-15_15-45-23"/"shutdown_summary.json","f580e8ef658c30b49f58277d0645bb227c748623e1ee4e80e9591df2076aeccf"),
    "original_split_config":(prior/"rpc137-2026-12-15_15-25-11"/"resolved_config.json","cea5a5905271243bbe1f8b88159793573eb767d829e2bd026ef2be212b4384d2"),
    "seed_identity":(prior/"rpc125-2026-12-15_13-32-28"/"seed.npz","cd06d57ccde182b3f448374133ebbd6c92a3cac3212298da052aa843b4cde1c8"),
    "C":(prior/"rpc116-2026-12-15_09-02-44"/"frame2_self_C.npz","2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"),
    "G":(prior/"rpc116-2026-12-15_09-02-44"/"frame2_self_G.npz","4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"),
}
for path,expected in requirements.values():
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected,str(path)
print("RPC142_INPUTS "+json.dumps({k:{"path":str(v[0]),"sha256":v[1]} for k,v in requirements.items()}),flush=True)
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
assert jsonable(point.cfg)==json.loads((baseline/"resolved_config.json").read_text())
assert json.loads(requirements["certified_samples"][0].read_text())["all_sample_certificates_pass"]
(out/"resolved_config.json").write_text(json.dumps(jsonable(point.cfg),indent=2,allow_nan=False)+"\n")
print("RPC142_PLAN "+json.dumps({"operations":schedule.as_dict(),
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
c_edges=sparse.triu(model.C,k=1,format="coo")
ci,cj=c_edges.row,c_edges.col
cw=-c_edges.data.astype(np.longdouble)
fixed=model.fixed_idx
finite_charge=np.zeros(len(fixed),dtype=np.longdouble)
phase_charge=np.zeros_like(finite_charge)
impulse_charge=np.zeros_like(finite_charge)
returned=[]
common_times=tuple(float(t) for t in plan.recording_policy.snapshot_times_s)
event_times=(10.,100.,1000.,10000.)
sample_labels=[]

def sample(t,side,state):
    label=f"sample_{int(t):05d}_{side}"
    assert label not in sample_labels
    assert isinstance(state,SplitVoltageState)
    r,c=state.reference_V,state.correction_V
    assert np.array_equal(r[fixed],model.fixed_V) and np.all(c[fixed]==0.)
    assert np.all(r[gu]==r[gv])
    drops=state.difference(ci,cj)
    energy=np.sum(cw*drops*drops,dtype=np.longdouble)/2
    fields=SplitEQSSolver(model).fields(state)
    np.savez(out/f"{label}.npz",time_s=t,reference_V=r,correction_V=c,
             field_V_m=fields,energy_J=energy,fixed_V=model.fixed_V,
             flux_Hz_cm2=model.flux_Hz_cm2,finite_terminal_charge_C=finite_charge,
             phase_terminal_charge_C=phase_charge,impulse_terminal_charge_C=impulse_charge)
    sample_labels.append(label)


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
    retain=True
    if ident==1:
        sample(0.,"at",old)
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
    returned.append((old,result,dt))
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
    if ident>1:
        assert isinstance(potential_V,SplitVoltageState) and isinstance(result.state,SplitVoltageState)
        dr=result.state.reference_V.astype(np.longdouble)-potential_V.reference_V
        dc=result.state.correction_V.astype(np.longdouble)-potential_V.correction_V
        edge_charge=cw*((dr[ci]-dr[cj])+(dc[ci]-dc[cj]))
        for j,k in enumerate(fixed):
            impulse_charge[j]+=np.sum(edge_charge[ci==k],dtype=np.longdouble)-np.sum(edge_charge[cj==k],dtype=np.longdouble)
        phase_charge[:]=0.
        sample(event_times[ident-2],"post",result.state)
    epoch=ident
    return result

timing=(out/"timing.jsonl").open("w",encoding="utf-8",buffering=1)
def observe(row):
    global last_attempt
    row=dict(row)
    if row["event"]=="solver_attempt":
        row["observed_advance_ids"]=pending.copy()
        pending.clear()
        if row["status"]=="accepted":
            assert len(returned)==3
            dt=float(row["dt_s"])
            assert returned[0][2]==dt and returned[1][2]==returned[2][2]==dt/2
            assert np.array_equal(returned[0][0].reference_V,returned[1][0].reference_V)
            assert np.array_equal(returned[0][0].correction_V,returned[1][0].correction_V)
            assert np.array_equal(returned[1][1].state.reference_V,returned[2][0].reference_V)
            assert np.array_equal(returned[1][1].state.correction_V,returned[2][0].correction_V)
            for before,report,h in returned[1:]:
                q=np.longdouble(h)*report.reaction_A[fixed].astype(np.longdouble)
                finite_charge[:]+=q
                phase_charge[:]+=q
            t=float(row["simulated_time_s"])+dt
            matches=[x for x in common_times if abs(x-t)<=1e-10]
            if matches:
                assert len(matches)==1
                tt=matches[0]
                sample(tt,"pre" if tt in event_times else "at",returned[-1][1].state)
        returned.clear()
        attempt_status[str(row["status"])]+=1
        for advance in row.get("details",{}).get("implicit_advances",[]):
            advance_status[str(advance["status"])]+=1
        last_attempt={"step_index":row.get("step_index"),
                      "time_s":row.get("simulated_time_s"),"dt_s":row.get("dt_s"),
                      "status":row["status"]}
    elif row["event"]=="operation_update":
        operation_rows.append(row)
        print("RPC142_OPERATION "+json.dumps(jsonable(row),allow_nan=False),flush=True)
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
        print("RPC142_CHECKPOINT "+json.dumps({"time_s":controller["time_s"],"next_dt_s":controller["next_dt_s"],
            "version":controller["version"],"snapshots":len(times),"readback_verified":True},allow_nan=False),flush=True)
    native={"completed":bool(result.completed),"time_s":float(result.end_time_s),
            "stop_reason":result.stop_reason,"supersteps":int(result.supersteps),
            "initial_state_source":result.initial_state_source,
            "applied_events":jsonable(result.applied_operation_events),
            "effective_solver_settings":jsonable(result.effective_solver_settings),
            "resume_checkpoint_present":result.resume_checkpoint is not None,
            "audit_checkpoint_saved":result.resume_checkpoint is not None and
                (out/"checkpoint_controller.json").is_file() and (out/"checkpoint_snapshots.npz").is_file()}
reproduction_pass=False
manifest={}
if native is not None and native["completed"]:
    assert native["supersteps"]==414 and counts["advances"]==counts["returned_advances"]==1242
    assert dict(attempt_status)=={"accepted":414}
    assert native["effective_solver_settings"]==old_summary["native"]["effective_solver_settings"]
    assert native["applied_events"]==old_summary["native"]["applied_events"]
    # Reproduction compares primitive arrays, not ZIP metadata or wall timings.
    for name in baseline_hashes:
        if not name.endswith(".npz"):
            continue
        with np.load(baseline/name,allow_pickle=False) as a,np.load(out/name,allow_pickle=False) as b:
            assert set(a.files)==set(b.files),name
            for key in a.files:
                assert np.array_equal(a[key],b[key]),(name,key)
    def grid(path):
        rows=[json.loads(line) for line in path.read_text().splitlines()]
        return [(r["step_index"],r["simulated_time_s"],r["dt_s"],r["status"],
                 r["observed_advance_ids"],r["details"]["normalized_temporal_error"])
                for r in rows if r["event"]=="solver_attempt"]
    assert grid(out/"timing.jsonl")==grid(baseline/"timing.jsonl")
    expected_labels={f"sample_{int(t):05d}_{side}" for t in common_times
                     for side in (("pre","post") if t in event_times else ("at",))}
    assert set(sample_labels)==expected_labels and len(sample_labels)==17
    reproduction_pass=True
# Hash every raw advance, event and common-time sample. The compact manifest
# is the report's verifiable index; avoid printing thousands of hash lines.
for path in sorted(out.glob("*.npz")):
    manifest[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
(out/"trajectory_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
summary={"native":native,"failure":failure,"reproduction_pass":reproduction_pass,
         "sample_labels":sample_labels,"raw_advance_files":len([k for k in manifest if k.startswith("advance_") and k.endswith(".npz")]),
         "manifest_entries":len(manifest),
         "finite_terminal_charge_C":[float(x) for x in finite_charge],
         "impulse_terminal_charge_C":[float(x) for x in impulse_charge],
         "full_cycle_completed":bool(native is not None and native["completed"]
             and native["time_s"]==11000. and len(native["applied_events"])==4
             and np.array_equal(model.fixed_V,[0.,0.]) and model.flux_Hz_cm2==0.),
         "last_attempt":last_attempt,"counts":dict(counts),
         "attempt_status":dict(attempt_status),"advance_status":dict(advance_status),
         "max_backend_normalized_current_error":max_backend_error,
         "operation_rows":jsonable(operation_rows),"captured_advance_count":len(captured),
         "final_fixed_V":model.fixed_V.tolist(),"final_flux_Hz_cm2":model.flux_Hz_cm2,
         "scope":"instrumented reproduction of RPC140 with all raw implicit advances and matched split samples; no temporal refinement yet"}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC142_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
