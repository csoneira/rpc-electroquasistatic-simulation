"""RPC-141: offline full-cycle sampled conservation and timing diagnosis."""
import hashlib
import json
from pathlib import Path
from fractions import Fraction
from collections import Counter
import sys
import numpy as np
from scipy import sparse
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, SplitEQSSolver
from mrpc_sim.backends.serialization import jsonable

root,out=map(Path,sys.argv[1:3])
prior=Path.home()/"rpc-eqs-audit-artifacts"
art=prior/"rpc140-2026-12-15_15-50-04"
expected={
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
  "operation_002.npz": "46aadf528269c46c989396e1c532a218727a6f474a9d300281a774443d8a2035",
  "operation_003.npz": "4a795c9bf45f9fc7d8243470664d95962773e0ca70895e885f7ef77c0b0af5ce",
  "operation_004.npz": "a827d6b0ab6802f00c1f14053be38920aca5f6dc60bfabcfac93ad562ab5129d",
  "operation_005.npz": "9c432da0e8ac1841a91b3de39a5f7c571374866b122a09ca9be40d2cf35a434a",
  "resolved_config.json": "682ac52c9d41ff05faa09b8da678e00cd8403e9deb617df60832de97d81e1279",
  "shutdown_summary.json": "1ea6bb5bafecb4e00eb7b561e97201c0e1c6a1526e49f18859aa926def4cee61",
  "timing.jsonl": "cb1ceba4d55e4bdb805d8a28be91c2feec63b3523e8b1b9875ed8b299620925d"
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
assert previous["failure"] is None and previous["full_cycle_completed"]
assert previous["native"]["supersteps"]==414
assert previous["native"]["stop_reason"]=="fixed_time_reached"
assert previous["native"]["time_s"]==11000.
assert previous["counts"]["returned_advances"]==1242
with np.load(art/"network_identity.npz",allow_pickle=False) as d:
    free=d["free_idx"].copy()
    fixed=d["fixed_idx"].copy()
    x,z=d["x_nodes_m"].copy(),d["z_nodes_m"].copy()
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

rows=[json.loads(line) for line in (art/"timing.jsonl").read_text().splitlines() if line.strip()]
attempts=[r for r in rows if r["event"]=="solver_attempt"]
assert len(attempts)==414 and all(r["status"]=="accepted" for r in attempts)
ids={}
for r in attempts:
    stages=r["details"]["implicit_advances"]
    assert len(stages)==len(r["observed_advance_ids"])==3
    assert [s["stage"] for s in stages]==["full","first_half","second_half"]
    for ident,s in zip(r["observed_advance_ids"],stages):
        assert ident not in ids and s["status"]=="completed"
        ids[ident]=(r,s)
assert sorted(ids)==list(range(1,1243))
# Rebuild the configured network and closure; do not advance it.
plan=build_proposal_plan(root/"configs/specific/proposals","disk_spacer_active_solver_assessment",
                         abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
assert len(plan.region.points)==1
point=plan.region.points[0]
assert point.point_id=="disk_spacers_direct__p0001"
point.cfg["temporal2d"]["newton"]["potential_representation"]="split"
point.cfg["temporal2d"]["newton"]["split_reference_min_conductance_S"]=1.
point.cfg["temporal2d"]["adaptive_time"]["grow_below_fraction"]=.01
assert jsonable(point.cfg)==json.loads((art/"resolved_config.json").read_text())
model=SlowRPCSimulation(point).model
assert model.N==n and np.array_equal(model.free_idx,free) and np.array_equal(model.fixed_idx,fixed)
assert np.array_equal(model.x,x) and np.array_equal(model.z,z)
for key in ("C","G"):
    assert (getattr(model,key)!=sparse.load_npz(matrix_paths[key][0])).nnz==0
assert np.array_equal(model.nominal_fixed_V,[0.,2000.])
records=[]
for item in previous["captured_advances"]:
    ident=item["id"]
    row,stage=ids[ident]
    with np.load(art/f"advance_{ident:06d}.npz",allow_pickle=False) as data:
        old,new=pair(data,"before"),pair(data,"after")
        dt=float(data["dt_s"])
        assert dt==item["dt_s"]==stage["dt_s"]
        assert np.array_equal(old[0],new[0]) and flat(old) and flat(new)
        fixed_v=data["fixed_V"]
        assert np.array_equal(new[0][fixed],fixed_v) and np.all(new[1][fixed]==0.)
        assert np.array_equal(old[0][fixed],fixed_v) and np.all(old[1][fixed]==0.)
        epoch=item["epoch"]
        hv,flux=((0.,0.),(1.,0.),(1.,1.),(1.,0.),(0.,0.))[epoch-1]
        assert np.array_equal(fixed_v,model.nominal_fixed_V*hv)
        assert float(data["flux_Hz_cm2"])==1000.*flux
        model.apply_operations(hv_scale=hv,flux_scale=flux)
        observer=SplitEQSSolver(model)
        field=observer.fields(SplitVoltageState(*new))
        assert np.array_equal(field,data["gap_field_V_m"])
        source=np.asarray(model.deposition_from_gap_fields(field).current_A)
        assert source.shape==(n,) and source.dtype==np.float64 and np.all(np.isfinite(source))
        assert np.array_equal(source,data["deposition_current_A"])
        assert bool(np.any(source!=0.))==bool(flux)
        exact_source=[Q(i) for i in source]
        v0,v1=values(old),values(new)
        dv=[b-a for a,b in zip(v0,v1)]
        balance,scale=[Fraction(0)]*n,[Fraction(0)]*n
        accum(balance,scale,ge,v1)
        accum(balance,scale,ce,[x/Q(dt) for x in dv])
        for i,s in enumerate(exact_source):
            balance[i]-=s
            scale[i]+=abs(s)
        assert sum(balance)==-sum(exact_source)
        check=cert(balance,scale,1e-18,1e-8)
        e0,e1=energy(v0),energy(v1)
        numerical=energy(dv)
        joule=Q(dt)*sum(w*(v1[i]-v1[j])**2 for i,j,w in ge)
        work=Q(dt)*sum(v1[i]*balance[i] for i in fixed)
        source_work=Q(dt)*sum(v*s for v,s in zip(v1,exact_source))
        defect=e1-e0+numerical+joule-work-source_work
        denom=abs(e1-e0)+numerical+joule+abs(work)+abs(source_work)
        rel=abs(defect)/denom if denom else abs(defect)
        check.update(id=ident,stage=stage["stage"],start_superstep_s=row["simulated_time_s"],
            dt_s=dt,epoch=item["epoch"],energy_defect_J=float(defect),
            energy_relative_defect=float(rel),energy_pass=rel<=Q(1e-6),
            boundary_work_J=float(work),source_work_J=float(source_work),source_net_A=float(sum(exact_source)),
            source_abs_sum_A=float(sum(map(abs,exact_source))),source_nonzero_nodes=int(np.count_nonzero(source)),
            joule_J=float(joule),numerical_dissipation_J=float(numerical))
        records.append(check)
        print("RPC141_CURRENT "+json.dumps(check,allow_nan=False),flush=True)

impulses=[]
for k in (2,3,4,5):
    with np.load(art/f"operation_{k:03d}.npz",allow_pickle=False) as data:
        old,new=pair(data,"before"),pair(data,"after")
        assert flat(old) and flat(new)
        assert np.array_equal(old[0][fixed],data["old_fixed_V"])
        assert np.array_equal(new[0][fixed],data["new_fixed_V"])
        old_hv,new_hv,flux={2:(0.,2000.,0.),3:(2000.,2000.,1.),
                            4:(2000.,2000.,0.),5:(2000.,0.,0.)}[k]
        assert np.array_equal(data["old_fixed_V"],[0.,old_hv])
        assert np.array_equal(data["new_fixed_V"],[0.,new_hv])
        assert float(data["hv_scale"])==new_hv/2000. and float(data["flux_scale"])==flux
        assert np.all(old[1][fixed]==0.) and np.all(new[1][fixed]==0.)
        v0,v1=values(old),values(new)
        dv=[b-a for a,b in zip(v0,v1)]
        balance,scale=[Fraction(0)]*n,[Fraction(0)]*n
        accum(balance,scale,ce,dv)
        assert sum(balance)==0
        impulse=cert(balance,scale,1e-30,1e-6)
        unchanged=all(np.array_equal(a,b) for a,b in zip(old,new))
        impulse.update(operation=k,flux_only=k in (3,4),
                       pair_unchanged=unchanged,flux_transition_pass=k not in (3,4) or unchanged)
        impulses.append(impulse)
        print("RPC141_IMPULSE "+json.dumps(impulse,allow_nan=False),flush=True)
# Reconstruct the controller's actual growth decision from the recorded
# quantities, not from assumptions about physical field time scales.
config=json.loads((art/"resolved_config.json").read_text())
ctl=previous["native"]["effective_solver_settings"]["integration"]
growth_limit=min(ctl["grow_below_fraction"],ctl["max_gap_field_change_fraction"])
assert growth_limit==0.01 and ctl["enforce_max_gap_field_change"] is False
assert ctl["gap_field_atol_V_m"] is None
phase={}
for name,lo,hi in (("initial_off",0.,10.),("charging",10.,100.),
                   ("irradiation",100.,1000.),("recovery",1000.,10000.),("discharge",10000.,11000.)):
    subset=[r for r in attempts if lo<=r["simulated_time_s"]<hi]
    decisions=Counter()
    dts=Counter()
    elapsed=[]
    potential=[]
    field=[]
    solve=[]
    nonlin=[]
    for r in subset:
        d=r["details"]
        temporal=float(d["normalized_temporal_error"])
        change=float(d["relative_field_change"])
        assert np.isfinite(temporal) and 0<=temporal<=1 and np.isfinite(change)
        p=temporal<=.25
        g=change<=growth_limit
        decisions["eligible" if p and g else "both_block" if not p and not g else
                  "temporal_only_block" if not p else "field_only_block"]+=1
        dts[float(r["dt_s"])]+=1
        elapsed.append(float(r["elapsed_s"]))
        solve.append(float(d["implicit_solve_s"]))
        potential.append(temporal)
        field.append(change)
        nonlin.append(sum(int(x["solver"]["nonlinear_iterations"]) for x in d["implicit_advances"]))
    def stats(x):
        return {"min":float(np.min(x)),"median":float(np.median(x)),"max":float(np.max(x))}
    phase[name]={"steps":len(subset),"simulated_duration_s":sum(float(r["dt_s"]) for r in subset),
                 "growth_decisions_before_event_or_snapshot_clipping":dict(decisions),
                 "dt_histogram":dict(sorted(dts.items())),
                 "elapsed_s":sum(elapsed),"implicit_solve_s":sum(solve),
                 "implicit_fraction":sum(solve)/sum(elapsed),
                 "attempt_wall_s":stats(elapsed),"normalized_temporal_error":stats(potential),
                 "relative_field_change":stats(field),"total_newton_iterations":sum(nonlin),
                 "mean_newton_iterations_per_advance":sum(nonlin)/(3*len(subset))}
    print("RPC141_PHASE "+json.dumps({"phase":name,**phase[name]},allow_nan=False),flush=True)
with np.load(art/"final_pair.npz",allow_pickle=False) as data:
    r,c=data["reference_V"],data["correction_V"]
    assert np.array_equal(r+c,data["rounded_V"])
    assert flat((r,c))
    assert np.array_equal(data["fixed_V"],[0.,0.])
    assert np.all(r[fixed]==0.) and np.all(c[fixed]==0.)
    assert float(data["flux_Hz_cm2"])==0.
    assert float(data["times_s"][-1])==previous["native"]["time_s"]
    final={"stored_energy_J":float(energy(values((r,c)))),"max_abs_rounded_V":float(np.max(np.abs(r+c)))}
summary={"solver_calls":0,"current_samples":records,"impulses":impulses,"phases":phase,"final":final,
         "all_sample_certificates_pass":all(r["free_pass"] and r["terminal_pass"] and r["energy_pass"] for r in records)
               and all(i["free_pass"] and i["terminal_pass"] and i["flux_transition_pass"] for i in impulses),
         "scope":"30 retained samples and four transitions; no new electrical solve or independent certification of unretained advances",
         "timing_limitation":"native implicit advance telemetry aggregates linear work; no per-factorization or deposition timing attribution"}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC141_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
