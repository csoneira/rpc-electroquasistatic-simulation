# RPC EQS continuation: production consolidation

## Checkpoint RPC-042, 2026-12-09
- Repository csoneira/rpc-electroquasistatic-simulation, branch audit/rpc-eqs-scientific, draft PR #34 against main. No merge authorized. Initial main c91398a3f3bf2dc5fe909997a5750cc9742ee7a4.
- User direction: prioritize coherent proposals, transparent commented modular code and production readiness; finish only key validations, no open-ended solver expansion. AGENTS.md is authoritative.
- Active ledger: [release readiness](docs/release/READINESS.md), [proposal register](docs/release/PROPOSALS.md), [architecture map](docs/release/ARCHITECTURE.md). Historical full continuation RPC-001–041 archived verbatim in [docs/audit/CONTINUATION_RPC001_RPC041.md](docs/audit/CONTINUATION_RPC001_RPC041.md); individual reports remain in docs/audit. This short file controls current ownership and next work.
- RPC-041 reviewed at 07b58f52afaebd3fd9f367067cb5b2296f5a0518; only CONTINUATION.md and docs/audit/RPC-041.md changed since ae1aa830. Starting CI 48264983270/48264991429 and evidence CI 48266722377/48266733517 success. Regression baseline 471 passing tests. Simulation input digest bac2af6bf383fe66e35426111f73012a06e476aaa21838e0148c59f418b0e8bf.
- RPC-041 exact RPC-040 seed verified; 500..9999 s split segment completed 98 accepted/0 rejected/0 errors in 23.6 s, 294 solves all 2 Newton iterations, dt .002/.336/500 s min/median/max. Mean active voltage 1915.1276 V and positive source 3.7667256e-8 A at 500/pre-off1000, source zero at post-off, exact split continuity and [0,0] C event impulse. At 9999 mean 1999.9916 V, free DC residual 1.06e-14 A, terminal DC approx +/-3.543e-12 A. Integrated terminal charge balance active 0 and dark 8.89e-15 relative. Correction changed .104433 V from 500 to pre-off1000; no independent per-half-step dynamic certificate or measured equilibrium. Native field temporal/hard excursion checks disabled. Durable source /home/csoneira/rpc-eqs-audit-artifacts/rpc041-UZoM7OfN/segment/segment_point.
- RPC-042 changes documentation and Makefile help only, no physics/config/solver change. New release priority, catalog classification, corrected mixed-dimension budget docs and archived history. No deleted proposal or historical data. Execution evidence is in [docs/audit/RPC-042.md](docs/audit/RPC-042.md).

## Active local execution packet RPC-042
Status: BLOCKED after execution. Parent code checkpoint `07b58f52afaebd3fd9f367067cb5b2296f5a0518`; executed at `826352e08028501aa2f54713da6670a021f3c187`. R0 plan-only census completed successfully (29/29); R1 shutdown impulse certificate passed but the first post-event solver attempt failed. See the RPC-042 execution handover below and [docs/audit/RPC-042.md](docs/audit/RPC-042.md). The simulation input digest matched. Only docs/audit/RPC-042.md and CONTINUATION.md were changed for evidence. No source, tests, proposals, production settings, tolerances, or release docs were changed locally. No retry, ramp, resume, extra evolution, broad 3D or analysis was performed. Next owner: CHATGPT.

### A. HV shutdown (R1)
Continue from exact RPC-041 final split pair physical 9999 s to 11000 s, local 0..1001 s, HV/flux initial 1/0, sole native HV-off event local1 (physical10000). Native dt_initial reset (seeded segment not exact resume). Native time controls and existing split settings unchanged. Retain snapshots local 0,1,2,1001 and enable terminal reaction recording as RPC-041. Capture pre/post split state and independently evaluate realized capacitive charge impulse on original graph, existing strict local certificate (rtol1e-6, atol1e-30 C), terminal charge and prescribed values. No flux or deposition. Final split pair authoritative, rounded snapshots lossy. Existing split startup remains separate; no new algorithm if shutdown fails. If failure record stage, source exception, timing, event pre-state and any post-state, no retry. If usable clean wall stop retain checkpoint and actual progress.

Save this temporary runner as "$run_root/shutdown.py" outside Git. Source APIs are those exercised by RPC-041, with actual capacitive jump and terminal recorder contracts inspected. Use exact prior hashes. 
```python
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import sys
import numpy as np
from scipy.sparse import triu
from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.backends.serialization import jsonable
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
from mrpc_sim.shared.operations import OperationSchedule, OperationEvent
from mrpc_sim.shared.execution_environment import git_revision
from mrpc_sim.shared.payload_integrity import verify_point_payloads, sha256_file
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, SplitEQSSolver
from mrpc_sim.storage.result_store import save_point_result
from mrpc_sim.storage.timing_log import ExecutionTimingLog, simulation_code_digest

root=Path(sys.argv[1]).resolve()
assert not root.exists()
root.mkdir(parents=True)
prior=Path("/home/csoneira/rpc-eqs-audit-artifacts/rpc041-UZoM7OfN/segment/segment_point")
checks={
    "manifest.json":"b3b7e5b66ef9249d0f11467f417ee4834909c473bb650cc8c73f6db3fd61f482",
    "final_state.npz":"8eeb0f752ee5b2e7c6db5e03e1b4376bb0625c462b41301545e229ce9756bd67",
    "snapshots.npz":"3a126a6f04be8248cdfc442ed629369c3f7b1689db008be87d883512463ac78e",
    "diagnostics.npz":"b998fcc32e2d69626a0b65493ede15bb6ec5bedbfcfed0d3ddaea587c470f116",
}
for name,d in checks.items():
    assert sha256_file(prior/name)==d,name
manifest=json.loads((prior/"manifest.json").read_text())
verify_point_payloads(prior,manifest)
digest="bac2af6bf383fe66e35426111f73012a06e476aaa21838e0148c59f418b0e8bf"
assert simulation_code_digest()==manifest["simulation_input_digest"]==digest
ex=manifest["execution"]
assert ex["completed"] and ex["stop_reason"]=="fixed_time_reached"
assert ex["end_time_s"]==9499. and ex["supersteps"]==98
assert ex["initial_seed_provenance"]["physical_time_offset_s"]==500.
assert [(e["time_s"],e["hv_scale"],e["flux_scale"]) for e in ex["applied_operation_events"]]==[(500.,1.,0.)]
plan=build_proposal_plan(Path("configs/specific/proposals"),
    "disk_spacer_active_solver_assessment",
    abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
assert len(plan.region.points)==1 and plan.stop_policy==FixedTimeStop(11000.)
p=plan.region.points[0]
assert p.point_id=="disk_spacers_direct__p0001" and p.cfg["hv_feed"] is not None
assert [(e.time_s,e.hv_scale,e.flux_scale) for e in plan.operation_schedule.events]==[
    (10.,1.,None),(100.,None,1.),(1000.,None,0.),(10000.,0.,None)]
cfg=deepcopy(p.cfg)
assert cfg["temporal2d"]["newton"].get("potential_representation","absolute")=="absolute"
cfg["temporal2d"]["newton"]["potential_representation"]="split"
assert jsonable(cfg)==manifest["point"]["cfg"]
simulation=SlowRPCSimulation(replace(p,cfg=cfg))
m=simulation.model
with np.load(prior/"final_state.npz",allow_pickle=False) as raw:
    for name,value in backend_for_dimension("2D").primitive_spatial_arrays(m).items():
        np.testing.assert_array_equal(raw[name],value)
    state=SplitVoltageState.from_stored(raw)
    assert state is not None
    old=raw["potential_V"].copy()
assert m.N==4680 and len(m.fixed_idx)==2
m.apply_operations(hv_scale=1.,flux_scale=0.,potential_V=None)
assert np.array_equal(state.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(state.correction_V[m.fixed_idx]) and not np.any(m.local_flux_Hz_cm2)
def metrics(s):
    solver=SplitEQSSolver(m)
    g=solver.geometry
    area=np.asarray(g.patch_area_m2)
    active=(area>0)&~np.asarray(g.blocked_columns,dtype=bool)
    f=np.asarray(solver.fields(s)).reshape(area.shape)
    dep=m.deposition_from_gap_fields(f)
    assert not np.any(dep.current_A)
    R,_=solver.g.balance(solver.g.drops(s))
    return {"mean_gap_voltage_V":float(np.sum(f[active]*area[active])/area[active].sum()*m.gap),
        "active_field_inf_V_m":float(np.max(np.abs(f[active]))),
        "dc_free_inf_A":float(np.max(np.abs(R[m.free_idx]))),
        "dc_fixed_A":R[m.fixed_idx].astype(float).tolist(),
        "fixed_V":m.fixed_V.tolist()}
initial=metrics(state)
np.testing.assert_allclose(initial["mean_gap_voltage_V"],1999.9916,rtol=1e-5,atol=0.)
event={}
original=m.apply_operations
def store_state(name,s):
    np.savez(root/name,potential_reference_V=s.reference_V,
        potential_correction_V=s.correction_V,potential_V=s.rounded_potential_V())
def observed(*,hv_scale,flux_scale,potential_V=None):
    if potential_V is None:
        return original(hv_scale=hv_scale,flux_scale=flux_scale,potential_V=None)
    assert isinstance(potential_V,SplitVoltageState)
    assert hv_scale==flux_scale==0. and not event
    before=potential_V
    event["before"]=metrics(before)
    store_state("hv_off_before.npz",before)
    print("HV_OFF_BEFORE",json.dumps(event["before"]),flush=True)
    after=original(hv_scale=hv_scale,flux_scale=flux_scale,potential_V=before)
    assert isinstance(after,SplitVoltageState)
    store_state("hv_off_after.npz",after)
    event["after"]=metrics(after)
    assert not np.any(m.fixed_V) and not np.any(after.reference_V[m.fixed_idx])
    assert not np.any(after.correction_V[m.fixed_idx])
    # Independent evaluation of the same discrete C graph, not a new discretization.
    edges=triu(m.C,k=1,format="coo")
    keep=edges.data<0
    u,v=edges.row[keep],edges.col[keep]
    ref=after.reference_V.astype(np.longdouble)-before.reference_V
    corr=after.correction_V.astype(np.longdouble)-before.correction_V
    q=-edges.data[keep].astype(np.longdouble)*((ref[u]-ref[v])+(corr[u]-corr[v]))
    Q=np.zeros(m.N,dtype=np.longdouble)
    scale=np.zeros_like(Q)
    np.add.at(Q,u,q); np.add.at(Q,v,-q)
    np.add.at(scale,u,np.abs(q)); np.add.at(scale,v,np.abs(q))
    limit=1e-30+1e-6*scale[m.free_idx]
    event["impulse"]={"free_inf_C":float(np.max(np.abs(Q[m.free_idx]))),
        "normalized_free_max":float(np.max(np.abs(Q[m.free_idx])/limit)),
        "fixed_C":Q[m.fixed_idx].astype(float).tolist(),
        "net_fixed_C":float(Q[m.fixed_idx].sum())}
    event["backend_certificate"]=jsonable(m._last_operation_timing)
    (root/"hv_off_metrics.json").write_text(json.dumps(event,indent=2)+"\n")
    print("HV_OFF",json.dumps(event,indent=2),flush=True)
    assert event["impulse"]["normalized_free_max"]<=1.
    return after
m.apply_operations=observed
schedule=OperationSchedule(events=(OperationEvent(1.,hv_scale=0.),),
    initial_hv_scale=1.,initial_flux_scale=0.)
recording=replace(plan.recording_policy,snapshot_times_s=(0.,1.,2.,1001.),
    record_terminal_reaction_history=True)
stop=WallClockStop(180.,1001.,FixedTimeStop(1001.))
provenance={"method":"RPC-041 exact stored final split pair","source_point":str(prior),
    "source_hashes":checks,"physical_time_offset_s":9999.,
    "controller_restart":"native dt_initial; not exact checkpoint resume"}
print("PLAN",json.dumps({"cfg":cfg,"schedule":schedule.as_dict(),"provenance":provenance,
    "initial":initial},default=str),flush=True)
try:
    with ExecutionTimingLog(root/"execution_timing.csv",{
        "proposal_id":plan.proposal_id,"run_id":"rpc042_shutdown",
        "point_id":p.point_id,"dimension":"2D","code_revision":git_revision(),
        "code_digest":digest,
    }) as timing:
        result=simulation.run_transient(stop_policy=stop,recording_policy=recording,
            operation_schedule=schedule,initial_potential_V=state,
            initial_state_source="provided",initial_seed_provenance=provenance,
            timing_callback=timing.write)
finally:
    m.apply_operations=original
point=save_point_result(result,root/"segment_point")
verify_point_payloads(point,json.loads((point/"manifest.json").read_text()))
final=SplitVoltageState(result.potential_reference_V,result.potential_correction_V)
np.testing.assert_array_equal(final.rounded_potential_V(),result.final_potential_V)
np.testing.assert_array_equal(result.snapshots[0.],old)
assert all(sha256_file(prior/k)==v for k,v in checks.items())
times=np.asarray(result.times_s); dt=np.asarray(result.accepted_dt_s)
h=result.terminal_reaction_history
Q=np.asarray(h["terminal_charge_C"]); I=np.asarray(h["terminal_mean_current_A"])
assert Q.shape==I.shape==(len(dt),2)
assert np.isfinite(Q).all() and np.isnan(I[dt==0]).all()
np.testing.assert_allclose(I[dt>0],Q[dt>0]/dt[dt>0,None],rtol=1e-12,atol=0.)
if result.applied_operation_events:
    assert [(e["time_s"],e["hv_scale"],e["flux_scale"]) for e in result.applied_operation_events]==[(1.,0.,0.)]
    row=(times==1.)&(dt==0)
    assert row.sum()==1 and event
    # Recorder groups ordered by nominal voltage; explicitly verify order.
    order=np.argsort(m._nominal_fixed_V)
    np.testing.assert_array_equal(h["terminal_nominal_voltage_V"],m._nominal_fixed_V[order])
    np.testing.assert_allclose(Q[row][0],np.asarray(event["impulse"]["fixed_C"])[order],
        rtol=1e-12,atol=1e-30)
    assert not np.any(m.fixed_V)
else:
    assert result.end_time_s<1. and not event
print("RESULT",json.dumps({"completed":result.completed,"reason":result.stop_reason,
    "physical_end_s":9999.+result.end_time_s,"supersteps":result.supersteps,
    "final":metrics(final),"events":result.applied_operation_events,
    "integrated_terminal_charge_C":Q.sum(axis=0).tolist(),
    "max_row_terminal_charge_sum_C":float(np.max(np.abs(Q.sum(axis=1))))},indent=2),flush=True)
if result.completed:
    assert result.end_time_s==1001. and result.stop_reason=="fixed_time_reached"
    np.testing.assert_array_equal(result.snapshots[1001.],result.final_potential_V)
else:
    assert result.stop_reason=="wall_clock_limit_reached" and result.resume_checkpoint is not None
```

Compile and invoke once: `"$PY" -m py_compile "$run_root/shutdown.py"`; `timeout 240s "$PY" "$run_root/shutdown.py" "$run_root/shutdown" >"$run_root/shutdown.log" 2>&1`. Record actual status. Postcheck as RPC-041: verify hashes, primitive arrays, exact pre/post pair, local normalized charge, terminal impulse and integrated accounting, zero deposition, actual final fixed voltage, field relaxation/DC residual, adaptive error and enabled criteria, timing and RSS. Do not claim final zero field unless verified, or dynamic independent certificate without half steps. If event fails, no retry; preserve actual diagnostics.

### B. Catalog census (R0, no evolution)
Use the real CLI for each of the 29 proposal definitions, with all dimensions and explicit fresh output path under durable run_root that must not be created. Preserve stdout/stderr per proposal. Run one bounded pass, e.g. temporary Python subprocess loop:
```python
from pathlib import Path
import subprocess, sys, json
root=Path(sys.argv[1])
root.mkdir(parents=True,exist_ok=False)
rows=[]
for file in sorted(Path("configs/specific/proposals").glob("*/proposal.json")):
    p=json.loads(file.read_text())
    pid=p["proposal_id"]
    out=root/(pid+"_must_not_exist")
    cmd=[sys.executable,"software/orchestration/run_proposal.py","--proposal",pid,
        "--dimension","all","--plan-only","--output",str(out)]
    try:
        run=subprocess.run(cmd,capture_output=True,text=True,timeout=20)
        log=run.stdout+"\nSTDERR\n"+run.stderr
        rc=run.returncode
    except subprocess.TimeoutExpired as e:
        log=str(e)
        rc=124
    (root/(pid+".log")).write_text(log)
    assert not out.exists(),f"plan-only unexpectedly created {out}"
    rows.append({"proposal_id":pid,"exit":rc,"summary":[line for line in log.splitlines()
        if line.startswith(("proposal:","dimension:","fixed experiments:","stop:","  WARNING:"))],
        "post_analysis":p.get("post_analysis")})
    (root/"census.json").write_text(json.dumps(rows,indent=2)+"\n")
print("CATALOG_CENSUS",len(rows),sum(row["exit"]==0 for row in rows),flush=True)
```
Save as census.py; `timeout 180s "$PY" "$run_root/census.py" "$run_root/census" >"$run_root/census.log" 2>&1`. No repeats on timeout; retain partial rows. Review actual logs and proposal definitions: point counts/dimensions, scope warnings, physical vs computational setup paths, stop and schedules, requested outputs, specific analysis hook paths exist (read only; if hook absent state common-only). Report errors explicitly, no repair or removal locally. Compare with initial register; flag overlapping scientific families and unintended inherited settings only where supported, do not infer equivalence merely from names. Inspect architecture/documentation links and Makefile help by read-only checks, no broad test run required beyond CI for this docs checkpoint.

### Handover
Execution is complete. See the RPC-042 execution handover below and [docs/audit/RPC-042.md](docs/audit/RPC-042.md) for the actual status and evidence. Do not repeat this packet. Next owner CHATGPT.

## RPC-042 execution handover

- Tested checkpoint `826352e08028501aa2f54713da6670a021f3c187`; the starting audit-branch HEAD matched the remote before publication. Starting-head CI runs `48268404323` and `48268421287` passed. Simulation input digest matched RPC-041: `bac2af6bf383fe66e35426111f73012a06e476aaa21838e0148c59f418b0e8bf`.
- R1 is **BLOCKED**: the exact RPC-041 final split pair was hash- and payload-verified. The physical 10000 s HV-off event passed its strict local capacitive impulse check (normalized free residual `4.618386344871364e-4`), but the first post-event `dt=0.002 s` solve raised `split EQS stagnated before physical current balance; normalized error=7.8102e+07`. No retry; 9 accepted pre-event supersteps and event diagnostics were retained.
- R0 is **EXECUTED**: all 29 proposal definitions completed plan-only for all dimensions (545 points: 337 2D and 208 3D), all return codes 0; no output sentinel was created. Four declared closure/LUT domain warnings and one proposal-register ID inconsistency are documented in the report. Shared setup paths are recorded without inferring model equivalence.
- Durable evidence and checksum inventory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc042-Pjph89xq/`; `SHA256SUMS` digest `72a39d806ac02f9e0f6bb4169dc9419d85ae4a1d9823de0898b84cb79192d2ba`. Full quantitative results, commands, limitations, and critical hashes: [docs/audit/RPC-042.md](docs/audit/RPC-042.md).
- Only `docs/audit/RPC-042.md` and `CONTINUATION.md` are authorized for the evidence commit. No source/config/test changes, retries, or main-branch changes. Overall packet **BLOCKED** because R1 failed; R0 evidence remains valid. Next responsible agent: **CHATGPT** to review the reproduced solver failure and select any further bounded work.
