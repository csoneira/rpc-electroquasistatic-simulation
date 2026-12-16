# RPC-204 execution report

**Outcome: EXECUTED.** The one authorized focused pytest command exited 0: **127 passed** in 15.49 s pytest time (15.945 s monotonic elapsed). All 22 new native-2D represented-strip cases passed, as did the three-path and prior 3D regressions; no failures or skips.

## Candidate and environment

- Exact candidate: `484102b1a117399bb7b8ea026d3739581ce1aba3`, parent `7d7575096049a17dbb95c8b4dfaa56df659f2094`, detached in the registered audit worktree.
- `/usr/bin/python3` 3.10.12; import origin `/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py`.
- `simulation_code_digest()`: `c203a0fd7131b46c35e3d76767782a38e40f057d2d0cca94552dd08a483545f4`.
- Command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_execution.py software/tests/test_microphysics_delta_trajectory.py software/tests/test_microphysics_delta_stationary.py software/tests/test_microphysics_planar_assembly.py software/tests/test_microphysics_planar_eqs_output.py software/tests/test_microphysics_profile_output.py software/tests/test_microphysics_local_eqs_action.py`; exit 0, 127 passed, 15.49 s.
- Passing native-2D coverage includes mixed fields, split sub-ULP precision, nonuniform native flux, nonlocal-profile rejection, three-mode trajectories, stationary solutions, current/Jacobian certificates, and structural routing. Existing matched 3D provider, action, assembly and delta regressions also passed.
- Audit worktree was clean after execution. No benchmark, full suite, hosted workflow or production campaign ran; no source or test files were changed during execution.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc204-2026-12-16_18-19-26`.

- `pytest.log` SHA-256 `ed8b7ed27b5c437c9f8bcbede464efe949e01702c8bd08d366753a1269a871cd`
- `pytest-status.json` SHA-256 `c67d97346ff3366c21387bc7a5e79cd58352667e471f0301276973e8a1c01748`
- `run_once.py` SHA-256 `4a425c6ed7fedb822a6969d324e24f09f7c8b02d1148bf95a6a4d7f3c089114b`
