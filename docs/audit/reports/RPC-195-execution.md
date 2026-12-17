# RPC-195 execution report

**Outcome: EXECUTED.** The one authorized focused pytest command exited 0: **90 passed** in 10.59 s pytest time (11.097 s monotonic elapsed). All 12 new planar F-to-A output cases passed, as did the profile-output, planar-assembly, kernel-projection, physical-kernel and local-EQS-output regressions. No failures or skips.

## Candidate and environment

- Exact candidate: `0143b2ba9fd2293af5c2b7c0fb0014b44d406540`, parent `5b238a2d6e2f5a67367cb1e51ee77e8e816a535e`, detached in the registered audit worktree.
- `/usr/bin/python3` 3.10.12; import origin `/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py`.
- `simulation_code_digest()`: `f6c26d2b855959a7c488c2db416e03760a9b44902ae5dfd5fb0993478d08dc68`.
- Command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_planar_eqs_output.py software/tests/test_microphysics_profile_output.py software/tests/test_microphysics_planar_assembly.py software/tests/test_kernel_projection.py software/tests/test_physical_kernel.py software/tests/test_microphysics_local_eqs_output.py`; exit 0, 90 passed, 10.59 s.
- The new cases exercise external provider/state/coverage validation, independent source and receiver integration, actual nodal mapping, split sub-ULP matching, zero flux and immutable outputs. Existing projection and physical-kernel checks passed unchanged.
- Audit worktree was clean after execution. No benchmark, full suite, hosted workflow or production campaign ran; no source or test files were changed during execution.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc195-2026-12-16_16-50-54`.

- `pytest.log` SHA-256 `bd944ea09965c8c9374cc22895d36580343bd07805d145a097ab6a37ee8072ec`
- `pytest-status.json` SHA-256 `a63c67cf4b498115a17cc8a582eafbd67a9092d5adfe908cd06837b6aa3ae4e7`
- `run_once.py` SHA-256 `8ca4a1d58a18596fb0587f6f2d783e02f5bb64618bed9241fc09516d4376ff08`
