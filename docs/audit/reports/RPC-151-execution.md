# RPC-151 versioned candidate promotion preflight

Candidate: `d88c9e9c645af9d15ae3e07012d362341ce58014`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc151-2026-12-16_08-10-38`.

state=EXECUTED; preflight_and_evidence_exit=0; numerical_exit=0; elapsed=14s

Execution and plan summary:

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
Previous HEAD position was b793cf9 Certify adjacent grouped rounded exports against exact nearest residual
HEAD is now at d88c9e9 RPC-150: publish compatible versioned candidate and execution evidence
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 e581e43b6fa3a5d68cc15f93b914a0bff2f506f4ce623f4c23f20cfd804e8620
version = "0.4.0"
RPC151_SUMMARY {"candidate": "d88c9e9c645af9d15ae3e07012d362341ce58014", "baseline": "79befcbd3c07bfe4e1918757073c3cc0e98ecf7c", "producer": "07e4e9077ed8804b90c6e8bf7e16039c65da8120", "digest": "e581e43b6fa3a5d68cc15f93b914a0bff2f506f4ce623f4c23f20cfd804e8620", "old_counts": {"proposals": 30, "points": 546}, "new_counts": {"proposals": 30, "points": 546}, "baseline_plan_sha256": "ae591a7a25f1150a56d59071362f7633b2379ee4ce4af6628df57ce23bb01353", "candidate_plan_sha256": "ae591a7a25f1150a56d59071362f7633b2379ee4ce4af6628df57ce23bb01353", "different_proposals": [], "exact_plan_reproduction": true, "reference_hashes": {"region_manifest.json": "c8dbf2d8b6ee185ad858e975734583021b04ddda0fed215d6cde1a2bf69fc08e", "points/planar_rpc_2d__p0001/manifest.json": "95b09312abe6cbd18cd20f1a77995fee9fed653752070102f99eeb3d3f0cac83", "points/planar_rpc_2d__p0001/diagnostics.npz": "e39f44667bcb4a099470959a12fe0f0ba810ad972523b72c8e256b940d048eda", "points/planar_rpc_2d__p0001/final_state.npz": "fabd77adbaf81e1dacfd449cb47a84081eb7345b6076480ec02b642ca5b97cbb", "points/planar_rpc_2d__p0001/history.npz": "3b9f7a5346689e7f9b79d62b6bdc2689ac5d7519e5d5a3683ccb63d075a1613d", "points/planar_rpc_2d__p0001/snapshots.npz": "c85138fbc7102981b244bdd571019b172d39f13e3981597e502e037f1b181149"}, "reference_verified": true, "prior_strict_regression_verified": true, "electrical_solver_calls": 0, "preflight_pass": true}
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
ae591a7a25f1150a56d59071362f7633b2379ee4ce4af6628df57ce23bb01353  ./baseline-plan.json
ae591a7a25f1150a56d59071362f7633b2379ee4ce4af6628df57ce23bb01353  ./candidate-plan.json
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  ./run-exit.txt
3b0ccf3a2ba41c0c3028afb5d2b68cc047c1c6f07d0f039794d36889e0110083  ./run.log
4df378b1ce01e934a240c43864d34e1412ece13a3746fb0ca243a3efdbd394f9  ./shutdown.py
bf61687e0dd76e18c91098c1f03d59ad2b79f07d577e1618e63bdac0f66c33ae  ./shutdown_summary.json
```

Offline promotion preflight; no new electrical solve or regression rerun.
