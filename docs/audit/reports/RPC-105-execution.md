# RPC-105 execution

Candidate: `26debb9e941d36afdb80dad19e389cf76db7334b`. Status: **PARTIAL/BLOCKED**.

Diagnostic exit=2; status exit=0; elapsed=7s; state=PARTIAL/BLOCKED

Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc105-2026-12-14_12-15-50`.

Execution log (last 60 lines):

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
Checking interpreter /usr/bin/python3
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 /home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py
  0.000s import GUI
  0.076s construct GUI
  0.511s proposal select enter
  0.521s proposal select return
  2.026s startup worker idle; preview enter
  2.063s  2.063s  preview callback returnrender enter  True2D
 planar_rpc_2d
Traceback (most recent call last):
  File "/home/csoneira/rpc-eqs-audit-artifacts/rpc105-2026-12-14_12-15-50/diagnose_example_preview.py", line 55, in render
    result = original_render(info)
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/gui/mrpc_gui.py", line 2140, in _render_preview
    axes_3d = gm._mesh(spec_3d, setup_3d, cfg_3d)
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_analysis/shared/geometry_mesh.py", line 73, in _mesh
    return shell._build_x_axis(mesh_cfg), shell._build_y_axis(mesh_cfg), shell._build_z_axis(mesh_cfg)
  File "/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/spatial_model_3d_geometry.py", line 631, in _build_y_axis
    feed_center = float(feed.get("detector_tap_y_mm", 0.0)) * 1e-3
AttributeError: 'NoneType' object has no attribute 'get'
  5.649s STOP DIALOG Task failed: Geometry preview: 'NoneType' object has no attribute 'get'
  5.649s outcome {'code': 2, 'reason': "DIALOG Task failed: Geometry preview: 'NoneType' object has no attribute 'get'"}
  5.649s activity:

[Load analysis timeline] started
[Load analysis timeline] complete

[Geometry preview] started
[Geometry preview] 'NoneType' object has no attribute 'get'


```

Final status:

```text
```

Hashes:

```text
166e4c3db9e33c611230ea59f49a511a9a2bf6ebd13bfa617d0b614fc8858215  /home/csoneira/rpc-eqs-audit-artifacts/rpc105-2026-12-14_12-15-50/execution.log
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /home/csoneira/rpc-eqs-audit-artifacts/rpc105-2026-12-14_12-15-50/final-status.txt
47eabbfd354cc3f980603804c2b447e8f69e516571d32a65d4da9de49931afbc  /home/csoneira/rpc-eqs-audit-artifacts/rpc105-2026-12-14_12-15-50/outcome.txt
12d706aecac2da17b5edfae21a38faf943b18deb41959199524dcd8d0ad774eb  /home/csoneira/rpc-eqs-audit-artifacts/rpc105-2026-12-14_12-15-50/start.txt
41a00f45c119f1bca768d98b3c5f82e45c9497b4b13999bcabbcf50a711bac31  /home/csoneira/rpc-eqs-audit-artifacts/rpc105-2026-12-14_12-15-50/end.txt
```

No simulation, analysis, source repair or merge authorized. Return ownership to ChatGPT.
