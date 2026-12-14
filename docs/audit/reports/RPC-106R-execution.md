# RPC-106R execution

Source candidate: `cfcd6d23997910a31d7fa7b90601d269a8504721`. Current candidate: `b40f402f35dd1d4b9a70a24f95b239b269a848cc`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc106r-2026-12-14_12-33-32`.

state=GUI_REPRODUCED_REFERENCE_REFRESHED; execution=0; archive=0; worktree_status=0; reference_publication=0; elapsed=32s; candidate=b40f402f35dd1d4b9a70a24f95b239b269a848cc

Execution log:

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
HEAD is now at cfcd6d2 RPC-106: handle absent HV feed in 3D mesh and honor GUI execution confirmation
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 3fd5e43d649a6c335bf439064298915890e38b5533586d06167ced07b39d9616
...                                                                      [100%]
=============================== warnings summary ===============================
../../../lib/python3.10/site-packages/matplotlib/projections/__init__.py:63
  /home/csoneira/.local/lib/python3.10/site-packages/matplotlib/projections/__init__.py:63: UserWarning: Unable to import Axes3D. This may be due to multiple versions of Matplotlib being installed (e.g. as a system package and as a pip package). As a result, the 3D projection is not available.
    warnings.warn("Unable to import Axes3D. This may be due to multiple versions of "

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
3 passed, 1 warning in 1.37s
1.615s preview enter
1.653s render enter 2D planar_rpc_2d
2.724s render return (29, None, 28)
2.823s PREVIEW PASS (29, None, 28)
2.824s GUI CHILD Resolve proposal ['/usr/bin/python3', '-u', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/run_proposal.py', '--proposal', 'example_01_rpc_irradiation', '--proposal-root', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/configs/specific/proposals', '--dimension', 'all', '--plan-only']
3.481s PLAN PASS
3.481s authorized single GUI confirmation Simulate proposal Simulate all fixed experiments in example_01_rpc_irradiation? This can take a long time and writes under results/.
3.481s GUI CHILD Proposal simulation ['/usr/bin/python3', '-u', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/run_proposal.py', '--proposal', 'example_01_rpc_irradiation', '--proposal-root', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/configs/specific/proposals', '--dimension', 'all', '--run-id', 'rpc106r_gui_2026-12-14_12-33-32', '--yes']
17.758s SIMULATION PASS
17.887s TIMELINE PASS
17.887s GUI CHILD Analyze results ['/usr/bin/python3', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/analyze_proposal.py', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/results/example_01_rpc_irradiation/rpc106r_gui_2026-12-14_12-33-32']
Timeout (0:00:20)!
Thread 0x000076a4d74ff640 (most recent call first):
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/gui/mrpc_gui.py", line 3987 in work
  File "/usr/lib/python3.10/threading.py", line 953 in run
  File "/usr/lib/python3.10/threading.py", line 1016 in _bootstrap_inner
  File "/usr/lib/python3.10/threading.py", line 973 in _bootstrap

Thread 0x000076a4ec7e8000 (most recent call first):
  File "/usr/lib/python3.10/tkinter/__init__.py", line 1458 in mainloop
  File "/home/csoneira/rpc-eqs-audit-artifacts/rpc106r-2026-12-14_12-33-32/reproduce_example_gui.py", line 249 in <module>
23.275s ANALYSIS PASS
23.358s COMPARISON {"final_state.npz:potential_V": {"old_shape": [812], "new_shape": [812], "equal": true, "max_abs_difference": 0.0}, "final_state.npz:x_nodes_m": {"old_shape": [29], "new_shape": [29], "equal": true, "max_abs_difference": 0.0}, "final_state.npz:z_nodes_m": {"old_shape": [28], "new_shape": [28], "equal": true, "max_abs_difference": 0.0}, "history.npz:time_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "history.npz:potential_V": {"old_shape": [514, 812], "new_shape": [514, 812], "equal": true, "max_abs_difference": 0.0}, "snapshots.npz:time_s": {"old_shape": [10], "new_shape": [10], "equal": true, "max_abs_difference": 0.0}, "snapshots.npz:potential_V": {"old_shape": [10, 812], "new_shape": [10, 812], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:time_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:accepted_dt_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:max_gap_field_change_fraction": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}}
23.358s CENTRE GAS VOLTAGE V [[0.0, 857.1388112987704], [19.0, 2999.9465489413055], [20.0, 2999.96890429232], [21.0, 2828.3132753386376], [30.0, 2770.004664522209], [119.0, 2769.987274720927], [120.0, 2769.9872747209224], [121.0, 2876.713204420982], [140.0, 2999.987418988215], [200.0, 2999.999999977995]]
23.358s STOP GUI preview/plan/run/analysis and exact numerical comparison passed
23.673s OUTCOME {'code': 0, 'reason': 'GUI preview/plan/run/analysis and exact numerical comparison passed'}
```

Comparison:

```json
{
  "simulation_input_digest": "3fd5e43d649a6c335bf439064298915890e38b5533586d06167ced07b39d9616",
  "reference_hashes": {
    "region_manifest.json": "d0e959b083df1ebf17598742fda1693fe6a1f3147475da1045e274716b291100",
    "points/planar_rpc_2d__p0001/manifest.json": "9dc444354f82172b3c92a106c13c51bf39bf1bb3414e895205bb034b248046c7",
    "points/planar_rpc_2d__p0001/diagnostics.npz": "4eca384840858503ffa7c22eced422a38762b163ddfcebb50e6b566874902350",
    "points/planar_rpc_2d__p0001/final_state.npz": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba",
    "points/planar_rpc_2d__p0001/history.npz": "0b93721a8aecfc83d9c9725c09206be8d450d313adc5d32afcfcb081494f78d5",
    "points/planar_rpc_2d__p0001/snapshots.npz": "c22b46d8a024f4de01958a0944fe5274b774367c2943e194ef07b1deacb15249"
  },
  "reproduction_hashes": {
    "region_manifest.json": "9993b9a3b50e13aa1932a8d317b18c63face8784b7ce9dceb4abc560fb775bfc",
    "points/planar_rpc_2d__p0001/manifest.json": "086f659ca2291ad5b9c8ecaaf98b62df0c8a8c45b7d3c5888ecf5ddbf9c8269c",
    "points/planar_rpc_2d__p0001/diagnostics.npz": "4eca384840858503ffa7c22eced422a38762b163ddfcebb50e6b566874902350",
    "points/planar_rpc_2d__p0001/final_state.npz": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba",
    "points/planar_rpc_2d__p0001/history.npz": "0b93721a8aecfc83d9c9725c09206be8d450d313adc5d32afcfcb081494f78d5",
    "points/planar_rpc_2d__p0001/snapshots.npz": "c22b46d8a024f4de01958a0944fe5274b774367c2943e194ef07b1deacb15249"
  },
  "comparisons": {
    "final_state.npz:potential_V": {
      "old_shape": [
        812
      ],
      "new_shape": [
        812
      ],
      "equal": true,
      "max_abs_difference": 0.0
    },
    "final_state.npz:x_nodes_m": {
      "old_shape": [
        29
      ],
      "new_shape": [
        29
      ],
      "equal": true,
      "max_abs_difference": 0.0
    },
    "final_state.npz:z_nodes_m": {
      "old_shape": [
        28
      ],
      "new_shape": [
        28
      ],
      "equal": true,
      "max_abs_difference": 0.0
    },
    "history.npz:time_s": {
      "old_shape": [
        514
      ],
      "new_shape": [
        514
      ],
      "equal": true,
      "max_abs_difference": 0.0
    },
    "history.npz:potential_V": {
      "old_shape": [
        514,
        812
      ],
      "new_shape": [
        514,
        812
      ],
      "equal": true,
      "max_abs_difference": 0.0
    },
    "snapshots.npz:time_s": {
      "old_shape": [
        10
      ],
      "new_shape": [
        10
      ],
      "equal": true,
      "max_abs_difference": 0.0
    },
    "snapshots.npz:potential_V": {
      "old_shape": [
        10,
        812
      ],
      "new_shape": [
        10,
        812
      ],
      "equal": true,
      "max_abs_difference": 0.0
    },
    "diagnostics.npz:time_s": {
      "old_shape": [
        514
      ],
      "new_shape": [
        514
      ],
      "equal": true,
      "max_abs_difference": 0.0
    },
    "diagnostics.npz:accepted_dt_s": {
      "old_shape": [
        514
      ],
      "new_shape": [
        514
      ],
      "equal": true,
      "max_abs_difference": 0.0
    },
    "diagnostics.npz:max_gap_field_change_fraction": {
      "old_shape": [
        514
      ],
      "new_shape": [
        514
      ],
      "equal": true,
      "max_abs_difference": 0.0
    }
  },
  "centre_gas_voltage_V": [
    [
      0.0,
      857.1388112987704
    ],
    [
      19.0,
      2999.9465489413055
    ],
    [
      20.0,
      2999.96890429232
    ],
    [
      21.0,
      2828.3132753386376
    ],
    [
      30.0,
      2770.004664522209
    ],
    [
      119.0,
      2769.987274720927
    ],
    [
      120.0,
      2769.9872747209224
    ],
    [
      121.0,
      2876.713204420982
    ],
    [
      140.0,
      2999.987418988215
    ],
    [
      200.0,
      2999.999999977995
    ]
  ],
  "exact_numerical_reproduction": true
}
```

Final status:

```text
```

Reference publication:

```text
To https://github.com/csoneira/rpc-electroquasistatic-simulation.git
   cfcd6d2..b40f402  b40f402f35dd1d4b9a70a24f95b239b269a848cc -> development/user-examples
```

Hashes:

```text
d14a878e8cf06dbb0caa3b961e67b5347395edd71051031dcd2fb4adef39b2e2  /home/csoneira/rpc-eqs-audit-artifacts/rpc106r-2026-12-14_12-33-32/execution.log
3d57ea1d19d64bcf9ade82425be7c47cac7773063a4e13c65580b2a1be40f722  /home/csoneira/rpc-eqs-audit-artifacts/rpc106r-2026-12-14_12-33-32/archive.log
f26fa55ccb60adab10bc4a6241a6fd5f841f7bcf5ad77835af361f6a550dc1b7  /home/csoneira/rpc-eqs-audit-artifacts/rpc106r-2026-12-14_12-33-32/outcome.txt
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /home/csoneira/rpc-eqs-audit-artifacts/rpc106r-2026-12-14_12-33-32/final-status.txt
```

CI on any refreshed reference remains for ChatGPT to verify. No merge or release.
