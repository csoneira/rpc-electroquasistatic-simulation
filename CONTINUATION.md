# RPC EQS continuation: production consolidation

## Checkpoint RPC-045, 2026-12-09
- Repository csoneira/rpc-electroquasistatic-simulation, branch audit/rpc-eqs-scientific, draft PR #34 against main. AGENTS.md controls. [READINESS](docs/release/READINESS.md), [PROPOSALS](docs/release/PROPOSALS.md), [ARCHITECTURE](docs/release/ARCHITECTURE.md). Historical RPC-001–041 continuation archived verbatim, subsequent reports in docs/audit. No merge or publication.
- Reviewed RPC-044 evidence 88f9e0fee9854944aca39b614d5e8b2b00958dad; only CONTINUATION.md and docs/audit/RPC-044.md since b3d2f2d. Source CI 48278763539/48278775187 and evidence CI 48280683152/48280694843 success. Regression baseline 476 passed/4 warnings (RPC-043), unchanged simulation input digest bac2af6bf383fe66e35426111f73012a06e476aaa21838e0148c59f418b0e8bf.
- R1 progressive shutdown failed after first HV decrement 0.596 V (scale .999702) at physical10000.1 s, 10 accepted pre-event, first dt .002 split solve max iterations normalized error4.95976e7, no final point. First event passed independent charge certificate, free residual5.90196e-26 C normalized .0625793, terminal ±6.94095e-12 C net6.82e-29. Post-event free DC residual3.55677e6 A vs abrupt1.19355e10 A, about3356 times smaller; not accepted transient current. Field mean gap voltage1999.991572385648 ->1999.9915604291846 V, fixed [0,1999.404]. No numerical success, no ramp default adoption. No ramp sweep, no repetition. Retained durable post-event pairs at /home/csoneira/rpc-eqs-audit-artifacts/rpc044-b3d2f2d-20261209/shutdown; hashes below.
- RPC-045's bounded coordinate diagnostic succeeded; see [RPC-045 evidence](docs/audit/RPC-045.md). The existing 1 S group selected 277 edges/184 nodes. It transferred the split representation with `2.76e-17 V` physical voltage error, `1.47e-8 A` maximum conductive-edge current difference and exactly unchanged rounded companion. One `dt=0.002 s` solve converged in 3 iterations; its independent backward-Euler balance against the original stored post-event state passed (normalized local maximum `6.47103e-4`, terminal global `1.14241e-4`). This is one-step diagnostic evidence only, not a native transient or production seed. No code or physical settings changed. Next owner: CHATGPT to decide whether this supports one narrow implementation decision.
- R0 29/29 proposals,545 points (337 2D/208 3D); LIP and passive/domain findings in RPC-043 and register. 3D legacy spacer_width 0 vs2 discrepancy remains unresolved; later geometry-only check. R5 active analyzer 5 regression tests verified, common/other consumers remain. R3 targeted temporal comparison and R4 representative 3D/R7 production verification pending. User priority proposal cleanup, modular transparent architecture and bounded release.

## Active local execution packet RPC-045
Status: **EXECUTED** (see [RPC-045 evidence](docs/audit/RPC-045.md)). Tested head `9c7fd1c8b8e4c88c302cc8ac0c7a4b41e2d34ea0`; source CI 48287265635 and 48287273135 passed. The runner compiled and its one diagnostic invocation returned 0. The reference transfer guard and original-event recertification passed; the sole `dt=0.002 s` split step converged in 3 iterations and independent backward-Euler certificates passed against both transferred and original stored states. No adaptive trajectory or production seed is established. Durable artifacts and SHA-256s are in the report. No source/config/test/physical changes. Next owner: CHATGPT.

Parent code checkpoint 88f9e0fee9854944aca39b614d5e8b2b00958dad; tested head commit adding this packet/docs. One read-only coordinate diagnostic and at most one existing split implicit step using actual retained RPC-044 first post-event pair, not a simulation or accepted adaptive trajectory. Use detached sparse worktree, existing venv and durable unique artifact directory under $HOME/rpc-eqs-audit-artifacts per archived RPC-040; preflight <=60 s, outer timeout 120 s for diagnostic, postcheck <=60 s. Verify current remote and CI before execution and publication, input digest unchanged, at least 1 GiB free, exact prior hashes. No edits to sources/tests/configs, no repeat seed/ramp, no solver threshold sweep, no second solve, no tolerance/closure/conductivity changes, no full adaptive run, no resume. If source unavailable, mismatch or strict transfer guard fails, stop and retain evidence, no solve. Only docs/audit/RPC-045.md and CONTINUATION.md may be committed. Preserve original checkout/stashes and all prior outputs.

The diagnostic is based on actual model, existing equipotential_reference_state helper, SplitVoltageState, SplitEQSSolver, native controls and actual stored pairs. Do not construct the physical initial state from rounded absolute voltages: use helper only to select reference coordinates; transfer original components separately in longdouble, retain original reference/correction on nodes outside selected high-conductance components. This transfer can be lossy; it is not asserted exact. Measure error without adding large absolute voltages. Require unchanged rounded companion, fixed values, exact selected flat reference and successful independent charge certificate of original pre-event to transferred post-event pair (existing atol1e-30 C/rtol1e-6). Report perturbation of edge drops and capacitive charges; no new arbitrary current tolerance. Even after successful solve, independently evaluate discrete BE balance with the *unmodified original post-event state* and same current certificate (local and terminal global). If fails, do not claim physical success. Existing one-step result not a native accepted adaptive superstep; never use as production seed without review.

Save as "$run_root/rebase_diagnostic.py":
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
from mrpc_sim.shared.run_contracts import FixedTimeStop
from mrpc_sim.shared.payload_integrity import verify_point_payloads, sha256_file
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitVoltageState, SplitEQSSolver, equipotential_reference_state,
    split_newton_controls,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import certify_capacitive_jump
from mrpc_sim.storage.timing_log import simulation_code_digest

root=Path(sys.argv[1]).resolve()
assert not root.exists()
root.mkdir(parents=True)
prior=Path("/home/csoneira/rpc-eqs-audit-artifacts/rpc044-b3d2f2d-20261209/shutdown")
seed=Path("/home/csoneira/rpc-eqs-audit-artifacts/rpc041-UZoM7OfN/segment/segment_point")
checks={
    "ramp_001_before.npz":"e8fce42a098ca8cdcc0d08d2f5535937afe6c226500c138e3a321109030cf22e",
    "ramp_001_after.npz":"1cf325eb7b05d8d843576c284f1cd2816e27ac02645c07d95be9466aece48f8f",
    "ramp_001_metrics.json":"100c33d9081870a8b01ba4fb123efc3cca940333a5f074a213898bd735175169",
    "execution_timing.csv":"7f430e35ed1a3d38830f1b41f60b436d9c9459897c6e1d69bba446dcc4ec7224",
}
seed_checks={
    "manifest.json":"b3b7e5b66ef9249d0f11467f417ee4834909c473bb650cc8c73f6db3fd61f482",
    "final_state.npz":"8eeb0f752ee5b2e7c6db5e03e1b4376bb0625c462b41301545e229ce9756bd67",
    "snapshots.npz":"3a126a6f04be8248cdfc442ed629369c3f7b1689db008be87d883512463ac78e",
    "diagnostics.npz":"b998fcc32e2d69626a0b65493ede15bb6ec5bedbfcfed0d3ddaea587c470f116",
}
for path,inventory in ((prior,checks),(seed,seed_checks)):
    for name,d in inventory.items():
        assert sha256_file(path/name)==d,name
manifest=json.loads((seed/"manifest.json").read_text())
verify_point_payloads(seed,manifest)
digest="bac2af6bf383fe66e35426111f73012a06e476aaa21838e0148c59f418b0e8bf"
assert simulation_code_digest()==manifest["simulation_input_digest"]==digest
event=json.loads((prior/"ramp_001_metrics.json").read_text())
assert event["index"]==1 and event["physical_time_s"]==10000.1 and event["hv_scale"]==.999702
plan=build_proposal_plan(Path("configs/specific/proposals"),
    "disk_spacer_active_solver_assessment",
    abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
assert len(plan.region.points)==1 and plan.stop_policy==FixedTimeStop(11000.)
p=plan.region.points[0]
assert p.point_id=="disk_spacers_direct__p0001" and p.cfg["hv_feed"] is not None
cfg=deepcopy(p.cfg)
assert cfg["temporal2d"]["newton"].get("potential_representation","absolute")=="absolute"
cfg["temporal2d"]["newton"]["potential_representation"]="split"
assert jsonable(cfg)==manifest["point"]["cfg"]
m=SlowRPCSimulation(replace(p,cfg=cfg)).model
with np.load(seed/"final_state.npz",allow_pickle=False) as raw:
    for name,value in backend_for_dimension("2D").primitive_spatial_arrays(m).items():
        np.testing.assert_array_equal(raw[name],value)
assert m.N==4680 and len(m.fixed_idx)==2
def load(name):
    with np.load(prior/name,allow_pickle=False) as raw:
        s=SplitVoltageState.from_stored(raw)
        assert s is not None
        return s
before=load("ramp_001_before.npz")
post=load("ramp_001_after.npz")
m.apply_operations(hv_scale=event["hv_scale"],flux_scale=0.,potential_V=None)
assert np.array_equal(before.reference_V[m.fixed_idx],m._nominal_fixed_V)
assert np.array_equal(post.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(before.correction_V[m.fixed_idx])
assert not np.any(post.correction_V[m.fixed_idx]) and not np.any(m.local_flux_Hz_cm2)
solver=SplitEQSSolver(m)
ld=np.longdouble
def increments(new,old):
    return (new.reference_V.astype(ld)-old.reference_V.astype(ld),
            new.correction_V.astype(ld)-old.correction_V.astype(ld))
def jump_balance(new,old):
    r,c=increments(new,old)
    graph=solver.c
    return graph.balance((r[graph.u]-r[graph.v])+(c[graph.u]-c[graph.v]))
def inf(x):
    return float(np.max(np.abs(x),initial=0.))
def impulse(new,old):
    Q,scale=jump_balance(new,old)
    return {"free_inf_C":inf(Q[m.free_idx]),
        "normalized_free_max":inf(Q[m.free_idx]/(1e-30+1e-6*scale[m.free_idx])),
        "fixed_C":Q[m.fixed_idx].astype(float).tolist()}
original_certificate=certify_capacitive_jump(m,*increments(post,before))
original_impulse=impulse(post,before)
print("ORIGINAL_JUMP",json.dumps(original_impulse),flush=True)
np.testing.assert_allclose(original_impulse["normalized_free_max"],
    event["impulse"]["normalized_free_max"],rtol=1e-5,atol=1e-12)
assert original_impulse["normalized_free_max"]<=1.
# Use the existing grouping only to choose coordinates, never as the physical seed.
candidate=equipotential_reference_state(m,post.rounded_potential_V(),1.)
edges=triu(m.G,k=1,format="coo")
keep=-edges.data>=1.
u,v=edges.row[keep],edges.col[keep]
nodes=np.unique(np.r_[u,v])
assert len(u)==277 and len(nodes)>0
ref=post.reference_V.copy()
ref[nodes]=candidate.reference_V[nodes]
corr=post.correction_V.copy()
corr[nodes]=((post.reference_V[nodes].astype(ld)-ref[nodes].astype(ld))+
             post.correction_V[nodes].astype(ld)).astype(float)
rebased=SplitVoltageState(ref,corr)
r,c=increments(rebased,post)
Q,scale=jump_balance(rebased,post)
physical_error=r+c
post_drops=solver.g.drops(post)
new_drops=solver.g.drops(rebased)
def store(name,s):
    np.savez(root/name,potential_reference_V=s.reference_V,
        potential_correction_V=s.correction_V,potential_V=s.rounded_potential_V())
store("rebased_post_event.npz",rebased)
transfer={"threshold_S":1.,"selected_edges":len(u),"participating_nodes":len(nodes),
    "selected_min_S":float(np.min(-edges.data[keep])),
    "unselected_max_S":float(np.max(-edges.data[~keep],initial=0.)),
    "before_jump_reference_drop_inf_V":inf(before.reference_V[u]-before.reference_V[v]),
    "after_jump_reference_drop_inf_V":inf(post.reference_V[u]-post.reference_V[v]),
    "rebased_reference_drop_inf_V":inf(rebased.reference_V[u]-rebased.reference_V[v]),
    "post_correction_inf_V":inf(post.correction_V[nodes]),
    "rebased_correction_inf_V":inf(rebased.correction_V[nodes]),
    "coordinate_transfer_voltage_error_inf_V":inf(physical_error),
    "conductive_edge_drop_error_inf_V":inf(new_drops-post_drops),
    "conductive_edge_current_error_inf_A":inf(solver.g.weights*(new_drops-post_drops)),
    "capacitive_transfer_free_charge_inf_C":inf(Q[m.free_idx]),
    "capacitive_transfer_fixed_charge_C":Q[m.fixed_idx].astype(float).tolist(),
    "gap_field_change_inf_V_m":inf(solver.fields(rebased)-solver.fields(post)),
    "rounded_companion_equal":bool(np.array_equal(rebased.rounded_potential_V(),post.rounded_potential_V())),
    "original_jump":original_impulse,
    "transferred_jump":impulse(rebased,before)}
(root/"transfer.json").write_text(json.dumps(transfer,indent=2)+"\n")
print("TRANSFER",json.dumps(transfer,indent=2),flush=True)
assert transfer["rounded_companion_equal"]
assert transfer["rebased_reference_drop_inf_V"]==0.
assert np.array_equal(rebased.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(rebased.correction_V[m.fixed_idx])
certify_capacitive_jump(m,*increments(rebased,before))
assert transfer["transferred_jump"]["normalized_free_max"]<=1.
controls=split_newton_controls(cfg["temporal2d"]["newton"])
dt=.002
print("ONE_STEP_CONTROLS",json.dumps(controls),flush=True)

def physical_balance(new,old):
    # Independently evaluate the original discrete BE equation across two
    # possibly different coordinate systems, without rounding absolute V.
    cond,scale=solver.g.balance(solver.g.drops(new))
    r,c=increments(new,old)
    graph=solver.c
    disp,cap_scale=graph.balance(((r[graph.u]-r[graph.v])+
                                 (c[graph.u]-c[graph.v]))/dt)
    dep=m.deposition_from_gap_fields(solver.fields(new)).current_A
    assert not np.any(dep)
    R=cond+disp-dep
    scale+=cap_scale+np.abs(dep)
    free=m.free_idx
    fixed=m.fixed_idx
    limit=controls["current_atol_A"]+controls["current_rtol"]*scale[free]
    errors=np.abs(R[free])/limit
    i=int(np.argmax(errors))
    node=int(free[i])
    global_limit=controls["current_atol_A"]+controls["current_rtol"]*scale[fixed].sum()
    return {"free_residual_inf_A":inf(R[free]),
        "conductive_inf_A":inf(cond),"displacement_inf_A":inf(disp),
        "normalized_local_max":float(errors[i]),
        "normalized_terminal_error":float(abs(R[fixed].sum())/global_limit),
        "terminal_reaction_A":R[fixed].astype(float).tolist(),
        "worst_node":node,"worst_node_residual_A":float(R[node]),
        "worst_node_scale_A":float(scale[node]),"worst_node_limit_A":float(limit[i])}
try:
    result=solver.step(rebased,dt,**controls)
except RuntimeError as error:
    print("FAILED",str(error),flush=True)
    tb=error.__traceback__
    while tb is not None:
        frame=tb.tb_frame
        if frame.f_code.co_name=="_solve":
            loc=frame.f_locals
            s=loc.get("state")
            if isinstance(s,SplitVoltageState):
                store("failed_iterate.npz",s)
                print("FAILED_ITERATE",json.dumps({
                    "iteration":loc.get("iteration"),
                    "undamped_delta_inf_V":inf(loc["delta"]) if "delta" in loc else None,
                    "against_transferred":physical_balance(s,rebased),
                    "against_original":physical_balance(s,post)},default=str),flush=True)
        tb=tb.tb_next
    raise
final=result.state
store("one_step_result.npz",final)
cert_original=physical_balance(final,post)
cert_transferred=physical_balance(final,rebased)
report={"iterations":result.iterations,
    "solver_normalized_current_error":result.max_normalized_current_error,
    "solver_free_residual_inf_A":result.free_residual_inf_A,
    "against_transferred":cert_transferred,"against_original":cert_original,
    "physical_time_s":10000.102,"dt_s":dt,
    "reference_changed":not np.array_equal(final.reference_V,rebased.reference_V),
    "correction_change_inf_V":inf(final.correction_V-rebased.correction_V)}
(root/"one_step_result.json").write_text(json.dumps(report,indent=2)+"\n")
print("ONE_STEP",json.dumps(report,indent=2),flush=True)
assert not report["reference_changed"]
assert np.array_equal(final.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(final.correction_V[m.fixed_idx])
for certificate in (cert_transferred,cert_original):
    assert certificate["normalized_local_max"]<=1.
    assert certificate["normalized_terminal_error"]<=1.
assert all(sha256_file(prior/k)==v for k,v in checks.items())
assert all(sha256_file(seed/k)==v for k,v in seed_checks.items())
```

```bash
"$PY" -m py_compile "$run_root/rebase_diagnostic.py"
timeout 120s "$PY" "$run_root/rebase_diagnostic.py" "$run_root/diagnostic" >"$run_root/diagnostic.log" 2>&1
# Record actual exit status immediately; no retry.
```

Postcheck: read-only verify original hashes, report group size/edges, selected reference variation before/after jump and after reexpression, correction magnitude, actual transfer voltage/edge current/charge error and both impulse certificates. Report exact gate failure if preflight prevents solve. If one solve attempted report actual convergence, iteration count and separate BE certificate against transferred and original old state, worst node, no independent full adaptive or cycle claim. If failure, preserve traceback and failed iterate if available, no extra solver call. The original waveform and jump state are immutable; no physical tolerance weakening. Do not conflate an altered coordinate seed or rounded equivalence with exact physical equality. Record durable paths and SHA-256s, actual input digest and tested commit/CI. A completed diagnostic including a captured solver failure is EXECUTED (negative outcome), preflight/transfer failure BLOCKED, successful certificate against both old states positive evidence but not full cycle. Only docs/audit/RPC-045.md and CONTINUATION.md commit, owner CHATGPT. Verify remote unchanged, fast-forward push, verify observed CI, no redundant CI-only commit. No merge. Next ChatGPT decides one narrow production correction only if justified; otherwise return to proposal/architecture consolidation and restricted finite-feed scope.
