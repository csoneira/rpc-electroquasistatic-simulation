# RPC EQS continuation: production consolidation

## Checkpoint RPC-050, 2026-12-09
- Repository csoneira/rpc-electroquasistatic-simulation, branch audit/rpc-eqs-scientific, draft PR #34. AGENTS.md authoritative. [READINESS](docs/release/READINESS.md), [PROPOSALS](docs/release/PROPOSALS.md), [ARCHITECTURE](docs/release/ARCHITECTURE.md). No merge/publication. Preserve prior reports and artifacts.
- RPC-049 reviewed at 7aa607851cca88202ac498ac0ed946251486c0b5; only CONTINUATION.md and docs/audit/RPC-049.md since 7882e8a. Source CI 48347067341/48347093048 passed, evidence CI 48349927212/48349956504 passed; evidence PR job148467426466 actual 491 passed/4 warnings52.07s. Local A0 restored exact tracked Abbrescia metadata/four CSV blobs, verified import/config/data roots and row counts; A compile/52 tests passed10.54s. Ordinary/split 2D metric shapes (1,7), 3D (1,5,4), internal flattened patches (1,20); field/current/comparison values agree. HADES call-path verified, not simulation. R5 disposition verified within identified internal scope; external/optional consumers not exhaustively audited, rounded history limitations remain.
- R3 RPC-049 was blocked before evolution by a missing `PYTHONPATH`; no physics failure occurred. Its retained authorized runner was invoked once under RPC-050 with an explicit same-process import/digest guard. The one-second segment completed at physical 101 s: 65 accepted, 0 rejected, max dt 0.016 s; voltage/source practical scalar gates passed at relative differences 8.7550e-5 and 1.1165e-3. This is not a formal temporal convergence certificate. Full evidence and limits: [RPC-050](docs/audit/RPC-050.md); durable artifacts `/home/csoneira/rpc-eqs-audit-artifacts/rpc050-8fde585-20261209/`. Tested source digest remains 0185b187428cfd2cbb613b09abcac4905de626b256134dd6dc34d2817bb77b74.
- Tested source checkpoint `8fde5850009987c6faa3dd91cb2781ffd7b290b2`; its CI runs 48350936767/48350955958 passed, with 491 passed/4 warnings in 53.21s reported by 48350955958. The local main checkout and its two stashes remained untouched. No local focused tests were repeated; retained runner compiled and passed read-only output integrity/metric checks. No tracked simulation code, test, configuration, or data changed.
- R1/R2 unchanged: second finite-feed ramp event charge residual3.073757e-29 vs1.251526e-29 C failed; no further switching without new user direction, no default change, restricted scope subject to user approval. R0 29/29 plans 545 points, remaining family documentation. R4 candidate middle_3d of microgap_potential_mesh_benchmark_3d, passive 3000V zero flux, central 0.6x0.6x1.05mm DOMAIN, snapshots0/10s, no events; exact setup/analysis and controlled comparison to be reviewed after R3. R6 consolidation/R7 canonical verification remain. Next owner CHATGPT.

## Active local execution packet RPC-050
Status: EXECUTED. Parent checkpoint 7aa607851cca88202ac498ac0ed946251486c0b5; tested source checkpoint 8fde5850009987c6faa3dd91cb2781ffd7b290b2. Only docs/audit/RPC-050.md and CONTINUATION.md were changed by Codex. The retained runner compiled and its one guarded invocation completed successfully; outputs and quantitative comparison are in the linked report. No code/config/test/data changes, no seed regeneration, switching, 3D run, or retry. Next responsible agent: CHATGPT.

### A. Reuse verified runner and inputs
Use the actual compiled, already authorized edited RPC049 runner, not a newly generated or reedited script:
- /home/csoneira/rpc-eqs-audit-artifacts/rpc049-7882e8a-20261209/refined_segment.py SHA256 ef7b9f2c91588b1aa60c0f1c2cb54eef67c033ad299d3f6834ce8dedb1134507.
- Original RPC040 active_segment.py SHA256 18cdb6cc4457d63123a45babbb8ce38185423dd00af3a8060a272bbd45ad21a5.
- Source /home/csoneira/rpc-eqs-audit-artifacts/rpc040-u9yQSApL/prepared100:
  - seed_point/manifest.json b428bfed4a6f49e74ecf2978f8e1f812b679c0d635f910f57b33d0d1134d067b
  - seed_point/final_state.npz bdd795f02b62cada4dc4b6bdff626c7b36eed6551e68ffa43ceef2150a3a3ead
  - seed_point/snapshots.npz 2fbade173842136a8cb877dbc27959a017bb976acf0eb212bb0e54274345331b
  - seed_point/diagnostics.npz ba1d31b2aafd9c4211f78b1c3e8d5a946ada3f9c2e962242865f25f19cba4b0c
  - seed_split_coordinates.npz 8fca95a3927179cab8c20200c4047d95a92c08534893f54d96c627cb69b23ce9
Verify actual hashes and diff of retained runner against RPC040 original, confirm exact authorized changes from RPC049 packet at 7aa607851cca88202ac498ac0ed946251486c0b5:CONTINUATION.md. Copy byte-for-byte to fresh "$run_root/refined_segment.py"; verify SHA again. Retain the embedded run ID rpc049_temporal_refinement for reproducibility; distinct output directory and report identify RPC050. No edits to copied script. No fallback or regeneration. Cross-revision seed authorization unchanged: producing digest bac2af6bf383fe66e35426111f73012a06e476aaa21838e0148c59f418b0e8bf, current digest 0185b187428cfd2cbb613b09abcac4905de626b256134dd6dc34d2817bb77b74; RPC046 opt-in HV-event change inactive with no events/grouping. Exact prior cfg and primitive arrays checked by runner; only split mode and dt_max .016 from prior comparison, no other solver/time/physical controls changed. Constant HV/flux1, physical100..101s, native dt_min/initial .002, recording terminal reactions diagnostic only, snapshots0/1.

### B. One guarded process launch
In the clean isolated worktree, use the absolute path to the existing venv Python ($PY), resolve checkout root and run_root absolutely and verify current HEAD, required sparse paths and fresh output location. Run the following in one shell invocation (do not rely on inherited exports from previous tool calls). The explicit environment reaches the actual timeout child; the Python guard checks import origin and digest in that same interpreter immediately before running the retained runner. No changes to solver or sys.path by the guard. Use actual absolute values for PY and run_root, and start from verified worktree root. Log command, environment roots, exact status. No repeat invocation.

```bash
set -euo pipefail
worktree="$(pwd -P)"
test -f "$worktree/software/src/mrpc_sim/shared/resources.py"
test -x "$PY"
test ! -e "$run_root/segment"
env PYTHONPATH="$worktree/software/src" MPLBACKEND=Agg \
  "$PY" -m py_compile "$run_root/refined_segment.py"
if env PYTHONPATH="$worktree/software/src" MPLBACKEND=Agg \
  timeout 240s "$PY" -u -c '
import hashlib
from pathlib import Path
import runpy
import sys
import mrpc_sim
from mrpc_sim.shared import resources
from mrpc_sim.storage import timing_log
root = Path.cwd().resolve()
source = root / "software/src"
for module in (resources, timing_log):
    path = Path(module.__file__).resolve()
    assert path.is_relative_to(source), path
    print("IMPORTED", path, flush=True)
assert resources.project_configs_root().resolve() == root / "configs"
digest = timing_log.simulation_code_digest()
assert digest == "0185b187428cfd2cbb613b09abcac4905de626b256134dd6dc34d2817bb77b74", digest
runner = Path(sys.argv[1]).resolve()
assert hashlib.sha256(runner.read_bytes()).hexdigest() == "ef7b9f2c91588b1aa60c0f1c2cb54eef67c033ad299d3f6834ce8dedb1134507"
print("GUARD_PASSED", root, digest, runner, flush=True)
sys.argv = sys.argv[1:]
runpy.run_path(str(runner), run_name="__main__")
' "$run_root/refined_segment.py" "$run_root/segment" regenerated \
  /home/csoneira/rpc-eqs-audit-artifacts/rpc040-u9yQSApL/prepared100 \
  >"$run_root/refined_segment.log" 2>&1
then
  rc=0
else
  rc=$?
fi
printf '%s\n' "$rc" >"$run_root/refined_segment.exit"
```

If guard or runner fails, preserve actual trace and stop. A successful process exit does not imply completed physical endpoint; verify persisted manifest. No automatic retry/resume.

### C. Read-only postcheck
Use explicit absolute PYTHONPATH for every postcheck subprocess too. Verify original hashes unchanged, exact primitive arrays and initial split pair, same source metrics, final authoritative pair, applied events empty, fixed HV/flux, actual end time physical101s if complete. Report actual dt<=.016 and accepted/rejected/iteration counts, timing/RSS, enabled/disabled temporal criteria, mean field/voltage, min/max active field, deposited positive/negative/net current, gas-active area and area-normalized positive source, DC edge residual vs rounded separately (not dynamic proof), integrated terminal charge accounting if available. Compare authoritative mean voltage to RPC038 1960.7522 V and area-normalized positive source to 2.94033e-10 A/cm², relative differences <=.001 and <=.01 provisional practical gates; report active min/max versus 9.750518e6..9.971750e6 V/m, initial baseline 9.9999572e6 V/m and 3.7433309e-10 A/cm². RPC038 accepted23 dt max.064s; coarse raw absent, no pointwise or formal convergence certificate. Original/regenerated seed hashes match; environment and source revision differences explicitly recorded. No tuning if gates fail. If wall stop or failure retain actual artifacts/log/checkpoint, no extra solve.

A/B/C report separately in docs/audit/RPC-050.md, durable paths/checksums/logs actual CI. Complete comparison EXECUTED (negative gate outcome explicitly stated); preflight/failure/incomplete BLOCKED with actual evidence. Only evidence/handover commit, owner CHATGPT. Verify remote unchanged, fast-forward push, verify observed CI, no redundant CI-only commit or merge. Next ChatGPT reviews R3 and selects one bounded R4 representative 3D validation, then final proposal/architecture release work.
