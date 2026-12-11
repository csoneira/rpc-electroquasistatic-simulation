# RPC-078 local execution

## Checkpoint and environment

- Starting authorized audit head and candidate: `8e14ab70938cad91df9c790245cf540d1297a823`; main baseline: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Used the sole registered reusable worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, detached at each exact commit. Main checkout and both stashes were preserved. Tracked/untracked state was clean; ignored entries were disposable pytest/Python caches. No simulation source, production config/data, or user result was modified.
- Checkpoint push and PR CI runs `48737001382` and `48737010222` passed. PR #35 remained open, draft, mergeable, based on main `3b7fdd6`. Prior regression evidence for the unchanged simulation implementation was 609 passed, 4 warnings (RPC-077 PR job `149813604963`).
- Existing interpreter: Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3. All preflights resolved `PYTHONPATH`, simulator/analysis imports, and `configs/` to the reusable worktree; `MPLBACKEND=Agg`; OpenBLAS/OMP/MKL thread counts 1. Baseline digest `0185b187428cfd2cbb613b09abcac4905de626b256134dd6dc34d2817bb77b74`; candidate digest `3f15854dffafd679b963c76f264ef877344cd9a5597ad846fe90a7b56ad89719`.

## Checks and numerical results

- Retained RPC-076 catalog snapshot and failed RPC-077 attempt passed their prescribed hash/status checks. The already-retained main plan snapshot was compared directly to RPC-076 without rerunning plan capture: byte-identical, 2,998,205 bytes, SHA-256 `542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7`; 29 proposals, 337 2D and 208 3D points.
- Harness and snapshot utility `py_compile`: exit 0. Endpoint-gate smoke check: exit 0; accepted `0.00039999999999999996` against `0.0004` (difference `-5.421010862427522e-20 s`) and rejected incomplete, wrong-reason, materially short, and NaN endpoints.
- Both captures completed all 12 cases. Every case had matching baseline/candidate completion records, `completed=true`, and `stop_reason=fixed_time_reached`. The 10 planar cases requested `0.0004 s` and ended `5.421010862427522e-20 s` short, below the authorized `1e-12 s` endpoint resolution. Both native diagnostic cases requested and reached `0.004 s` exactly.

| Case | Nodes | Supersteps | Attempts | Exactly compared arrays |
| --- | ---: | ---: | ---: | ---: |
| planar-2D-absolute-passive | 49 | 4 | 4 | 48 |
| planar-2D-absolute-active | 49 | 4 | 4 | 48 |
| planar-2D-split-passive | 49 | 4 | 4 | 50 |
| planar-2D-split-active | 49 | 4 | 4 | 50 |
| planar-2D-iterative-active | 49 | 4 | 4 | 48 |
| planar-3D-absolute-passive | 140 | 4 | 4 | 46 |
| planar-3D-absolute-active | 140 | 4 | 4 | 46 |
| planar-3D-split-passive | 140 | 4 | 4 | 48 |
| planar-3D-split-active | 140 | 4 | 4 | 48 |
| planar-3D-iterative-active | 140 | 4 | 4 | 46 |
| native-2D-direct-anchor | 4,625 | 2 | 3 | 48 |
| native-3D-central-line | 1,650 | 3 | 3 | 46 |

- Exact comparison exited 0: **572 numerical arrays across the 12 cases; zero mismatches**. Captured C/G CSR operators, raw and derived arrays, histories, snapshots, terminal reaction histories, attempt trajectories, applied operation events, and shared physical certificate metadata compare exactly. Timing counters were intentionally excluded. Native direct-anchor initial free-charge certification is false in both versions, unchanged; planar initial and applicable HV-jump certificates are true in both versions. This packet establishes only the specified 12 bounded trajectories, not equivalence across all 545 proposals or broader certification.
- Observed documented table-domain warnings for the 2 mm direct-electrode gap extending a 0.25 mm anchor, and the prescribed direct-anchor field exceeding a contributing table curve's 200 kV/cm upper limit. No repairs, retries, or tolerance changes.

## Commands, exit statuses, and retained evidence

Using the existing `.venv/bin/python`, explicit worktree `PYTHONPATH`, `MPLBACKEND=Agg`, and one-thread BLAS/OpenMP settings:

The endpoint-gate smoke command specified verbatim in [RPC-078](RPC-078.md) exited 0.

```bash
"$PY" -m py_compile "$ART/integrated_equivalence.py" "$ART/plan_input_snapshot.py"  # 0
timeout 300 "$PY" "$ART/integrated_equivalence.py" capture "$WT" "$ART/before" "$BASE_DIGEST"  # 0
timeout 300 "$PY" "$ART/integrated_equivalence.py" capture "$WT" "$ART/after" "$NEW_DIGEST"  # 0
"$PY" "$ART/integrated_equivalence.py" compare "$ART/before" "$ART/after" "$ART/equivalence.json"  # 0
(cd "$ART" && sha256sum -c SHA256SUMS)  # all entries OK
```

All 11 logged command status files (`.exit`) are `0`. Complete outputs are retained outside Git at `/home/csoneira/rpc-eqs-audit-artifacts/rpc078-8e14ab70938cad91df9c790245cf540d1297a823/` (4.5 MB); the 389-line `SHA256SUMS` manifest verified successfully, manifest SHA-256 `6151f4b2b852167284af09397c62b3638d5dd217150734c3334a673a28567a96`. `equivalence.json` SHA-256 `e7cde4ccde9f798765b8b9b8269df04c768f4702d4f2a0691378d4ea075e29e7`; baseline/candidate capture logs each `823b568eec58fc11550299a9fef597d98d850d784a0310cc29ec0a6ad60849c7`; harness SHA-256 `730fa17b1a48fb989aee16f121611fdab2cfee196d3a3f72cdde4976dbe10a5b`; planar fixture SHA-256 `607af226a7b0e321788a82c36f6875001296115221838edfb10e8040736642d3`.

Packet status: **EXECUTED**. Next owner: **CHATGPT** to review integrated evidence and issue the scoped acceptance disposition. No merge or release publication.
