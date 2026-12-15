# RPC-112 execution

Source candidate: `da53631d4e164f04a14e241b6cc6446453663c36`. Current candidate: `9abe956fa35ec4541957bb15b291aa598774971c`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc112-2026-12-14_13-55-12`.

state=GUI_REPRODUCED_REFERENCE_REFRESHED; execution=0; archive=0; worktree_status=0; reference_publication=0; elapsed=34s; candidate=9abe956fa35ec4541957bb15b291aa598774971c

Execution log:

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
da53631d4e164f04a14e241b6cc6446453663c36	refs/heads/develop
From https://github.com/csoneira/rpc-electroquasistatic-simulation
 * [new branch]      develop    -> origin/develop
Previous HEAD position was cfef784 Prepare RPC-EQS 0.2.0 package version and release notes
HEAD is now at da53631 Prepare v0.3.0 and adopt develop branch convention
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849
version = "0.3.0"
.........                                                                [100%]
=============================== warnings summary ===============================
../../../lib/python3.10/site-packages/matplotlib/projections/__init__.py:63
  /home/csoneira/.local/lib/python3.10/site-packages/matplotlib/projections/__init__.py:63: UserWarning: Unable to import Axes3D. This may be due to multiple versions of Matplotlib being installed (e.g. as a system package and as a pip package). As a result, the 3D projection is not available.
    warnings.warn("Unable to import Axes3D. This may be due to multiple versions of "

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
9 passed, 1 warning in 3.16s
1.765s preview enter
1.795s render enter 2D planar_rpc_2d
2.856s render return (29, None, 28)
2.972s PREVIEW PASS (29, None, 28)
2.973s GUI CHILD Resolve proposal ['/usr/bin/python3', '-u', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/run_proposal.py', '--proposal', 'example_01_rpc_irradiation', '--proposal-root', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/configs/specific/proposals', '--dimension', 'all', '--plan-only']
3.578s PLAN PASS
3.578s authorized single GUI confirmation Simulate proposal Simulate all fixed experiments in example_01_rpc_irradiation? This can take a long time and writes under results/.
3.578s GUI CHILD Proposal simulation ['/usr/bin/python3', '-u', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/run_proposal.py', '--proposal', 'example_01_rpc_irradiation', '--proposal-root', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/configs/specific/proposals', '--dimension', 'all', '--run-id', 'rpc112_gui_2026-12-14_13-55-12', '--yes']
17.072s SIMULATION PASS
17.202s TIMELINE PASS
17.202s GUI CHILD Analyze results ['/usr/bin/python3', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/analyze_proposal.py', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/results/example_01_rpc_irradiation/rpc112_gui_2026-12-14_13-55-12']
Timeout (0:00:20)!
Thread 0x00007c88aecff640 (most recent call first):
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/gui/mrpc_gui.py", line 3987 in work
  File "/usr/lib/python3.10/threading.py", line 953 in run
  File "/usr/lib/python3.10/threading.py", line 1016 in _bootstrap_inner
  File "/usr/lib/python3.10/threading.py", line 973 in _bootstrap

Thread 0x00007c88c4103000 (most recent call first):
  File "/usr/lib/python3.10/tkinter/__init__.py", line 1458 in mainloop
  File "/home/csoneira/rpc-eqs-audit-artifacts/rpc112-2026-12-14_13-55-12/reproduce_example_gui.py", line 249 in <module>
20.673s ANALYSIS PASS
20.752s COMPARISON {"final_state.npz:potential_V": {"old_shape": [812], "new_shape": [812], "equal": true, "max_abs_difference": 0.0}, "final_state.npz:x_nodes_m": {"old_shape": [29], "new_shape": [29], "equal": true, "max_abs_difference": 0.0}, "final_state.npz:z_nodes_m": {"old_shape": [28], "new_shape": [28], "equal": true, "max_abs_difference": 0.0}, "history.npz:time_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "history.npz:potential_V": {"old_shape": [514, 812], "new_shape": [514, 812], "equal": true, "max_abs_difference": 0.0}, "snapshots.npz:time_s": {"old_shape": [10], "new_shape": [10], "equal": true, "max_abs_difference": 0.0}, "snapshots.npz:potential_V": {"old_shape": [10, 812], "new_shape": [10, 812], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:time_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:accepted_dt_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:max_gap_field_change_fraction": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}}
20.753s CENTRE GAS VOLTAGE V [[0.0, 857.1388112987704], [19.0, 2999.9465489413055], [20.0, 2999.96890429232], [21.0, 2828.3132753386376], [30.0, 2770.004664522209], [119.0, 2769.987274720927], [120.0, 2769.9872747209224], [121.0, 2876.713204420982], [140.0, 2999.987418988215], [200.0, 2999.999999977995]]
20.753s STOP GUI preview/plan/run/analysis and exact numerical comparison passed
20.994s OUTCOME {'code': 0, 'reason': 'GUI preview/plan/run/analysis and exact numerical comparison passed'}
```

Comparison:

```json
{
  "simulation_input_digest": "cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849",
  "reference_hashes": {
    "region_manifest.json": "bb794cd9eb99430a45eb769f74c08a2c89254b39f133170cf2521d4da353e4e6",
    "points/planar_rpc_2d__p0001/manifest.json": "1e420c7c02337f896b248235b6707352c5400917072adcbab13f4aa30bbdaaba",
    "points/planar_rpc_2d__p0001/diagnostics.npz": "4eca384840858503ffa7c22eced422a38762b163ddfcebb50e6b566874902350",
    "points/planar_rpc_2d__p0001/final_state.npz": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba",
    "points/planar_rpc_2d__p0001/history.npz": "0b93721a8aecfc83d9c9725c09206be8d450d313adc5d32afcfcb081494f78d5",
    "points/planar_rpc_2d__p0001/snapshots.npz": "c22b46d8a024f4de01958a0944fe5274b774367c2943e194ef07b1deacb15249"
  },
  "reproduction_hashes": {
    "region_manifest.json": "cbf508e54a5c8ff733bf4f7ef8acd85c2ca2e05c8ad8f1b641117b3e1ffd4d91",
    "points/planar_rpc_2d__p0001/manifest.json": "dbdec28528fd7871fa5b593aad7efea0c0a86237f9a4e2ba321185474603bcf6",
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

Verified remote refs:

```text
da53631d4e164f04a14e241b6cc6446453663c36	refs/heads/develop
```

Final status:

```text
```

Reference publication:

```text
To https://github.com/csoneira/rpc-electroquasistatic-simulation.git
   da53631..9abe956  9abe956fa35ec4541957bb15b291aa598774971c -> develop
```

Hashes:

```text
f50fd77ad283cba581be92cb6afcc4c01877bf6d114121c595ab8f36646ddc48  /home/csoneira/rpc-eqs-audit-artifacts/rpc112-2026-12-14_13-55-12/execution.log
3d57ea1d19d64bcf9ade82425be7c47cac7773063a4e13c65580b2a1be40f722  /home/csoneira/rpc-eqs-audit-artifacts/rpc112-2026-12-14_13-55-12/archive.log
74c00677d8ef7ef7c6e8dd354ef517c9eb6648481daf2a5b3e9221f94f796220  /home/csoneira/rpc-eqs-audit-artifacts/rpc112-2026-12-14_13-55-12/outcome.txt
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /home/csoneira/rpc-eqs-audit-artifacts/rpc112-2026-12-14_13-55-12/final-status.txt
```

CI on any refreshed reference remains for ChatGPT to verify before develop-to-test promotion. No merge or tag in this packet.
