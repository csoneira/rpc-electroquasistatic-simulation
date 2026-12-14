# RPC-109 execution

Source candidate: `cfef78443fc88b5c2722639543b9f2b0adc63289`. Current candidate: `3af88a148ec3ac0b9390134714dcf5d8ccfe980c`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc109-2026-12-14_13-14-20`.

state=GUI_REPRODUCED_REFERENCE_REFRESHED; execution=0; archive=0; worktree_status=0; reference_publication=0; elapsed=38s; candidate=3af88a148ec3ac0b9390134714dcf5d8ccfe980c

Execution log:

```text
From https://github.com/csoneira/rpc-electroquasistatic-simulation
 * [new branch]      development -> origin/development
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
Previous HEAD position was 0784950 RPC-107: complete Example 01 tutorial and protect curated reference from execution
HEAD is now at cfef784 Prepare RPC-EQS 0.2.0 package version and release notes
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 1638004ed4c4ddc601e3a30b3cc75be4ca6672ebd69b5eaea870d7afaf77eabb
version = "0.2.0"
.........                                                                [100%]
=============================== warnings summary ===============================
../../../lib/python3.10/site-packages/matplotlib/projections/__init__.py:63
  /home/csoneira/.local/lib/python3.10/site-packages/matplotlib/projections/__init__.py:63: UserWarning: Unable to import Axes3D. This may be due to multiple versions of Matplotlib being installed (e.g. as a system package and as a pip package). As a result, the 3D projection is not available.
    warnings.warn("Unable to import Axes3D. This may be due to multiple versions of "

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
9 passed, 1 warning in 4.26s
2.483s preview enter
2.550s render enter 2D planar_rpc_2d
4.147s render return (29, None, 28)
4.261s PREVIEW PASS (29, None, 28)
4.262s GUI CHILD Resolve proposal ['/usr/bin/python3', '-u', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/run_proposal.py', '--proposal', 'example_01_rpc_irradiation', '--proposal-root', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/configs/specific/proposals', '--dimension', 'all', '--plan-only']
5.247s PLAN PASS
5.247s authorized single GUI confirmation Simulate proposal Simulate all fixed experiments in example_01_rpc_irradiation? This can take a long time and writes under results/.
5.247s GUI CHILD Proposal simulation ['/usr/bin/python3', '-u', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/run_proposal.py', '--proposal', 'example_01_rpc_irradiation', '--proposal-root', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/configs/specific/proposals', '--dimension', 'all', '--run-id', 'rpc109_gui_2026-12-14_13-14-20', '--yes']
19.924s SIMULATION PASS
20.057s TIMELINE PASS
20.057s GUI CHILD Analyze results ['/usr/bin/python3', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/orchestration/analyze_proposal.py', '/home/csoneira/.local/state/rpc-eqs/audit-worktree/results/example_01_rpc_irradiation/rpc109_gui_2026-12-14_13-14-20']
Timeout (0:00:20)!
Thread 0x000078c4c9f6b640 (most recent call first):
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/gui/mrpc_gui.py", line 3987 in work
  File "/usr/lib/python3.10/threading.py", line 953 in run
  File "/usr/lib/python3.10/threading.py", line 1016 in _bootstrap_inner
  File "/usr/lib/python3.10/threading.py", line 973 in _bootstrap

Thread 0x000078c4df211000 (most recent call first):
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/cbook.py", line 1868 in _str_equal
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/text.py", line 1005 in set_color
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/text.py", line 175 in _reset_visual_defaults
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/text.py", line 139 in __init__
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/axis.py", line 172 in __init__
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/axis.py", line 368 in __init__
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/axis.py", line 1592 in _get_tick
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/axis.py", line 1664 in get_major_ticks
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/axis.py", line 1283 in _update_ticks
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/axis.py", line 1351 in get_tightbbox
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/artist.py", line 1402 in _get_tightbbox_for_layout_only
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/axes/_base.py", line 4554 in get_tightbbox
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/artist.py", line 1402 in _get_tightbbox_for_layout_only
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/_constrained_layout.py", line 641 in get_pos_and_bbox
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/_constrained_layout.py", line 388 in make_layout_margins
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/_constrained_layout.py", line 116 in do_constrained_layout
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/layout_engine.py", line 278 in execute
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/figure.py", line 3251 in draw
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/artist.py", line 71 in draw_wrapper
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/artist.py", line 94 in draw_wrapper
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/backends/backend_agg.py", line 382 in draw
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/backends/backend_tkagg.py", line 10 in draw
  File "/home/csoneira/.local/lib/python3.10/site-packages/matplotlib/backends/_backend_tk.py", line 274 in idle_draw
  File "/usr/lib/python3.10/tkinter/__init__.py", line 839 in callit
  File "/usr/lib/python3.10/tkinter/__init__.py", line 1921 in __call__
  File "/usr/lib/python3.10/tkinter/__init__.py", line 1458 in mainloop
  File "/home/csoneira/rpc-eqs-audit-artifacts/rpc109-2026-12-14_13-14-20/reproduce_example_gui.py", line 249 in <module>
24.465s ANALYSIS PASS
24.549s COMPARISON {"final_state.npz:potential_V": {"old_shape": [812], "new_shape": [812], "equal": true, "max_abs_difference": 0.0}, "final_state.npz:x_nodes_m": {"old_shape": [29], "new_shape": [29], "equal": true, "max_abs_difference": 0.0}, "final_state.npz:z_nodes_m": {"old_shape": [28], "new_shape": [28], "equal": true, "max_abs_difference": 0.0}, "history.npz:time_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "history.npz:potential_V": {"old_shape": [514, 812], "new_shape": [514, 812], "equal": true, "max_abs_difference": 0.0}, "snapshots.npz:time_s": {"old_shape": [10], "new_shape": [10], "equal": true, "max_abs_difference": 0.0}, "snapshots.npz:potential_V": {"old_shape": [10, 812], "new_shape": [10, 812], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:time_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:accepted_dt_s": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}, "diagnostics.npz:max_gap_field_change_fraction": {"old_shape": [514], "new_shape": [514], "equal": true, "max_abs_difference": 0.0}}
24.549s CENTRE GAS VOLTAGE V [[0.0, 857.1388112987704], [19.0, 2999.9465489413055], [20.0, 2999.96890429232], [21.0, 2828.3132753386376], [30.0, 2770.004664522209], [119.0, 2769.987274720927], [120.0, 2769.9872747209224], [121.0, 2876.713204420982], [140.0, 2999.987418988215], [200.0, 2999.999999977995]]
24.549s STOP GUI preview/plan/run/analysis and exact numerical comparison passed
24.803s OUTCOME {'code': 0, 'reason': 'GUI preview/plan/run/analysis and exact numerical comparison passed'}
```

Comparison:

```json
{
  "simulation_input_digest": "1638004ed4c4ddc601e3a30b3cc75be4ca6672ebd69b5eaea870d7afaf77eabb",
  "reference_hashes": {
    "region_manifest.json": "faf01ea6e14ec4b39c1a0126b460a7ec7f2607f6d4608b8ccd8b00466f026d4d",
    "points/planar_rpc_2d__p0001/manifest.json": "b0844596008fcbc1f7a655c02cab737306ba44d3ffa3428e97b1bbcb94cad9b5",
    "points/planar_rpc_2d__p0001/diagnostics.npz": "4eca384840858503ffa7c22eced422a38762b163ddfcebb50e6b566874902350",
    "points/planar_rpc_2d__p0001/final_state.npz": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba",
    "points/planar_rpc_2d__p0001/history.npz": "0b93721a8aecfc83d9c9725c09206be8d450d313adc5d32afcfcb081494f78d5",
    "points/planar_rpc_2d__p0001/snapshots.npz": "c22b46d8a024f4de01958a0944fe5274b774367c2943e194ef07b1deacb15249"
  },
  "reproduction_hashes": {
    "region_manifest.json": "bb794cd9eb99430a45eb769f74c08a2c89254b39f133170cf2521d4da353e4e6",
    "points/planar_rpc_2d__p0001/manifest.json": "1e420c7c02337f896b248235b6707352c5400917072adcbab13f4aa30bbdaaba",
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
   cfef784..3af88a1  3af88a148ec3ac0b9390134714dcf5d8ccfe980c -> development
```

Hashes:

```text
e0b872ccb86d1a59a80cf694148693b5ac0dad4202cc3eaf2961d41f689b50ad  /home/csoneira/rpc-eqs-audit-artifacts/rpc109-2026-12-14_13-14-20/execution.log
3d57ea1d19d64bcf9ade82425be7c47cac7773063a4e13c65580b2a1be40f722  /home/csoneira/rpc-eqs-audit-artifacts/rpc109-2026-12-14_13-14-20/archive.log
85dfe656aea6fc90bde1ec8572b17a2d83bbf30277d6174d97e1e7b9de1e9084  /home/csoneira/rpc-eqs-audit-artifacts/rpc109-2026-12-14_13-14-20/outcome.txt
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /home/csoneira/rpc-eqs-audit-artifacts/rpc109-2026-12-14_13-14-20/final-status.txt
```

CI on any refreshed reference remains for ChatGPT to verify before development-to-test promotion. No merge or tag in this packet.
