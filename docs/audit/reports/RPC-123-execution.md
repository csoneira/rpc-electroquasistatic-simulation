# RPC-123 retained split shutdown diagnostic

Candidate: `6eba1ae9f83b1731032735b4de5e9120352a568e`. Artifacts: `/home/csoneira/rpc-eqs-audit-artifacts/rpc123-2026-12-15_13-23-19`.

state=BLOCKED; preflight_and_evidence_exit=1; numerical_exit=1; elapsed=3s

Execution and plan summary:

```text
worktree /home/csoneira/.local/state/rpc-eqs/audit-worktree
HEAD is now at 6eba1ae Correct balanced Newton recovery test preconditions without changing solver
/usr/bin/python3 3.10.12 (main, Dec  2 2026, 15:13:05) [GCC 11.4.0] 2.2.6 1.14.1 9fc66764c7566db6b559e08c92ff4d246ed22e0727f59ec17ddeab972a1fb57a
version = "0.3.0"
RPC123_ARTIFACT_INVENTORY {"before": {"expected_path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc046-aaa9bf9-20261209/shutdown/ramp_002_before.npz", "expected_sha256": "31958d9ac35a27b92d1f0d9da235f702d595ed14f180416d252c3a02790248eb", "selected": null, "examined": []}, "seed": {"expected_path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc041-UZoM7OfN/segment_point/final_state.npz", "expected_sha256": "8eeb0f752ee5b2e7c6db5e03e1b4376bb0625c462b41301545e229ce9756bd67", "selected": null, "examined": [{"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc102-af8e755-2026-12-14T110026Z/reference/points/planar_rpc_2d__p0001/final_state.npz", "bytes": 6570, "sha256": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba", "match": false}, {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc103-7bfb1d4-2026-12-14T114316Z/reference_copy/points/planar_rpc_2d__p0001/final_state.npz", "bytes": 6570, "sha256": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba", "match": false}, {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc106r-2026-12-14_12-33-32/rpc106r_gui_2026-12-14_12-33-32/points/planar_rpc_2d__p0001/final_state.npz", "bytes": 6570, "sha256": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba", "match": false}, {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc107-2026-12-14_12-38-45/rpc107_gui_2026-12-14_12-38-45/points/planar_rpc_2d__p0001/final_state.npz", "bytes": 6570, "sha256": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba", "match": false}, {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc109-2026-12-14_13-14-20/rpc109_gui_2026-12-14_13-14-20/points/planar_rpc_2d__p0001/final_state.npz", "bytes": 6570, "sha256": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba", "match": false}, {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc112-2026-12-14_13-55-12/rpc112_gui_2026-12-14_13-55-12/points/planar_rpc_2d__p0001/final_state.npz", "bytes": 6570, "sha256": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba", "match": false}, {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc117-2026-12-15_09-29-22/run/points/disk_spacers_direct__p0001/final_state.npz", "bytes": 36780, "sha256": "6f1a4d15621d8b433ac635e3ad6af5dc605782998a064aa6a2ec217fa62c8d5f", "match": false}, {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc120-2026-12-15_10-28-21/run/points/disk_spacers_direct__p0001/final_state.npz", "bytes": 36785, "sha256": "e7fe744c736d254a9a7c5d2df1f2db18efe40f038b5cf0fd95c1100810bbcd93", "match": false}, {"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc121-2026-12-15_10-32-51/run/points/disk_spacers_direct__p0001/final_state.npz", "bytes": 39545, "sha256": "8ce71fe2ac3228841aa8d478fef227a3f3a8e9d61130a0d9278f92821cfc0a80", "match": false}]}, "C": {"expected_path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/frame2_self_C.npz", "expected_sha256": "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe", "selected": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/frame2_self_C.npz", "examined": [{"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/frame2_self_C.npz", "bytes": 59060, "sha256": "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe", "match": true}]}, "G": {"expected_path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/frame2_self_G.npz", "expected_sha256": "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2", "selected": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/frame2_self_G.npz", "examined": [{"path": "/home/csoneira/rpc-eqs-audit-artifacts/rpc116-2026-12-15_09-02-44/frame2_self_G.npz", "bytes": 17736, "sha256": "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2", "match": true}]}}
Traceback (most recent call last):
  File "/home/csoneira/rpc-eqs-audit-artifacts/rpc123-2026-12-15_13-23-19/shutdown.py", line 92, in <module>
    raise FileNotFoundError("Required exact historical inputs unavailable in bounded search: "
FileNotFoundError: Required exact historical inputs unavailable in bounded search: before, seed
```

Worktree status:

```text
```

Evidence hashes (primary diagnostics):

```text
0d23992635683eb54d3f7465ed5193c0bbd1779a0562ea5092ad749129f7f6ea  ./artifact_inventory.json
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./final-status.txt
4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  ./run-exit.txt
d28ce08bbb0912b89bba56e11b5792ff78fbd4e68fa4b4ff1cc018c6dc1d4c30  ./run.log
fe9ffa577c8ed469570b1a32756055d3e08025ee06031a784305bb41d9c40fd1  ./shutdown.py
```

Diagnostic only; no native split cycle or independent spatial verification implied.
