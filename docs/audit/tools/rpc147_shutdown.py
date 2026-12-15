"""RPC-147: independent exact integer certification of all native advances."""
import hashlib
import json
from pathlib import Path
from fractions import Fraction
from collections import Counter
import sys
import math
from time import perf_counter
import numpy as np
from scipy import sparse
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, SplitEQSSolver
from mrpc_sim.backends.serialization import jsonable

root,out=map(Path,sys.argv[1:3])
prior=Path.home()/"rpc-eqs-audit-artifacts"
art=prior/"rpc142-2026-12-15_16-02-36"
expected={
    "final_pair.npz":"cb19c6bee57562d7aa592e91c76d64bd700a2af30609b88d84e68d54b98c93d1",
    "network_identity.npz":"0684cfbbfa06d6f3a1d44f49ba6555585e2394042446ccbc6c0f4a342c5c8a63",
    "resolved_config.json":"682ac52c9d41ff05faa09b8da678e00cd8403e9deb617df60832de97d81e1279",
    "shutdown_summary.json":"99e2b956f32139483a675a03f3a898a8cf88a026c1b626d7446162a561a61a06",
    "timing.jsonl":"81e88a7d9ee56b10e649b27f0468249cbf3f0f660dd6def76703b9cc10cf432b",
    "trajectory_manifest.json":"ed3fa0a2f4498929575459186cae1c77a1793f470089cbc8fbb98d798250d620",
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
assert previous["failure"] is None and previous["full_cycle_completed"] and previous["reproduction_pass"]
manifest=json.loads((art/"trajectory_manifest.json").read_text())
assert len(manifest)==1266 and set(manifest)=={p.name for p in art.glob("*.npz")}
for name,expected_hash in manifest.items():
    assert Path(name).name==name
    assert hashlib.sha256((art/name).read_bytes()).hexdigest()==expected_hash,name
assert {f"advance_{i:06d}.npz" for i in range(1,1243)}<set(manifest)
sample_summary=prior/"rpc141-2026-12-15_15-58-11"/"shutdown_summary.json"
assert hashlib.sha256(sample_summary.read_bytes()).hexdigest()=="d46e8b36fb9db41e8ce328b97eb960070c503ba50a532a8df2e8b0875dac816a"
prior_checks=json.loads(sample_summary.read_text())
assert prior_checks["all_sample_certificates_pass"]
prior_by_id={r["id"]:r for r in prior_checks["current_samples"]}
assert len(prior_by_id)==30
print("RPC147_INPUTS verified 9 primary hashes and 1266 manifest entries",flush=True)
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
# Every binary64 input is an exact dyadic rational. For each array group
# choose a shared power-of-two denominator, then use Python integers.
# Only telemetry is rounded to float; acceptance comparisons are integers
# or Fraction scalars. No longdouble cancellation or solver residual reuse.
Q=lambda x:Fraction.from_float(float(x))
def dyadic(*arrays):
    ratios=[]
    den=1
    for arr in arrays:
        assert arr.dtype==np.float64 and np.all(np.isfinite(arr))
        rr=[v.as_integer_ratio() for v in arr.tolist()]
        ratios.append(rr)
        den=max(den,max((d for _,d in rr),default=1))
    return den,[[p*(den//d) for p,d in rr] for rr in ratios]

def edge_list(name):
    matrix=sparse.load_npz(matrix_paths[name][0])
    assert matrix.shape==(n,n) and (matrix!=matrix.T).nnz==0
    e=sparse.triu(matrix,k=1,format="coo")
    assert np.all(np.isfinite(e.data)) and np.all(e.data<=0)
    mask=e.data<0
    den,(w,)=dyadic(np.asarray(-e.data[mask],dtype=np.float64))
    return den,list(zip(e.row[mask].tolist(),e.col[mask].tolist(),w))
DC,ce=edge_list("C")
DG,ge=edge_list("G")
grouped=[(i,j) for i,j,w in ge if w>=DG]
assert len(grouped)==277 and len({x for edge in grouped for x in edge})==184
free=free.tolist()
fixed=fixed.tolist()
def pair(data,prefix):
    r,c=data[prefix+"_reference_V"],data[prefix+"_correction_V"]
    assert r.shape==c.shape==(n,) and r.dtype==c.dtype==np.float64
    assert np.all(np.isfinite(r)) and np.all(np.isfinite(c))
    return r,c
def same(a,b):
    return all(np.array_equal(x,y) for x,y in zip(a,b))
def flat(p):
    return all(p[0][i]==p[0][j] for i,j in grouped)
def volts(old,new):
    D,(r0,c0,r1,c1)=dyadic(*old,*new)
    p0=[r+c for r,c in zip(r0,c0)]
    p1=[r+c for r,c in zip(r1,c1)]
    return D,p0,p1
def check_rows(balance,scale,L,atol,rtol):
    an,ad=float(atol).as_integer_ratio()
    rn,rd=float(rtol).as_integer_ratio()
    factor=ad*rd
    floor=an*L*rd
    slope=rn*ad
    worst=-1.
    failed=0
    for i in free:
        numerator=abs(balance[i])*factor
        limit=floor+slope*scale[i]
        failed+=numerator>limit
        ratio=numerator/limit
        if ratio>worst:
            worst=ratio
            node=i
    terminal=sum(balance[i] for i in fixed)
    tn=abs(terminal)*factor
    tl=floor+slope*sum(scale[i] for i in fixed)
    return {"free_pass":failed==0,"failed_rows":failed,"worst_node":node,
            "max_free_ratio":worst,"terminal_pass":tn<=tl,"terminal_ratio":tn/tl,
            "terminal_values":[float(Fraction(balance[i],L)) for i in fixed]}
def add(balance,scale,i,j,q):
    balance[i]+=q
    balance[j]-=q
    s=abs(q)
    scale[i]+=s
    scale[j]+=s

def exact_advance(old,new,dt,source):
    D,p0,p1=volts(old,new)
    ds,(src,)=dyadic(source)
    tn,td=dt.as_integer_ratio()
    assert tn>0
    gden=DG*D
    cden=DC*D*tn
    L=math.lcm(gden,cden,ds)
    gf,cf,sf=L//gden,(L//cden)*td,L//ds
    balance=[0]*n
    scale=[0]*n
    jnum=0
    enum=0
    nnum=0
    for i,j,g in ge:
        drop=p1[i]-p1[j]
        add(balance,scale,i,j,g*drop*gf)
        jnum+=g*drop*drop
    for i,j,c in ce:
        d0=p0[i]-p0[j]
        d1=p1[i]-p1[j]
        delta=d1-d0
        add(balance,scale,i,j,c*delta*cf)
        enum+=c*delta*(d1+d0)
        nnum+=c*delta*delta
    for i,s in enumerate(src):
        q=s*sf
        balance[i]-=q
        scale[i]+=abs(q)
    assert sum(balance)==-sum(src)*sf
    check=check_rows(balance,scale,L,1e-18,1e-8)
    dU=Fraction(enum,2*DC*D*D)
    loss=Fraction(nnum,2*DC*D*D)
    joule=Fraction(jnum*tn,DG*D*D*td)
    work=Fraction(tn*sum(p1[i]*balance[i] for i in fixed),td*D*L)
    source_work=Fraction(tn*sum(p*s for p,s in zip(p1,src)),td*D*ds)
    defect=dU+loss+joule-work-source_work
    denom=abs(dU)+loss+joule+abs(work)+abs(source_work)
    rel=abs(defect)/denom if denom else abs(defect)
    check.update(energy_relative_defect=float(rel),energy_pass=rel<=Q(1e-6),
                 energy_defect_J=float(defect),source_net_A=float(Fraction(sum(src),ds)))
    return check,[Fraction(tn*balance[i],td*L) for i in fixed]

def exact_impulse(old,new):
    D,p0,p1=volts(old,new)
    L=DC*D
    balance=[0]*n
    scale=[0]*n
    for i,j,c in ce:
        add(balance,scale,i,j,c*((p1[i]-p1[j])-(p0[i]-p0[j])))
    assert sum(balance)==0
    check=check_rows(balance,scale,L,1e-30,1e-6)
    return check,[Fraction(balance[i],L) for i in fixed]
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
# Verify the accepted chain, not a concatenation of full trial and half steps.
records=[]
impulses=[]
seen_samples=[]
finite=[Fraction(0) for _ in fixed]
phase=[Fraction(0) for _ in fixed]
impulse_total=[Fraction(0) for _ in fixed]
reaction_error_max=0.
charge_error_max=0.
events=(10.,100.,1000.,10000.)
settings=((0.,0.),(1.,0.),(1.,1.),(1.,0.),(0.,0.))
common_times=tuple(float(t) for t in plan.recording_policy.snapshot_times_s)
epoch=0
model.apply_operations(hv_scale=0.,flux_scale=0.)
observer=SplitEQSSolver(model)
with np.load(art/"sample_00000_at.npz",allow_pickle=False) as d:
    chain=(d["reference_V"].copy(),d["correction_V"].copy())
    assert np.all(chain[0]==0.) and np.all(chain[1]==0.)
def sample(t,side,state):
    global charge_error_max
    label=f"sample_{int(t):05d}_{side}"
    assert label not in seen_samples
    with np.load(art/f"{label}.npz",allow_pickle=False) as d:
        assert float(d["time_s"])==t
        assert same(state,(d["reference_V"],d["correction_V"]))
        assert np.array_equal(d["fixed_V"],model.fixed_V)
        assert float(d["flux_Hz_cm2"])==model.flux_Hz_cm2
        for key,vals in (("finite_terminal_charge_C",finite),("phase_terminal_charge_C",phase),
                         ("impulse_terminal_charge_C",impulse_total)):
            # Compare exact integrated current/impulse accounting to the
            # recorded numerical quadrature. Report difference, not a new
            # acceptance tolerance on solver output.
            err=max(abs(float(v)-float(x)) for v,x in zip(vals,d[key]))
            charge_error_max=max(charge_error_max,err)
    seen_samples.append(label)

sample(0.,"at",chain)
started=perf_counter()
failure=None
count_prior=0
with (out/"certificates.jsonl").open("w",encoding="utf-8",buffering=1) as log:
    for k,row in enumerate(attempts,1):
        start=float(row["simulated_time_s"])
        dt=float(row["dt_s"])
        assert row["step_index"]==k and dt>0
        assert abs(start-(0. if k==1 else float(attempts[k-2]["simulated_time_s"])+float(attempts[k-2]["dt_s"])))<=1e-10
        if epoch<len(events) and abs(start-events[epoch])<=1e-10:
            with np.load(art/f"operation_{epoch+2:03d}.npz",allow_pickle=False) as d:
                before,after=pair(d,"before"),pair(d,"after")
                assert same(before,chain) and flat(before) and flat(after)
                hv,flux=settings[epoch+1]
                assert np.array_equal(d["old_fixed_V"],model.fixed_V)
                assert np.array_equal(d["new_fixed_V"],model.nominal_fixed_V*hv)
                assert float(d["hv_scale"])==hv and float(d["flux_scale"])==flux
                assert np.array_equal(before[0][fixed],d["old_fixed_V"])
                assert np.array_equal(after[0][fixed],d["new_fixed_V"])
                assert np.all(before[1][fixed]==0.) and np.all(after[1][fixed]==0.)
                check,q=exact_impulse(before,after)
                check.update(time_s=events[epoch],flux_only=epoch in (1,2),pair_unchanged=same(before,after))
                impulses.append(check)
                assert check["free_pass"] and check["terminal_pass"]
                assert epoch not in (1,2) or (check["pair_unchanged"] and all(v==0 for v in q))
                impulse_total[:]=[a+b for a,b in zip(impulse_total,q)]
                phase[:]=[Fraction(0) for _ in fixed]
                chain=after
            epoch+=1
            model.apply_operations(hv_scale=hv,flux_scale=flux)
            observer=SplitEQSSolver(model)
            sample(events[epoch-1],"post",chain)
        if epoch<len(events):
            assert start<events[epoch] and start+dt<=events[epoch]+1e-10
        first=None
        for pos,(ident,stage) in enumerate(zip(row["observed_advance_ids"],row["details"]["implicit_advances"])):
            if perf_counter()-started>=210.:
                failure={"kind":"wall_budget","next_id":ident}
                break
            assert ident==3*k-2+pos
            with np.load(art/f"advance_{ident:06d}.npz",allow_pickle=False) as data:
                before,after=pair(data,"before"),pair(data,"after")
                assert same(before,chain if pos<2 else first)
                assert flat(before) and flat(after) and np.array_equal(before[0],after[0])
                assert np.array_equal(data["fixed_V"],model.fixed_V)
                assert np.array_equal(before[0][fixed],model.fixed_V) and np.array_equal(after[0][fixed],model.fixed_V)
                assert np.all(before[1][fixed]==0.) and np.all(after[1][fixed]==0.)
                assert float(data["flux_Hz_cm2"])==model.flux_Hz_cm2
                h=float(data["dt_s"])
                assert h==stage["dt_s"]==(dt if pos==0 else dt/2)
                field=observer.fields(SplitVoltageState(*after))
                assert np.array_equal(field,data["gap_field_V_m"])
                source=np.asarray(model.deposition_from_gap_fields(field).current_A)
                assert source.shape==(n,) and source.dtype==np.float64 and np.all(np.isfinite(source))
                assert np.array_equal(source,data["deposition_current_A"])
                assert bool(np.any(source!=0.))==bool(model.flux_Hz_cm2)
                check,q=exact_advance(before,after,h,source)
                check.update(id=ident,stage=stage["stage"],epoch=epoch+1,dt_s=h)
                if ident in prior_by_id:
                    expected_check=prior_by_id[ident]
                    for key in ("max_free_ratio","terminal_ratio","energy_relative_defect"):
                        assert math.isclose(check[key],expected_check[key],rel_tol=1e-12,abs_tol=0.),(ident,key)
                    count_prior+=1
                reaction_error_max=max(reaction_error_max,max(abs(v-float(data["reaction_A"][i])) for v,i in zip(check["terminal_values"],fixed)))
                records.append(check)
                log.write(json.dumps(check,allow_nan=False)+"\n")
                if not (check["free_pass"] and check["terminal_pass"] and check["energy_pass"]):
                    failure={"kind":"certificate","id":ident,"check":check}
                    break
                if pos==1:
                    first=after
                if pos>0:
                    finite[:]=[a+b for a,b in zip(finite,q)]
                    phase[:]=[a+b for a,b in zip(phase,q)]
                if pos==2:
                    chain=after
        if failure is not None:
            break
        matches=[t for t in common_times if abs(t-(start+dt))<=1e-10]
        if matches:
            assert len(matches)==1
            t=matches[0]
            sample(t,"pre" if t in events else "at",chain)
        if k%50==0:
            print("RPC147_PROGRESS "+json.dumps({"supersteps":k,"advances":len(records),"elapsed_s":perf_counter()-started}),flush=True)
completed=failure is None and len(records)==1242 and epoch==4
if completed:
    assert count_prior==30 and seen_samples==previous["sample_labels"]
    with np.load(art/"final_pair.npz",allow_pickle=False) as d:
        assert same(chain,(d["reference_V"],d["correction_V"]))
        assert np.array_equal(d["fixed_V"],[0.,0.]) and float(d["flux_Hz_cm2"])==0.
def peak(key):
    if not records:
        return None
    row=max(records,key=lambda r:r[key])
    return {"id":row["id"],"value":row[key]}
summary={"completed":completed,"failure":failure,"solver_calls":0,"certified_advances":len(records),
         "prior_exact_samples_reproduced":count_prior,"stage_counts":dict(Counter(r["stage"] for r in records)),
         "max_free_ratio":peak("max_free_ratio"),"max_terminal_ratio":peak("terminal_ratio"),
         "max_energy_relative_defect":peak("energy_relative_defect"),"impulses":impulses,
         "max_stored_reaction_difference_A":reaction_error_max,
         "max_stored_integrated_charge_difference_C":charge_error_max,
         "finite_terminal_charge_C":[float(x) for x in finite],
         "impulse_terminal_charge_C":[float(x) for x in impulse_total],
         "sample_labels":seen_samples,"all_certificates_pass":completed and all(r["free_pass"] and r["terminal_pass"] and r["energy_pass"] for r in records),
         "scope":"all native baseline trials and accepted half advances, exact integer arithmetic; not refined trajectories or independent microscopic closure"}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC147_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
