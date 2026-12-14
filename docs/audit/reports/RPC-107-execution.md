# RPC-107 execution

Source candidate: `078495071ed6d5a5cc718b275f7444d13443b6e6`. Current candidate: `9ff2284fe507107cf285c1de26344db8a68f419c`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc107-2026-12-14_12-38-45`.

state=GUI_REPRODUCED_REFERENCE_REFRESHED; execution=0; archive=0; worktree_status=0; reference_publication=0; elapsed=28s; candidate=9ff2284fe507107cf285c1de26344db8a68f419c

Execution log:

```text
From https://github.com/csoneira/rpc-electroquasistatic-simulation
   b40f402..0784950  development/user-examples -> origin/development/user-examples
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
Previous HEAD position was cfcd6d2 RPC-106: handle absent HV feed in 3D mesh and honor GUI execution confirmation
HEAD is now at 0784950 RPC-107: complete Example 01 tutorial and protect curated reference from execution
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 857a8ceadcb49389cbc0be306104f5c47d56028ac3d24cef26a54e0ef58922dc
.........                                                                [100%]
=============================== warnings summary ===============================
../../../lib/python3.10/site-packages/matplotlib/projections/__init__.py:63
  /home/csoneira/.local/lib/python3.10/site-packages/matplotlib/projections/__init__.py:63: UserWarning: Unable to import Axes3D. This may be due to multiple versions of Matplotlib being installed (e.g. as a system package and as a pip package). As a result, the 3D projection is not available.
    warnings.warn("Unable to import Axes3D. This may be due to multiple versions of "

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
9 passed, 1 warning in 1.61s
1.489s preview enter
1.518s render enter 2D planar_rpc_2d
2.502s render return (29, None, 28)
2.610s PREVIEW PASS (29, None, 28)
2.611s GUI CHILD Resolve proposal ['/usr/bin/python3', '-u', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/run_proposal.py', '--proposal', 'example_01_rpc_irradiation', '--proposal-root', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/configs/specific/proposals', '--dimension', 'all', '--plan-only']
3.222s PLAN PASS
3.223s authorized single GUI confirmation Simulate proposal Simulate all fixed experiments in example_01_rpc_irradiation? This can take a long time and writes under results/.
3.223s GUI CHILD Proposal simulation ['/usr/bin/python3', '-u', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/run_proposal.py', '--proposal', 'example_01_rpc_irradiation', '--proposal-root', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/configs/specific/proposals', '--dimension', 'all', '--run-id', 'rpc107_gui_2026-12-14_12-38-45', '--yes']
15.814s SIMULATION PASS
15.944s TIMELINE PASS
15.944s GUI CHILD Analyze results ['/usr/bin/python3', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/analyze_proposal.py', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/results/example_01_rpc_irradiation/rpc107_gui_2026-12-14_12-38-45']
19.379s ANALYSIS PASS
19.456s COMPARISON {"final_state.npz:potential_V": {"old_shape": [812], "new_shape": [812], "equal": true, "max_abs_difference": 0.0}, "final_state.npz:x_nodes_m": {"old_shape": [29], "new_shape": [29], "equal": true, "max_abs_difference": 0.0}, "final_state.npz:z_nodes_m": {"old_shape": [28], "new_shape": [28], "equal": true, "max_abs_difference": 0.0}, "history.npz:time_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "history.npz:potential_V": {"old_shape": [514, 812], "new_shape": [514, 812], "equal": true, "max_abs_difference": 0.0}, "snapshots.npz:time_s": {"old_shape": [10], "new_shape": [10], "equal": true, "max_abs_difference": 0.0}, "snapshots.npz:potential_V": {"old_shape": [10, 812], "new_shape": [10, 812], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:time_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:accepted_dt_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:max_gap_field_change_fraction": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}}
19.456s CENTRE GAS VOLTAGE V [[0.0, 857.1388112987704], [19.0, 2999.9465489413055], [20.0, 2999.96890429232], [21.0, 2828.3132753386376], [30.0, 2770.004664522209], [119.0, 2769.987274720927], [120.0, 2769.9872747209224], [121.0, 2876.713204420982], [140.0, 2999.987418988215], [200.0, 2999.999999977995]]
19.456s STOP GUI preview/plan/run/analysis and exact numerical comparison passed
19.653s OUTCOME {'code': 0, 'reason': 'GUI preview/plan/run/analysis and exact numerical comparison passed'}
```

Comparison:

```json
{
  "simulation_input_digest": "857a8ceadcb49389cbc0be306104f5c47d56028ac3d24cef26a54e0ef58922dc",
  "reference_hashes": {
    "region_manifest.json": "9993b9a3b50e13aa1932a8d317b18c63face8784b7ce9dceb4abc560fb775bfc",
    "points/planar_rpc_2d__p0001/manifest.json": "086f659ca2291ad5b9c8ecaaf98b62df0c8a8c45b7d3c5888ecf5ddbf9c8269c",
    "points/planar_rpc_2d__p0001/diagnostics.npz": "4eca384840858503ffa7c22eced422a38762b163ddfcebb50e6b566874902350",
    "points/planar_rpc_2d__p0001/final_state.npz": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba",
    "points/planar_rpc_2d__p0001/history.npz": "0b93721a8aecfc83d9c9725c09206be8d450d313adc5d32afcfcb081494f78d5",
    "points/planar_rpc_2d__p0001/snapshots.npz": "c22b46d8a024f4de01958a0944fe5274b774367c2943e194ef07b1deacb15249"
  },
  "reproduction_hashes": {
    "region_manifest.json": "faf01ea6e14ec4b39c1a0126b460a7ec7f2607f6d4608b8ccd8b00466f026d4d",
    "points/planar_rpc_2d__p0001/manifest.json": "b0844596008fcbc1f7a655c02cab737306ba44d3ffa3428e97b1bbcb94cad9b5",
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
   0784950..9ff2284  9ff2284fe507107cf285c1de26344db8a68f419c -> development/user-examples
```

Hashes:

```text
bbc526771a2ea577cf5caadf8b9b056e8c1b898f438dbc67d1de2804c9a1a22d  /home/csoneira/rpc-eqs-audit-artifacts/rpc107-2026-12-14_12-38-45/execution.log
3d57ea1d19d64bcf9ade82425be7c47cac7773063a4e13c65580b2a1be40f722  /home/csoneira/rpc-eqs-audit-artifacts/rpc107-2026-12-14_12-38-45/archive.log
c868d6f97df670ad542868eae67199fc488d109875b12674a459581bd4539d47  /home/csoneira/rpc-eqs-audit-artifacts/rpc107-2026-12-14_12-38-45/outcome.txt
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /home/csoneira/rpc-eqs-audit-artifacts/rpc107-2026-12-14_12-38-45/final-status.txt
```

CI on any refreshed reference remains for ChatGPT to verify. No merge or release.
