"""RPC-138: offline cold-start conservation and adaptive-work diagnosis."""
import hashlib
import json
from pathlib import Path
from fractions import Fraction
from collections import Counter
import sys
import numpy as np
from scipy import sparse
from mrpc_sim.storage.timing_log import simulation_code_digest

root,out=map(Path,sys.argv[1:3])
prior=Path.home()/"rpc-eqs-audit-artifacts"
art=prior/"rpc137-2026-12-15_15-25-11"
expected={
  "shutdown_summary.json": "162212de8d8832b0fb8f2dbba44826573c81334af22ffc137333101c41dcde3c",
  "timing.jsonl": "57c3cc88e3bf037a829d8e22362bc2d6170b3a60bb0f71ac8ae88b4683da9ec7",
  "network_identity.npz": "0684cfbbfa06d6f3a1d44f49ba6555585e2394042446ccbc6c0f4a342c5c8a63",
  "operation_002.npz": "46aadf528269c46c989396e1c532a218727a6f474a9d300281a774443d8a2035",
  "final_pair.npz": "2868bf56b845b5914bb2d191e1884269b8c63350f52b726b74667601a1cc3da4",
  "resolved_config.json": "cea5a5905271243bbe1f8b88159793573eb767d829e2bd026ef2be212b4384d2",
  "advance_000001.npz": "8e1f6d68e0be1824ce3c7a1b298788710b9ff820bbdcd6d0504585bc78909ade",
  "advance_000002.npz": "c329b6044e1abe34c876f2ba5092c8f08bb8fb3db15fb55a3cca7435aaf72ea8",
  "advance_000003.npz": "b41a13def384a97eb1856dc20ecd7c745ed204709ece6007dcd37246ccf1282a",
  "advance_000004.npz": "3451a4476ba9c7d0d644301a00a25718fff4c4cad1ea77d36b7cb72146beef0d",
  "advance_000005.npz": "1dc7d94be4aa0d8621f34291a48ef1675c788f810b84ef46eecb230e4437b735",
  "advance_000006.npz": "4b9586e5c2d020989bcbaf992f2e6bb8b4ec9855481d37a777903a35569871a7",
  "advance_000040.npz": "3bf8403f7c35521f88d3cae0168830e46bf86430e1dcdcea45f5c76b3651d765",
  "advance_000041.npz": "e2c5e8a7f081ab7532a0bebb9b836c67dd908bc3de2addeda8d4385d27390d5f",
  "advance_000042.npz": "dfa6699f8b4cb41dbec5e6b33c1359d510450297b2a086cb244145b3d084cd5a",
  "advance_000043.npz": "d1878afd80fb0fd1d916b2f44078df4f7307d5de2fe6c8f20bd826e7b2cb39f9",
  "advance_000044.npz": "f91d5631c9cf455e97bacda7441c3c3908e88126a47c9b515c84cbe11ae9222a",
  "advance_000045.npz": "6171ffde9c834bda503df9bb15563d61d8f63f6f9b6b961ed16c152f430844ee"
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
assert previous["failure"] is None and not previous["full_cycle_completed"]
assert previous["native"]["supersteps"]==610
assert previous["native"]["stop_reason"]=="wall_clock_limit_reached"
assert previous["counts"]["returned_advances"]==1830
with np.load(art/"network_identity.npz",allow_pickle=False) as d:
    free=d["free_idx"].copy()
    fixed=d["fixed_idx"].copy()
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
assert len(attempts)==610 and all(r["status"]=="accepted" for r in attempts)
ids={}
for r in attempts:
    stages=r["details"]["implicit_advances"]
    assert len(stages)==len(r["observed_advance_ids"])==3
    assert [s["stage"] for s in stages]==["full","first_half","second_half"]
    for ident,s in zip(r["observed_advance_ids"],stages):
        assert ident not in ids and s["status"]=="completed"
        ids[ident]=(r,s)
assert sorted(ids)==list(range(1,1831))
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
        assert float(data["flux_Hz_cm2"])==0.
        assert np.all(data["deposition_current_A"]==0.)
        v0,v1=values(old),values(new)
        dv=[b-a for a,b in zip(v0,v1)]
        balance,scale=[Fraction(0)]*n,[Fraction(0)]*n
        accum(balance,scale,ge,v1)
        accum(balance,scale,ce,[x/Q(dt) for x in dv])
        assert sum(balance)==0
        check=cert(balance,scale,1e-18,1e-8)
        e0,e1=energy(v0),energy(v1)
        numerical=energy(dv)
        joule=Q(dt)*sum(w*(v1[i]-v1[j])**2 for i,j,w in ge)
        work=Q(dt)*sum(v1[i]*balance[i] for i in fixed)
        defect=e1-e0+numerical+joule-work
        denom=abs(e1-e0)+numerical+joule+abs(work)
        rel=abs(defect)/denom if denom else abs(defect)
        check.update(id=ident,stage=stage["stage"],start_superstep_s=row["simulated_time_s"],
            dt_s=dt,epoch=item["epoch"],energy_defect_J=float(defect),
            energy_relative_defect=float(rel),energy_pass=rel<=Q(1e-6),
            boundary_work_J=float(work),joule_J=float(joule),numerical_dissipation_J=float(numerical))
        records.append(check)
        print("RPC138_CURRENT "+json.dumps(check,allow_nan=False),flush=True)

with np.load(art/"operation_002.npz",allow_pickle=False) as data:
    old,new=pair(data,"before"),pair(data,"after")
    assert flat(old) and flat(new)
    assert np.array_equal(old[0][fixed],data["old_fixed_V"])
    assert np.array_equal(new[0][fixed],data["new_fixed_V"])
    assert np.array_equal(data["old_fixed_V"],[0.,0.])
    assert np.array_equal(data["new_fixed_V"],[0.,2000.])
    assert np.all(old[1][fixed]==0.) and np.all(new[1][fixed]==0.)
    v0,v1=values(old),values(new)
    dv=[b-a for a,b in zip(v0,v1)]
    balance,scale=[Fraction(0)]*n,[Fraction(0)]*n
    accum(balance,scale,ce,dv)
    assert sum(balance)==0
    impulse=cert(balance,scale,1e-30,1e-6)
    print("RPC138_IMPULSE "+json.dumps(impulse,allow_nan=False),flush=True)

# Reconstruct the controller's actual growth decision from the recorded
# quantities, not from assumptions about physical field time scales.
config=json.loads((art/"resolved_config.json").read_text())
ctl=previous["native"]["effective_solver_settings"]["integration"]
growth_limit=min(ctl["grow_below_fraction"],ctl["max_gap_field_change_fraction"])
assert growth_limit==0.001 and ctl["enforce_max_gap_field_change"] is False
assert ctl["gap_field_atol_V_m"] is None
phase={}
for name,subset in (("initial_off",[r for r in attempts if r["simulated_time_s"]<10.]),
                    ("charging",[r for r in attempts if r["simulated_time_s"]>=10.])):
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
    print("RPC138_PHASE "+json.dumps({"phase":name,**phase[name]},allow_nan=False),flush=True)
with np.load(art/"final_pair.npz",allow_pickle=False) as data:
    r,c=data["reference_V"],data["correction_V"]
    assert np.array_equal(r+c,data["rounded_V"])
    assert flat((r,c))
    assert np.array_equal(data["fixed_V"],[0.,2000.])
    assert float(data["flux_Hz_cm2"])==0.
    assert float(data["times_s"][-1])==previous["native"]["time_s"]
summary={"solver_calls":0,"current_samples":records,"impulse":impulse,"phases":phase,
         "all_sample_certificates_pass":all(r["free_pass"] and r["terminal_pass"] and r["energy_pass"] for r in records)
               and impulse["free_pass"] and impulse["terminal_pass"],
         "scope":"retained samples only; no new electrical solve, no full-cycle independent certificate",
         "timing_limitation":"native implicit advance telemetry aggregates linear work; no per-factorization or deposition timing attribution"}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC138_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
