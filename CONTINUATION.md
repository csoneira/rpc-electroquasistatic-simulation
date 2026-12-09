# RPC EQS continuation: production consolidation

## Checkpoint RPC-053, 2026-12-09
- Repository csoneira/rpc-electroquasistatic-simulation, branch audit/rpc-eqs-scientific, draft PR #34. AGENTS.md authoritative; [READINESS](docs/release/READINESS.md), [PROPOSALS](docs/release/PROPOSALS.md), [ARCHITECTURE](docs/release/ARCHITECTURE.md). No merge/publication. Preserve prior reports and artifacts.
- RPC052 evidence reviewed at 80f39b751dc7a37137f718cc5647957700bc2ae8; only CONTINUATION.md and docs/audit/RPC-052.md since ed20f62. Source CI48364401200/48364413100 passed, 492 tests4 warnings49.54s; evidence CI48368566992/48368589669 passed (job148534232982 492 passed4 warnings31.64s). Local compile/36 tests passed4.57s; real common-only copy of RPC051 exact summary and raw hashes, default hook behavior retained. Simulation digest 0185b187428cfd2cbb613b09abcac4905de626b256134dd6dc34d2817bb77b74. No repeat local tests. R0/R6 scoped reviews complete; R5 verified identified internal consumers; R3 practical scalar gates passed RPC050.
- R4 recovered actual sibling timing (RPC052): 377 accepted0 rejects, dt .001/.004/1s, max linear relative residual4.27679496e-15 and backward error3.90270718e-16 (1508 samples), point total8.152s, peak87.984MiB; initial free-charge indicator uncertified. File /home/csoneira/rpc-eqs-audit-artifacts/rpc051-e5d8eec-20261209/production/metadata/execution_timing.csv SHA2091772e92269489d34bf8c2bb2e55cf0c14fd456bab9ab3464a5a2c66e46306. R4 complete for passive central segment only, raster volume+8.461%, one upper clearance cell, peak not converged; no active/line-end/mesh convergence. Common products/raw integrity verified. No rerun.
- R0 29/29 plans545 points; RPC052 16 families387 points, no strict cross-proposal signature equality; LR matched controls and different thickness/waveform, multigap fixed time not equilibrium, microgap adaptation vs held-on mesh benchmark distinct schedule/output/DOMAIN. Existing proposal IDs preserved, 3D width difference remains explicitly unresolved not merged. Family evidence /home/csoneira/rpc-eqs-audit-artifacts/rpc052-ed20f62-20261209/resolved_selected_families.json SHA7880b50dc3e309aa142f977985dc0f0260dc6824c9f8d5faaa2d60fe25b4afea. R6 actual dependency review confirms current boundaries; no justified additional solver refactor. Cumulative main diff at ed20f62 128 files +10734/-463, no legacy/tracked data differences, only separate user-authorized direct-electrode configuration added, existing configs unchanged. Clean CI installation Python3.11 verified.
- R7 current-digest recheck is executed below: one canonical native direct-electrode two-point campaign and normal analyzer passed the historical reproducibility gates. RPC028 raw/temp paths remain unavailable; no provenance bypass was used. No other simulations.
- R1/R2 unchanged: second finite-feed ramp event charge residual3.073757e-29 vs1.251526e-29 C failed; no further switching without new user direction; restricted release subject to explicit user approval. No default changes. Next owner CHATGPT for evidence review and scoped release decision.

## RPC-053 execution handover — EXECUTED

- Source head `26b3d36989cf2709320fe060531fd7ec8b082eab`; parent evidence `80f39b751dc7a37137f718cc5647957700bc2ae8`. Only `docs/audit/RPC-053.md` and this handover are intended for commit. No source/test/config/data changes.
- CI run `48369787252`, job `148538551460`: **492 passed, 4 warnings in 32.66 s**. Local suite not repeated. The five Abbrescia blob IDs and four loaded dataset row counts matched RPC-049/current HEAD.
- Native command `run_proposal.py --proposal abbrescia_alice_direct_electrode --dimension 2D --yes --output <isolated-run>` exited 0; completed both points at fixed 11000 s. Normal public `analyze_proposal.py <isolated-run>` exited 0 and ran the configured hook. No retry/resume or changed tolerances.
- Each point recorded 2010 accepted steps, 0 rejects, 2411 history states; timing reported 175.733/175.218 s per point and 292.38/315.78 MiB peak RSS. Linear residuals were not populated in the timing log. Both 999 s voltage/current reproducibility gates passed by large margins; no equilibrium claim. All raw payload and manifest hashes were unchanged by analysis.
- Held-out ABS=2.2 comparison remains 4.205% below measured current/inferred charge, with 15.368 V mean-footprint residual to the measured curve. The declared 2 mm versus 0.25 mm closure extension remains an assumption. Do not tune or imply measurement validation.
- Durable evidence and outputs: `/home/csoneira/rpc-eqs-audit-artifacts/rpc053-26b3d36-20261209/`; detailed commands, checksums and values in [RPC-053](docs/audit/RPC-053.md). Packet status **EXECUTED**. Next owner: **CHATGPT** to review results and decide final release scope. No additional run, merge or publication is authorized.

## Active local execution packet RPC-053
Status: EXECUTED. Parent checkpoint 80f39b751dc7a37137f718cc5647957700bc2ae8; tested source head 26b3d36989cf2709320fe060531fd7ec8b082eab. Results and limitations are recorded above and in docs/audit/RPC-053.md; next owner CHATGPT. Only docs/audit/RPC-053.md and CONTINUATION.md may be committed by Codex. Use existing venv and clean isolated detached sparse worktree at tested head, durable unique output under $HOME/rpc-eqs-audit-artifacts, at least1 GiB free (check actual estimated output, use larger free space if required). Preserve original checkout/stashes/results. Verify current remote/CI, exact imports/digest, scientific dataset identities. No source/test/config/data edits, no repeat tests, no seed, no other simulation, no retries/resume. Preflight <=90s, single native two-point campaign outer720s, normal analysis <=180s, postchecks <=120s each. Stop on known CI failure, invalid preflight, unexpected solver failure, timeout or incompatible output; retain actual evidence. No tolerance/closure/waveform changes. Digest must be 0185b187428cfd2cbb613b09abcac4905de626b256134dd6dc34d2817bb77b74.

### A. Preflight and native plan
Use explicit absolute PYTHONPATH and MPLBACKEND=Agg on every actual process, same-process import/digest guard per AGENTS/RPC050. Restore exact tracked data/measurements/abbrescia_et_al_2024_epjc_84_300 in isolated checkout if needed; verify Git blob IDs against current HEAD (RPC049 five identities), load declared four CSVs with existing loader, verify row counts and repository_data_root/project_configs_root. No edits to data. Verify CI successful installation and full test count; no repeat local suite. Confirm disk budget, unique new output, prior original worktree untouched. Canonical run_proposal.py --proposal abbrescia_alice_direct_electrode --dimension 2D --plan-only --output "$run_root/production/run" (no output written). Inspect exact resolved plan as RPC052 (compact prior plan SHA ff3747b201a4b75fb83bdd43674f9cbef567b9b6dc7b2150541a298b83c1393d); two points reference_geometry__p0001/p0002, voltage9876.359042607131/10353.622483012701 V, rate71.80591805289168/267.97211565673985 Hz/cm², rho6.25e10 ohm cm, gap/glass2mm, null hv_feed, closure abbrescia_2024_alice_std_anchor and disclosed .25mm anchor extension, ordinary representation, no grouping, initial HV/flux0, both equilibrium disabled, fixed time11000s, 400 staircase events in four sets of100 at10.1..20,100.1..110,1000.1..1010,10000.1..10010, nine snapshots10,100,999,1000,1001,9999,10000,10001,11000, history requested. Confirm unchanged resolved numeric/material settings, analyzer hook, exact unchanged proposal/setup files vs RPC028. If actual values differ materially stop, do not override.

### B. Canonical native campaign (one invocation, two points)
Use native FixedTimeStop, no wall/step overrides (outer timeout is external safety limit, not simulated-time policy; if killed preserve any partial run, no resume). Verify $PY and $run_root absolute, from clean isolated worktree root. Use same-process provenance wrapper as below; no changes to solver or sys.path by wrapper. Do not rely on exports surviving separate shell calls.
```bash
set -euo pipefail
worktree="$(pwd -P)"
test -x "$PY"
test ! -e "$run_root/production/run"
if env PYTHONPATH="$worktree/software/src" MPLBACKEND=Agg \
  timeout 720s "$PY" -u -c '
from pathlib import Path
import runpy, sys
from mrpc_sim.shared import resources
from mrpc_sim.storage import timing_log
from mrpc_analysis.shared import external_data
root = Path.cwd().resolve()
for mod in (resources, timing_log, external_data):
    p = Path(mod.__file__).resolve()
    assert p.is_relative_to(root / "software/src"), p
    print("IMPORTED", p, flush=True)
assert resources.project_configs_root().resolve() == root / "configs"
assert external_data.repository_data_root().resolve() == root / "data"
assert timing_log.simulation_code_digest() == "0185b187428cfd2cbb613b09abcac4905de626b256134dd6dc34d2817bb77b74"
print("GUARD_PASSED", root, flush=True)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
' "$worktree/software/orchestration/run_proposal.py" \
  --proposal abbrescia_alice_direct_electrode --dimension 2D --yes \
  --output "$run_root/production/run" >"$run_root/production.log" 2>&1
then
  rc=0
else
  rc=$?
fi
printf '%s\n' "$rc" >"$run_root/production.exit"
```
If nonzero or not both completed stop, preserve actual outputs. No retry. External 720s safety budget chosen from RPC028 two points ~178+194s, not performance guarantee.

### C. Independent stored-state postcheck before analysis
Same-process path/digest guard and explicit env on actual launch. Rebuild static model from exact selected resolved plan/manifest via build_model, not initialization, stationary or implicit solve. Verify region completed and exactly two ordered points, raw schema3 checksum inventory verify_point_payloads, matching actual code digest and resolved cfg, primitive_spatial_arrays exact, actual end11000s fixed_time_reached, native default initial state/no seed, 400 applied operation events exactly expected scales/times, final scales0/0. Compare ordinary snapshots/history (actual member names from result_store.py, no assumed schema) all finite, expected nine snapshot times, initial zero, actual terminal setpoints at every selected time from applied events, final last history/snapshot equal final, final fixed zero; report interior residual charge/voltage not require exact zero interior. Hash all raw and region/point manifest files before analysis. Check timing sibling "$run_root/production/metadata/execution_timing.csv" actual point/run/digest, accepted vs persisted steps, rejected/errors, dt stats, linear verification residuals if actually recorded (no placeholder zero claim), timing/profile/RSS, actual history states and counts vs RPC028 (2010 accepted/0 rejected,2411 states). Differences report, not force identical step count if physics gates pass. 
At 999s restore actual HV/flux scales1/1 from applied events, evaluate saved ordinary snapshot with static model. Use same active source patch weighting as field_state_metrics/_source_weights (blocked columns zero, actual patch area, units), independent gap voltage mean = weighted abs effective field * .002m, deposition current density mean nA/cm² and positive nodal source/area (report consistency/sign/net). Compare to historical RPC028 documented values:
- p0001 mean9795.527336 V, j3.237851 nA/cm²; experimental operating value9795.412765 V/3.237851 nA/cm².
- p0002 mean10051.967079 V, j12.083319 nA/cm²; experimental operating value10038.278729 V/12.613750 nA/cm².
Provisional numerical reproducibility gates for each: absolute relative mean voltage difference<=0.001, current density<=0.01 versus historical simulation, not measurement error or convergence order. Report absolute/relative differences and held-out experimental discrepancy, do not retune. Record 999s free stationary residual G V-I_dep, terminal sums, positive/negative/net deposition and reaction currents, field extrema, active area, 999→1000 snapshot change; not a dynamic certificate. Report final fields/source and actual terminal values, no need to integrate charge from rounded histories or assert unavailable terminal trajectory. Exact raw history baseline unavailable; no bytewise trajectory comparison. If check fails report negative outcome, no further physics; if incomplete or unsafe stop analysis.

### D. Normal public analysis (not common-only)
Run actual analyze_proposal.py on complete new run once with same-process path/digest/data guard as B, explicit env, timeout180s, no --common-only or --allow-changed-simulation-inputs, default configured Abbrescia hook must run and exit0. Preserve logs and exit status; no edit to manifests or rerun. Verify all common products derived state/history as requested, closure report, final-state summary JSON/CSV, mesh maps, exact producing digest/provenance, and specific analysis/abbrescia_comparison/2d/simulation_measurement_comparison.csv, comparison_summary.json, two plot PNGs. Both measurement rows within_support and 999s, ABS10 anchor vs ABS2.2 held-out, summary elapsed_full_flux_time_s889. Compare footprint mean/center separately to historical specific analyzer p0001 9795.977362/9795.412765 V, p0002 10053.646534/10051.539508 V; provisional 0.1% relative reproducibility on both, compare modeled current in µA/cm² to historical 0.003237851117 and 0.012083319002 with 1% gate; specific predicted current flux*q is distinct from independently calculated active-area deposition. Compare residual to measured curve and digitized measurement operating points without claiming identical footprint/current support quantities. Verify raw and region/point manifest hashes unchanged after normal analysis, no prior run touched. No full finite-feed claim. 
A/B/C/D report separately in docs/audit/RPC-053.md, durable paths/checksums/logs and exact CI. Complete validation EXECUTED (negative gate outcome explicitly recorded); preflight/failure/incomplete BLOCKED with evidence retained. Only evidence/handover commit, owner CHATGPT. Verify remote unchanged, fast-forward push, verify observed CI, no redundant CI-only commit or merge. Next ChatGPT reviews results and prepares final release scope decision; no additional campaign unless a concrete defect requires user-authorized follow-up. User must explicitly approve any release/merge and restricted finite-feed scope.
