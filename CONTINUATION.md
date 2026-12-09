# RPC EQS continuation: production consolidation

## Checkpoint RPC-044, 2026-12-09
- Repository csoneira/rpc-electroquasistatic-simulation, branch audit/rpc-eqs-scientific, draft PR #34, no merge. AGENTS.md authoritative. Release ledger [READINESS](docs/release/READINESS.md), [PROPOSALS](docs/release/PROPOSALS.md), [ARCHITECTURE](docs/release/ARCHITECTURE.md). Historical RPC-001–041 continuation archived verbatim; RPC-042/043 reports in docs/audit.
- Reviewed RPC-043 evidence 2ddbac0cef577596549dda372e987db7f99982be; only CONTINUATION.md and docs/audit/RPC-043.md since f6009e8. Starting CI 48273124837/48273135597 success, 476 passed/4 warnings in 57.89 s; evidence CI 48277840616/48277854003 success. Local 12 passed 2.82 s, analyzer compile passed, no simulations. Input digest bac2af6bf383fe66e35426111f73012a06e476aaa21838e0148c59f418b0e8bf. R5 active analyzer correction verified synthetically, remaining consumers open. 
- R0 family review: LIP 107 points, eight same cfg/numerical policy with 20 vs300 s horizon and different outputs/analyzers; keep separate short protocol, 5 MΩ/square seven-rate baseline and 1/100 extension; HADES-70 independent. Passive/domain matched central 2D depths 4/12/24 mm after backend normalization, separate 14 mm point, distinct IDs/hooks; 3D width0 vs2 discrepancy remains (rpc_world skips zero-width projected regions; 3D geometry uses explicit centers/diameter; no final map equivalence established). Active disk restricted DOMAIN central vs base full domain not duplicates. Register updated with actual findings. No config edits. Full retained family evidence /home/csoneira/rpc-eqs-audit-artifacts/rpc043-f6009e8-20261209/resolved_family_comparison.json SHA b13652b0baf83d7abd5e9a6c75b8bfbe48b221f529ba87b08b59fb79b010bcb4.
- R1 abrupt shutdown RPC-042: strict free charge impulse passed normalized 4.6184e-4; post-jump DC residual1.19355e10 A; first dt.002 split advance stagnated normalized error7.8102e7. Not a complete transient. User now authorizes bounded progressive HV-off/on verification and default adoption if successful. Existing direct-electrode Abbrescia physical_program has 100 smoothstep increments/10 s per switching event, two full cycles verified RPC-028. Prior RPC021 finite-feed staircase alone did not establish active operation; current split constant-HV active formulation verified RPC037–041. No guarantee smooth split switching works; test only shutdown first. R1 reopened, R2 conditional; no production defaults changed before evidence. No new solver or configuration syntax. Source verified OperationSchedule events piecewise constant, adaptive resets dt after each event, split capacitive jump retains separate components. 
- User priority remains proposal cleanup, transparent modular architecture, finite release gates. RPC-044 did not validate post-event relaxation; no ramp expansion is authorized by its result. No merge or release publication. Next responsible agent: CHATGPT.

## Active local execution packet RPC-044
Status: **BLOCKED** (executed 2026-12-09; see [RPC-044 evidence](docs/audit/RPC-044.md)). The isolated runner compiled successfully. The one authorized seeded run exited 1 after the first HV setpoint event at physical 10000.1 s; the subsequent `dt=0.002 s` split EQS attempt raised `RuntimeError: split EQS did not converge; normalized current error=4.95976e+07`. Ten pre-event supersteps were accepted. The first event's discrete-graph impulse check passed with normalized maximum 0.0625793454564912; post-event free-node DC residual was 3556771.6905813296 A. No retry, resume, or solver advance was made. Before/after split-state arrays, metrics, timing and full log remain under `/home/csoneira/rpc-eqs-audit-artifacts/rpc044-b3d2f2d-20261209/`; the report records hashes and commands. Tested checkpoint `b3d2f2d980e13afbab9e794d18476ed42a0a010f`; starting-checkpoint CI runs 48278763539 and 48278775187 passed. No source, tests, production configuration, or physical parameters changed. Next responsible agent: **CHATGPT** to assess this failure and define any next bounded action.

Parent code checkpoint 2ddbac0cef577596549dda372e987db7f99982be; tested head is commit adding packet and release docs. Only docs changed, simulation input digest unchanged. One seeded smoothstep HV-off segment, from exact RPC-041 final split pair at physical 9999 s to original 11000 s. Start ramp at 10000 s, first setpoint at 10000.1 s, last at 10010 s. Cubic S(u)=3u²−2u³, HV scale 1−S(k/100), k=1..100, time local 1+k/10 s. Nominal 2000 V, first decrement 0.596 V, max decrement 29.996 V. Keep flux zero, original copper conductivity/mesh/materials/closure, same split numerical controls and native dt_initial. Compare to RPC042 abrupt event (same exact seed, but distinct prescribed waveform). No change to physical cfg except copied split representation identical to prior seed; explicit local OperationSchedule as separate diagnostic segment. No rebase, tolerance adjustments or new solver. This is a staircase approximation to a smooth phenomenological waveform, not continuous boundary forcing or measured waveform. Duration chosen to match prior direct validation, not fitted. No native full-cycle or turn-on yet, no 200 interval test, no extra simulation, no retries/resume.
Use detached sparse worktree and durable unique directory $HOME/rpc-eqs-audit-artifacts per archived RPC-040; existing venv. Preflight <=60 s, wall policy 180 s / outer timeout 240 s, read-only postcheck <=120 s. Ensure >=1 GiB free, verify actual branch/CI before execution/publication, preserve dirty original checkout, stashes, prior raw outputs, no overwrite. If missing seed/hash/digest or known CI failure stop. No local source/config/test modifications; only docs/audit/RPC-044.md and CONTINUATION.md allowed. 
Runner below is derived from actual executed RPC-042 runner, generalized to capture 100 event pairs, independent charge certificate, and terminal accounting; no solver mutation except read-only instrumentation around existing apply_operations (original called once per event, returned state unchanged). Record pre-event pair before original call, post-event pair and metrics if available. A failure at an event or subsequent step must retain exact failure details. Do not classify a wall stop before full target as full success, no automatic continuation. Capture timing for all events, solver attempts; note dt reset cost. No analyzer, no unrelated census repeat.

Save as "$run_root/smooth_shutdown.py" and run once.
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
# Finite-duration cubic smoothstep represented by 100 existing ideal events.
# Local t=1 is physical 10000 s; first increment at 10000.1 s.
events=tuple(OperationEvent(1.+k/10.,hv_scale=1.-(3*(k/100.)**2-2*(k/100.)**3))
             for k in range(1,101))
assert events[-1].time_s==11. and events[-1].hv_scale==0.
assert all(0.<=e.hv_scale<1. for e in events)
assert all(a.hv_scale>b.hv_scale for a,b in zip(events,events[1:]))
ramp_rows=[]
original=m.apply_operations
def store_state(name,s):
    np.savez(root/name,potential_reference_V=s.reference_V,
        potential_correction_V=s.correction_V,potential_V=s.rounded_potential_V())
def observed(*,hv_scale,flux_scale,potential_V=None):
    if potential_V is None:
        return original(hv_scale=hv_scale,flux_scale=flux_scale,potential_V=None)
    assert isinstance(potential_V,SplitVoltageState)
    k=len(ramp_rows)+1
    expected=events[k-1]
    assert hv_scale==expected.hv_scale and flux_scale==0.
    event={"index":k,"local_time_s":expected.time_s,
           "physical_time_s":9999.+expected.time_s,"hv_scale":hv_scale}
    before=potential_V
    event["before"]=metrics(before)
    store_state(f"ramp_{k:03d}_before.npz",before)
    print("RAMP_BEFORE",json.dumps(event),flush=True)
    after=original(hv_scale=hv_scale,flux_scale=flux_scale,potential_V=before)
    assert isinstance(after,SplitVoltageState)
    store_state(f"ramp_{k:03d}_after.npz",after)
    event["after"]=metrics(after)
    np.testing.assert_array_equal(m.fixed_V,m._nominal_fixed_V*hv_scale)
    np.testing.assert_array_equal(after.reference_V[m.fixed_idx],m.fixed_V)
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
    (root/f"ramp_{k:03d}_metrics.json").write_text(json.dumps(event,indent=2)+"\n")
    print("RAMP_EVENT",json.dumps(event),flush=True)
    assert event["impulse"]["normalized_free_max"]<=1.
    ramp_rows.append(event)
    return after
m.apply_operations=observed
schedule=OperationSchedule(events=events,
    initial_hv_scale=1.,initial_flux_scale=0.)
recording=replace(plan.recording_policy,snapshot_times_s=(0.,1.,1.1,2.,6.,11.,12.,1001.),
    record_terminal_reaction_history=True)
stop=WallClockStop(180.,1001.,FixedTimeStop(1001.))
provenance={"method":"RPC-041 exact stored final split pair","source_point":str(prior),
    "source_hashes":checks,"physical_time_offset_s":9999.,
    "controller_restart":"native dt_initial; not exact checkpoint resume",
    "switching_profile":"cubic smoothstep sampled as 100 piecewise-constant setpoints",
    "ramp_duration_s":10.,"ramp_intervals":100}
print("PLAN",json.dumps({"cfg":cfg,"schedule":schedule.as_dict(),"provenance":provenance,
    "initial":initial},default=str),flush=True)
try:
    with ExecutionTimingLog(root/"execution_timing.csv",{
        "proposal_id":plan.proposal_id,"run_id":"rpc044_smooth_shutdown",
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
applied=result.applied_operation_events
assert len(applied)==len(ramp_rows)
assert [(e["time_s"],e["hv_scale"],e["flux_scale"]) for e in applied]==[
    (e.time_s,e.hv_scale,0.) for e in events[:len(applied)]]
order=np.argsort(m._nominal_fixed_V)
np.testing.assert_array_equal(h["terminal_nominal_voltage_V"],m._nominal_fixed_V[order])
for e in ramp_rows:
    row=(times==e["local_time_s"])&(dt==0)
    assert row.sum()==1
    np.testing.assert_allclose(Q[row][0],np.asarray(e["impulse"]["fixed_C"])[order],
        rtol=1e-12,atol=1e-30)
assert np.count_nonzero(dt==0)==1+len(applied)
expected_scale=events[len(applied)-1].hv_scale if applied else 1.
np.testing.assert_array_equal(m.fixed_V,m._nominal_fixed_V*expected_scale)
np.testing.assert_array_equal(final.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(final.correction_V[m.fixed_idx])
assert not np.any(m.local_flux_Hz_cm2)
print("RESULT",json.dumps({"completed":result.completed,"reason":result.stop_reason,
    "physical_end_s":9999.+result.end_time_s,"supersteps":result.supersteps,
    "final":metrics(final),"events":result.applied_operation_events,
    "max_normalized_jump_charge_error":max((e["impulse"]["normalized_free_max"] for e in ramp_rows),default=None),
    "integrated_event_charge_C":Q[dt==0].sum(axis=0).tolist(),
    "integrated_finite_step_charge_C":Q[dt>0].sum(axis=0).tolist(),
    "integrated_terminal_charge_C":Q.sum(axis=0).tolist(),
    "max_row_terminal_charge_sum_C":float(np.max(np.abs(Q.sum(axis=1))))},indent=2),flush=True)
if result.completed:
    assert result.end_time_s==1001. and result.stop_reason=="fixed_time_reached"
    assert len(applied)==100 and not np.any(m.fixed_V)
    np.testing.assert_array_equal(result.snapshots[1001.],result.final_potential_V)
else:
    assert result.stop_reason=="wall_clock_limit_reached" and result.resume_checkpoint is not None
```

```bash
"$PY" -m py_compile "$run_root/smooth_shutdown.py"
timeout 240s "$PY" "$run_root/smooth_shutdown.py" "$run_root/shutdown" >"$run_root/smooth_shutdown.log" 2>&1
# Record actual exit status immediately; no retry.
```

Read-only postcheck: verify prior hashes unchanged, exact model/primitive arrays, schedule 100 events if completed and prefix if wall-limited, actual reached time and scales, event pair hashes and normalized impulse errors, terminal event and finite-step charges separately, zero-duration NaNs, total integrated net terminal charge relative to summed absolute charge; final split pair and fixed values, zero source, active-area weighted field/gap voltage, max magnitude, DC residual (not dynamic proof), compare same seed and actual first-event residual against RPC-042 with differing decrement explicitly noted. For failure inspect timing/log and last captured event state (no additional solve): identify physical time, event index, solver stage and dt, backend/realized charge certificate status, accepted/rejected/error count, and any available failed-iterate diagnostics. A successfully applied event alone does not demonstrate relaxation. Record all terminal impulse/mean current distinctions; no claim independent per-half-step dynamic certification. If clean wall stop retain verified checkpoint and prefix; if exception retain pre/post event pair/log/timing, no fabricated point. For completed endpoint require 100 applied events, final fixed voltages zero and actual relaxation metrics; report field and correction extrema, no assertion of exactly zero field or equilibrium from completion alone. Profile timing, adaptive errors and disabled criteria, iterations, dt stats, RSS. Report durable absolute directory and SHA-256 inventory, critical files, actual status and CI. 
Successful complete or useful clean wall stop EXECUTED (explicit partial if applicable), unexpected failure BLOCKED. Only commit docs/audit/RPC-044.md and CONTINUATION.md, update owner CHATGPT, verify remote unchanged, fast-forward push, verify observed CI, no redundant CI-only commit. No merge. Next ChatGPT decides full-cycle ramp or restricted capability, and proceeds with proposal and architecture consolidation.
