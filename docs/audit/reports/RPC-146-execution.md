# RPC-146 offline Example 01 reference acceptance and publication

Candidate: `b793cf902ee1912b6d97802aad8a3cd83a859eca`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc146-2026-12-15_16-39-32`.

state=EXECUTED; preflight_and_evidence_exit=0; numerical_exit=0; elapsed=2s

Execution and plan summary:

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
HEAD is now at b793cf9 Certify adjacent grouped rounded exports against exact nearest residual
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58
version = "0.3.0"
RPC146_SUMMARY {"publication_approved": true, "simulation_calls": 0, "regression_reexecutions": 0, "previous_strict_relocated_test_pass": true, "old_hashes": {"region_manifest.json": "cbf508e54a5c8ff733bf4f7ef8acd85c2ca2e05c8ad8f1b641117b3e1ffd4d91", "points/planar_rpc_2d__p0001/manifest.json": "dbdec28528fd7871fa5b593aad7efea0c0a86237f9a4e2ba321185474603bcf6", "points/planar_rpc_2d__p0001/diagnostics.npz": "4eca384840858503ffa7c22eced422a38762b163ddfcebb50e6b566874902350", "points/planar_rpc_2d__p0001/final_state.npz": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba", "points/planar_rpc_2d__p0001/history.npz": "0b93721a8aecfc83d9c9725c09206be8d450d313adc5d32afcfcb081494f78d5", "points/planar_rpc_2d__p0001/snapshots.npz": "c22b46d8a024f4de01958a0944fe5274b774367c2943e194ef07b1deacb15249"}, "new_hashes": {"region_manifest.json": "f1e0d3c9ad18a75d1d0cc06e490ef9633f1d0f63e6f4a101efb367e9c0d7dbec", "points/planar_rpc_2d__p0001/manifest.json": "f482c8fb95790fbc943231d65d59aecc71f93eaea64145cf6cc4e4e62f31687b", "points/planar_rpc_2d__p0001/diagnostics.npz": "e39f44667bcb4a099470959a12fe0f0ba810ad972523b72c8e256b940d048eda", "points/planar_rpc_2d__p0001/final_state.npz": "fabd77adbaf81e1dacfd449cb47a84081eb7345b6076480ec02b642ca5b97cbb", "points/planar_rpc_2d__p0001/history.npz": "3b9f7a5346689e7f9b79d62b6bdc2689ac5d7519e5d5a3683ccb63d075a1613d", "points/planar_rpc_2d__p0001/snapshots.npz": "c85138fbc7102981b244bdd571019b172d39f13e3981597e502e037f1b181149"}, "max_central_history_field_difference_kV_cm": 5.002220859751106e-13, "array_checks": [{"file": "diagnostics.npz", "key": "accepted_dt_s", "max_abs_difference": 0.0, "limit": 0.0}, {"file": "diagnostics.npz", "key": "max_gap_field_change_fraction", "max_abs_difference": 4.0978505311262126e-15, "limit": 1e-12}, {"file": "diagnostics.npz", "key": "time_s", "max_abs_difference": 0.0, "limit": 0.0}, {"file": "final_state.npz", "key": "blocked_columns", "max_abs_difference": 0.0, "limit": 0.0}, {"file": "final_state.npz", "key": "gap_index_elem", "max_abs_difference": 0.0, "limit": 0.0}, {"file": "final_state.npz", "key": "material_conductivity_S_m", "max_abs_difference": 0.0, "limit": 0.0}, {"file": "final_state.npz", "key": "material_permittivity_F_m", "max_abs_difference": 0.0, "limit": 0.0}, {"file": "final_state.npz", "key": "potential_V", "max_abs_difference": 5.632045940728858e-10, "limit": 1e-08}, {"file": "final_state.npz", "key": "region_elem", "max_abs_difference": 0.0, "limit": 0.0}, {"file": "final_state.npz", "key": "x_nodes_m", "max_abs_difference": 0.0, "limit": 0.0}, {"file": "final_state.npz", "key": "z_nodes_m", "max_abs_difference": 0.0, "limit": 0.0}, {"file": "history.npz", "key": "potential_V", "max_abs_difference": 6.548361852765083e-10, "limit": 1e-08}, {"file": "history.npz", "key": "time_s", "max_abs_difference": 0.0, "limit": 0.0}, {"file": "snapshots.npz", "key": "potential_V", "max_abs_difference": 6.029949872754514e-10, "limit": 1e-08}, {"file": "snapshots.npz", "key": "time_s", "max_abs_difference": 0.0, "limit": 0.0}], "table": [{"time_s": 0.0, "voltage_V": "857.14", "field_kV_cm": "28.57"}, {"time_s": 19.0, "voltage_V": "2999.95", "field_kV_cm": "100.00"}, {"time_s": 20.0, "voltage_V": "2999.97", "field_kV_cm": "100.00"}, {"time_s": 21.0, "voltage_V": "2828.31", "field_kV_cm": "94.28"}, {"time_s": 30.0, "voltage_V": "2770.00", "field_kV_cm": "92.33"}, {"time_s": 119.0, "voltage_V": "2769.99", "field_kV_cm": "92.33"}, {"time_s": 120.0, "voltage_V": "2769.99", "field_kV_cm": "92.33"}, {"time_s": 121.0, "voltage_V": "2876.71", "field_kV_cm": "95.89"}, {"time_s": 140.0, "voltage_V": "2999.99", "field_kV_cm": "100.00"}, {"time_s": 200.0, "voltage_V": "3000.00", "field_kV_cm": "100.00"}]}
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa  ./run-exit.txt
a75ef792dc76e32bd19da71f327146c5899826e6f3c5050e696a5663851ac350  ./run.log
1fcac4c6cc35294bb4f5b9232c0a6358aa934ad7c95ecaec63abfe3153e2c865  ./shutdown.py
2624de064e59fa70a76c0893f6bc6168d152eacbe5a9aa0d39ec76091ee16317  ./shutdown_summary.json
```

Offline publication of existing genuine reference; no simulation or test rerun.
