"""RPC-144: third matched temporal resolution, eight eighth-steps per native superstep."""
import hashlib
import json
from pathlib import Path
import sys
import traceback
from time import perf_counter
import shutil
from collections import Counter
from copy import deepcopy
from unittest.mock import patch

import numpy as np
from scipy import sparse
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, SplitEQSSolver, split_newton_controls
from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
from mrpc_sim.shared.operations import OperationSchedule
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.backends.serialization import jsonable

root,out = map(Path,sys.argv[1:3])
prior = Path.home()/"rpc-eqs-audit-artifacts"
baseline=prior/"rpc142-2026-12-15_16-02-36"
baseline_hashes={
  "final_pair.npz": "cb19c6bee57562d7aa592e91c76d64bd700a2af30609b88d84e68d54b98c93d1",
  "network_identity.npz": "0684cfbbfa06d6f3a1d44f49ba6555585e2394042446ccbc6c0f4a342c5c8a63",
  "resolved_config.json": "682ac52c9d41ff05faa09b8da678e00cd8403e9deb617df60832de97d81e1279",
  "sample_00000_at.npz": "5f25c69933f21d57c2aea71ceac819b57c8d6d9f8f7990a3134a5462b7231f2e",
  "sample_00010_post.npz": "f06faa34d9b0f472e19d6c03e0aa79dd61d2afcd213ef3f78235621e73702b05",
  "sample_00010_pre.npz": "3831ed2502f7080080d13374f9e9a2c78e7ea811fd1bf39fd9ed1ad3ce415dd8",
  "sample_00099_at.npz": "ab691a15b2c43fae493e7104847076ad9399641572343862a60bd31bcd3a1589",
  "sample_00100_post.npz": "24fa5406bbe85b3043bf922611d21a9f50af62e82db72627503cfb5a1b237f38",
  "sample_00100_pre.npz": "e95d192c1bdbb3291b63fd5e8bf30c311e8e04d6c6674395fcdc6e6a86862ad4",
  "sample_00101_at.npz": "083295b0a2adada1b0ffac40d6e00eeb6029e791c3dac62828833999aba86cc8",
  "sample_00500_at.npz": "de1f026a5501b2924c12c7c7d0c711ef65d3dab7883f5af27367039f88bdd1b7",
  "sample_00999_at.npz": "c7e9e1b7ba18aac4b0d520b1edc9e52c3992e137ac9fa26b5a40cb81e03ebe53",
  "sample_01000_post.npz": "429162053416684dfdee1c15828d070467bbe3b73f0800d622a84447f4b40df7",
  "sample_01000_pre.npz": "8ca6c84416a994111ff28b03ef0b7d8ba88a677d68d801b72cdbaeef37fade33",
  "sample_01001_at.npz": "18cc4a30cf391b692c75fc2199c59602a815acda21d44a166a98d9269fbd97ac",
  "sample_09999_at.npz": "e6e4a947b5e0df238031b69b57e361caad1c6fd475810274d89b9cf13fcc8433",
  "sample_10000_post.npz": "053e156356be2cd5fb5d7bfeb9c00a549f52992a926b44836a308bb3992b93ce",
  "sample_10000_pre.npz": "043526a0afe1b6904b10f340222895eb9a6576e9bee49f8690a61a0a03a1afc1",
  "sample_10001_at.npz": "5207e3ef20d219e3f3749e7d8f9ca0790a8ef55d2db270e846bf395416f5aa13",
  "sample_11000_at.npz": "8c41f361ac8f094c4e9631d2673188b29a8de8c55f203bbdd2b2138cbfe4c688",
  "shutdown_summary.json": "99e2b956f32139483a675a03f3a898a8cf88a026c1b626d7446162a561a61a06",
  "timing.jsonl": "81e88a7d9ee56b10e649b27f0468249cbf3f0f660dd6def76703b9cc10cf432b",
  "trajectory_manifest.json": "ed3fa0a2f4498929575459186cae1c77a1793f470089cbc8fbb98d798250d620"
}
for name,expected in baseline_hashes.items():
    assert hashlib.sha256((baseline/name).read_bytes()).hexdigest()==expected,name
old_summary=json.loads((baseline/"shutdown_summary.json").read_text())
assert old_summary["full_cycle_completed"] and old_summary["reproduction_pass"]
assert old_summary["native"]["supersteps"]==414 and old_summary["raw_advance_files"]==1242
manifest=json.loads((baseline/"trajectory_manifest.json").read_text())
assert len(manifest)==1266
assert set(manifest)=={p.name for p in baseline.glob("*.npz")}
for name,expected in manifest.items():
    assert Path(name).name==name and hashlib.sha256((baseline/name).read_bytes()).hexdigest()==expected,name
middle=prior/"rpc143-2026-12-15_16-19-38"
middle_hashes={
  "final_pair.npz": "fa75ebed49ff0c6bea06be642b07aa7d6198df876ddae856a75244f60510f013",
  "network_identity.npz": "0684cfbbfa06d6f3a1d44f49ba6555585e2394042446ccbc6c0f4a342c5c8a63",
  "resolved_config.json": "682ac52c9d41ff05faa09b8da678e00cd8403e9deb617df60832de97d81e1279",
  "sample_00000_at.npz": "5f25c69933f21d57c2aea71ceac819b57c8d6d9f8f7990a3134a5462b7231f2e",
  "sample_00010_post.npz": "fb0cfe3faf9ad46eb6985aed7cfaa36e591b2e2044e0072c8ab204bfe5e61cb7",
  "sample_00010_pre.npz": "3831ed2502f7080080d13374f9e9a2c78e7ea811fd1bf39fd9ed1ad3ce415dd8",
  "sample_00099_at.npz": "5a9d83ba934d045f28b8aaa0e40cd5199897191e4807d03aac06ae9f2b1f5bfb",
  "sample_00100_post.npz": "f2dcc1b902543dd974652db1b630ac3b5e5523984f2c5b9af4d523040225bfd3",
  "sample_00100_pre.npz": "f7c026f10bbb52201b783ff9f971fa1622a9c45029932dc49da2288b859e5e51",
  "sample_00101_at.npz": "872390da6732f2aa2ec7bf92499e0bd276e5ea17baea6ba13036e5fba5a24e2a",
  "sample_00500_at.npz": "aa5871cfe863376b91b2880b258cdb6b7ede6f14dbc16e98d31265ea35f22604",
  "sample_00999_at.npz": "6f3d5366e4620559eccbeb3836a1207f3050a0564f086c40c064114b3053f6b2",
  "sample_01000_post.npz": "c8f53fb008cc0a0ccba5e30253df013a9b4f07ab0a41257e91da349c827ef682",
  "sample_01000_pre.npz": "cd3350bd77df4441249048069378a9fcda68f0af9d597a9cd11e6c07a11351fc",
  "sample_01001_at.npz": "9c505cf705a4875ccc82312da3d03077daaf4e7289c903f8f086154ea745384a",
  "sample_09999_at.npz": "24e363ec41843d4043fe480b7df87e5c8f58a293aa7064cfb1369fa766310967",
  "sample_10000_post.npz": "6e87c1fd96b90ef0e6bdb1a32d82cd37ed3985e80c5b4138a710186e75419272",
  "sample_10000_pre.npz": "d0422f314a1c01f6a3d157483eeba89e7687740fc2d10a2484e237d64bf2e560",
  "sample_10001_at.npz": "f8e7cb0c6f032cbf9a3815844b7637dca0170b6c4545290bd9d99f30306c816e",
  "sample_11000_at.npz": "3c3f891596599b1da4c618d8e3bb898f2303ac264539bdde742fb132a94314f9",
  "shutdown_summary.json": "f1f149d033d5c2a5b93ca13a2d8bb146f0ed3450047a52f4115f9bf51b9b7a98",
  "timing.jsonl": "aba0cbeb00e5f608aa672f4de22c282f50fb45440f15a31810eda0e0706e0a70",
  "trajectory_manifest.json": "8b6d8db0ca9a00aaa32f1635b37dfd5dfa7dbb7c36f52f7def1ba0953423412f"
}
for name,expected in middle_hashes.items():
    assert hashlib.sha256((middle/name).read_bytes()).hexdigest()==expected,name
middle_summary=json.loads((middle/"shutdown_summary.json").read_text())
assert middle_summary["completed"] and middle_summary["agreement_pass"]
assert middle_summary["completed_advances"]==1656 and middle_summary["time_s"]==11000.
assert middle_summary["sample_labels"]==old_summary["sample_labels"]
middle_manifest=json.loads((middle/"trajectory_manifest.json").read_text())
assert len(middle_manifest)==1679
assert set(middle_manifest)=={p.name for p in middle.glob("*.npz")}
for name,expected in middle_manifest.items():
    assert Path(name).name==name and hashlib.sha256((middle/name).read_bytes()).hexdigest()==expected,name
assert shutil.disk_usage(out).free>=2*1024**3, "need 2 GiB free for third-level raw evidence"
middle_comparisons={r["label"]:r for r in middle_summary["comparisons"]}
assert set(middle_comparisons)==set(old_summary["sample_labels"])
assert all(r["pass"] for r in middle_comparisons.values())
print("RPC144_MIDDLE_MANIFEST verified 1679 primitive arrays and 23 primary hashes",flush=True)
print("RPC144_BASELINE_MANIFEST verified 1266 primitive arrays and 23 primary hashes",flush=True)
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
print("RPC144_INPUTS "+json.dumps({k:{"path":str(v[0]),"sha256":v[1]} for k,v in requirements.items()}),flush=True)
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
print("RPC144_PLAN "+json.dumps({"operations":schedule.as_dict(),
    "physical_horizon_s":11000.,"wall_budget_s":240.,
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
# The verified baseline initial split pair will be the common initial state.
np.savez(out/"network_identity.npz",x_nodes_m=model.x,z_nodes_m=model.z,
         free_idx=model.free_idx,fixed_idx=model.fixed_idx)
gedges=sparse.triu(model.G,k=1,format="coo")
keep=-gedges.data>=1.
gu,gv=gedges.row[keep],gedges.col[keep]
assert len(gu)==277 and len(np.unique(np.r_[gu,gv]))==184

# Fixed prescribed refinement of the ACCEPTED integration grid:
# the native baseline accepted two backward-Euler half steps per superstep.
# Replace each by four eighth steps, never integrating a discarded full trial.
rows=[json.loads(line) for line in (baseline/"timing.jsonl").read_text().splitlines()]
grid=[r for r in rows if r["event"]=="solver_attempt"]
assert len(grid)==414 and all(r["status"]=="accepted" for r in grid)
for k,row in enumerate(grid,1):
    assert row["step_index"]==k and row["observed_advance_ids"]==list(range(3*k-2,3*k+1))
    stages=row["details"]["implicit_advances"]
    assert [s["stage"] for s in stages]==["full","first_half","second_half"]
    assert all(s["status"]=="completed" for s in stages)
    assert stages[0]["dt_s"]==row["dt_s"] and stages[1]["dt_s"]==stages[2]["dt_s"]==row["dt_s"]/2
    assert row["dt_s"]>0
    if k>1:
        assert abs(row["simulated_time_s"]-(grid[k-2]["simulated_time_s"]+grid[k-2]["dt_s"]))<=1e-10
assert grid[0]["simulated_time_s"]==0. and abs(grid[-1]["simulated_time_s"]+grid[-1]["dt_s"]-11000.)<=1e-10

controls=split_newton_controls(settings)
assert controls==old_summary["native"]["effective_solver_settings"]["split_newton"]
model.apply_operations(hv_scale=0.,flux_scale=0.)
with np.load(baseline/"sample_00000_at.npz",allow_pickle=False) as d:
    state=SplitVoltageState(d["reference_V"],d["correction_V"])
    assert np.all(state.reference_V==0.) and np.all(state.correction_V==0.)
    assert np.array_equal(d["fixed_V"],model.fixed_V) and float(d["flux_Hz_cm2"])==0.
solver=SplitEQSSolver(model)
fixed=model.fixed_idx
ce=sparse.triu(model.C,k=1,format="coo")
ci,cj=ce.row,ce.col
cw=-ce.data.astype(np.longdouble)
finite=np.zeros(len(fixed),dtype=np.longdouble)
phase=np.zeros_like(finite)
impulse=np.zeros_like(finite)
event_times=(10.,100.,1000.,10000.)
event_settings=((1.,0.),(1.,1.),(1.,0.),(0.,0.))
common_times=tuple(float(t) for t in plan.recording_policy.snapshot_times_s)
labels=[]
comparisons=[]
ops=[]
count=0
last_t=0.
failure=None
max_backend_error=0.
newton_iterations=0
started=perf_counter()

def validate_pair(s):
    assert np.array_equal(s.reference_V[fixed],model.fixed_V)
    assert np.all(s.correction_V[fixed]==0.)
    assert np.all(s.reference_V[gu]==s.reference_V[gv])

def sample(t,side,s):
    validate_pair(s)
    label=f"sample_{int(t):05d}_{side}"
    assert label not in labels
    drop=s.difference(ci,cj)
    e=np.sum(cw*drop*drop,dtype=np.longdouble)/2
    field=solver.fields(s)
    payload=dict(time_s=t,reference_V=s.reference_V,correction_V=s.correction_V,
                 field_V_m=field,energy_J=e,fixed_V=model.fixed_V,
                 flux_Hz_cm2=model.flux_Hz_cm2,finite_terminal_charge_C=finite,
                 phase_terminal_charge_C=phase,impulse_terminal_charge_C=impulse)
    np.savez(out/f"{label}.npz",**payload)
    # Same physical-unit gates, comparing middle to fine. The original
    # coarse/middle RMS difference is recomputed before the order estimate.
    # Preselected transient observables avoid post-hoc order selection.
    metrics={}
    required=t in (101.,1001.,10001.) and side=="at"
    with np.load(baseline/f"{label}.npz",allow_pickle=False) as d, np.load(middle/f"{label}.npz",allow_pickle=False) as m:
        for saved in (d,m):
            assert float(saved["time_s"])==t
            assert np.array_equal(saved["fixed_V"],model.fixed_V)
            assert float(saved["flux_Hz_cm2"])==model.flux_Hz_cm2
        for key,atol,rtol in (
            ("field_V_m",1.,.01),("energy_J",1e-12,.01),
            ("finite_terminal_charge_C",1e-12,.02),
            ("phase_terminal_charge_C",1e-12,.02),
            ("impulse_terminal_charge_C",1e-12,.02)):
            coarse=np.asarray(d[key],dtype=np.longdouble)
            mid=np.asarray(m[key],dtype=np.longdouble)
            fine=np.asarray(payload[key],dtype=np.longdouble)
            assert coarse.shape==mid.shape==fine.shape
            assert all(np.all(np.isfinite(v)) for v in (coarse,mid,fine))
            dcm=np.sqrt(np.mean((coarse-mid)**2,dtype=np.longdouble))
            err=np.sqrt(np.mean((mid-fine)**2,dtype=np.longdouble))
            recorded=middle_comparisons[label]["observables"][key]["absolute_difference"]
            assert np.isclose(float(dcm),recorded,rtol=1e-12,atol=0.)
            scale=np.sqrt(np.mean(fine**2,dtype=np.longdouble))
            limit=atol+rtol*scale
            # Orders below the original absolute resolution floor are
            # explicitly marked unresolved rather than interpreted as physics.
            resolved=bool(dcm>atol and err>atol)
            order=float(np.log2(dcm/err)) if resolved else None
            order_required=required and key in ("field_V_m","energy_J","phase_terminal_charge_C")
            order_pass=bool(order is not None and .7<=order<=1.3) if order_required else None
            metrics[key]={"absolute_difference":float(err),"coarse_middle_difference":float(dcm),
                          "refined_scale":float(scale),
                          "relative_difference":float(err/scale) if scale>0 else None,
                          "limit":float(limit),"normalized_error":float(err/limit),
                          "pass":bool(err<=limit),"order_resolved":resolved,
                          "observed_order":order,"order_required":order_required,"order_pass":order_pass}
    row={"label":label,"time_s":t,"side":side,"observables":metrics,
         "pass":all(v["pass"] for v in metrics.values())}
    comparisons.append(row)
    labels.append(label)
    print("RPC144_COMPARISON "+json.dumps(row,allow_nan=False),flush=True)

def apply_event(k,s):
    global solver
    t=event_times[k]
    hv,flux=event_settings[k]
    old_fixed=model.fixed_V.copy()
    report=model.apply_operations_report(hv_scale=hv,flux_scale=flux,potential_V=s)
    new=report.state
    validate_pair(new)
    dr=new.reference_V.astype(np.longdouble)-s.reference_V
    dc=new.correction_V.astype(np.longdouble)-s.correction_V
    edge=cw*((dr[ci]-dr[cj])+(dc[ci]-dc[cj]))
    charge=np.asarray([np.sum(edge[ci==node],dtype=np.longdouble)-np.sum(edge[cj==node],dtype=np.longdouble)
                       for node in fixed],dtype=np.longdouble)
    unchanged=np.array_equal(s.reference_V,new.reference_V) and np.array_equal(s.correction_V,new.correction_V)
    if k in (1,2):
        assert unchanged and np.all(charge==0.)
    impulse[:]+=charge
    phase[:]=0.
    solver=SplitEQSSolver(model)
    np.savez(out/f"operation_{k+2:03d}.npz",before_reference_V=s.reference_V,
             before_correction_V=s.correction_V,after_reference_V=new.reference_V,
             after_correction_V=new.correction_V,old_fixed_V=old_fixed,new_fixed_V=model.fixed_V,
             hv_scale=hv,flux_scale=flux,terminal_impulse_C=charge)
    info={"time_s":t,"hv_scale":hv,"flux_scale":flux,"terminal_impulse_C":[float(x) for x in charge],
          "pair_unchanged":unchanged,"diagnostics":jsonable(report.diagnostics)}
    ops.append(info)
    print("RPC144_OPERATION "+json.dumps(info,allow_nan=False),flush=True)
    return new

sample(0.,"at",state)
next_event=0
with (out/"timing.jsonl").open("w",encoding="utf-8",buffering=1) as log:
    for row in grid:
        start=float(row["simulated_time_s"])
        dt=float(row["dt_s"])
        h=dt/8
        if next_event<len(event_times) and abs(start-event_times[next_event])<=1e-10:
            try:
                state=apply_event(next_event,state)
            except (RuntimeError,ValueError) as error:
                traceback.print_exc()
                failure={"kind":"operation","time_s":start,"error":str(error)}
                break
            sample(event_times[next_event],"post",state)
            next_event+=1
        if next_event<len(event_times):
            assert start<event_times[next_event] and start+dt<=event_times[next_event]+1e-10
        for sub in range(1,9):
            if perf_counter()-started>=240.:
                failure={"kind":"wall_budget","time_s":last_t,"completed_advances":count}
                break
            ident=count+1
            old=state
            try:
                result=solver.step(old,h,**controls)
            except (RuntimeError,ValueError) as error:
                traceback.print_exc()
                failure={"kind":"advance","baseline_superstep":row["step_index"],"substep":sub,
                         "dt_s":h,"time_s":start+(sub-1)*h,"error":str(error)}
                data={"before_reference_V":old.reference_V,"before_correction_V":old.correction_V,
                      "dt_s":h,"fixed_V":model.fixed_V}
                frames=[f.f_locals for f,_ in traceback.walk_tb(error.__traceback__) if f.f_code.co_name=="_solve"]
                if frames:
                    for key in ("state","old","trial"):
                        s=frames[-1].get(key)
                        if isinstance(s,SplitVoltageState):
                            data[key+"_reference_V"]=s.reference_V
                            data[key+"_correction_V"]=s.correction_V
                    for key in ("residual","delta","rhs"):
                        v=frames[-1].get(key)
                        if isinstance(v,np.ndarray):
                            data[key]=v
                np.savez(out/f"advance_{ident:06d}_failed.npz",**data)
                break
            state=result.state
            validate_pair(state)
            assert np.array_equal(old.reference_V,state.reference_V)
            assert np.all(np.isfinite(result.reaction_A)) and np.all(np.isfinite(result.deposition_current_A))
            error=float(result.max_normalized_current_error)
            assert np.isfinite(error) and error<=1.
            max_backend_error=max(max_backend_error,error)
            newton_iterations+=result.iterations
            q=np.longdouble(h)*result.reaction_A[fixed].astype(np.longdouble)
            finite[:]+=q
            phase[:]+=q
            count+=1
            last_t=start+sub*h
            np.savez(out/f"advance_{count:06d}.npz",before_reference_V=old.reference_V,
                     before_correction_V=old.correction_V,after_reference_V=state.reference_V,
                     after_correction_V=state.correction_V,dt_s=h,fixed_V=model.fixed_V,
                     flux_Hz_cm2=model.flux_Hz_cm2,deposition_current_A=result.deposition_current_A,
                     reaction_A=result.reaction_A,gap_field_V_m=solver.fields(state))
            log.write(json.dumps({"id":count,"baseline_superstep":row["step_index"],"substep":sub,
                                  "time_s":last_t,"dt_s":h,"status":"completed",
                                  "solver":result.timing_details()},allow_nan=False)+"\n")
        if failure is not None:
            break
        matches=[t for t in common_times if abs(t-(start+dt))<=1e-10]
        if matches:
            assert len(matches)==1
            t=matches[0]
            sample(t,"pre" if t in event_times else "at",state)
        if int(row["step_index"])%50==0:
            print("RPC144_PROGRESS "+json.dumps({"baseline_superstep":row["step_index"],"time_s":last_t,
                                               "advances":count,"elapsed_s":perf_counter()-started}),flush=True)
completed=failure is None and count==3312 and next_event==4 and abs(last_t-11000.)<=1e-10
if completed:
    assert labels==old_summary["sample_labels"] and len(labels)==17
    assert np.array_equal(model.fixed_V,[0.,0.]) and model.flux_Hz_cm2==0.
np.savez(out/"final_pair.npz",reference_V=state.reference_V,correction_V=state.correction_V,
         rounded_V=state.rounded_potential_V(),fixed_V=model.fixed_V,flux_Hz_cm2=model.flux_Hz_cm2,time_s=last_t)
manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.npz"))}
(out/"trajectory_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
order_checks=[v for r in comparisons for v in r["observables"].values() if v["order_required"]]
summary={"completed":completed,"agreement_pass":completed and all(r["pass"] for r in comparisons),
         "order_pass":bool(completed and len(order_checks)==9 and all(v["order_pass"] for v in order_checks)),
         "order_checks":len(order_checks),
         "failure":failure,"time_s":last_t,"completed_advances":count,"baseline_accepted_advances":828,
         "refinement_ratio":4,"adjacent_refinement_ratio":2,"middle_accepted_advances":1656,"newton_iterations":newton_iterations,
         "max_backend_normalized_current_error":max_backend_error,
         "sample_labels":labels,"comparisons":comparisons,"operations":ops,
         "manifest_entries":len(manifest),"finite_terminal_charge_C":[float(x) for x in finite],
         "impulse_terminal_charge_C":[float(x) for x in impulse],
         "scope":"three matched prescribed native-grid levels; local observed order, not a proof of global asymptotic accuracy"}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC144_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
