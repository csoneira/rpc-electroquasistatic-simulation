# RPC-193 execution report

**Outcome: EXECUTED.** The one authorized focused pytest command exited 0: **70 passed** in 5.96 s pytest time (6.570 s monotonic elapsed). All seven new split-integration cases passed, with no failures or skips.

## Candidate and environment

- Exact candidate: `df138c3435b71917f61b1efce07e1111940ff1e1`, parent `f747ff6cdae19b043e0a2fc1ac7d7633aa0ad3a4`, checked out detached in the registered audit worktree.
- `/usr/bin/python3` 3.10.12; import origin `/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py`.
- `simulation_code_digest()`: `42f516a930be1d37d9d37114816063960a20613385d468d386908fff1ceabfbc`.
- Command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_split_integration.py software/tests/test_microphysics_local_eqs_action.py software/tests/test_split_eqs.py software/tests/test_collective_floating_charge.py`; exit 0, 70 passed, 5.96 s.
- The new integration tests cover modular/native transient and stationary equivalence in both dimensions, explicit routing while retaining structural kernels, flat-branch continuation and rejection of unsupported/nonlocal or invalid opt-in.
- Existing split and collective tests passed alongside them, covering total-charge conservation, stationary physical-current constraints, continuation certificates, split-state checkpoint/restart preservation, analytical capacitive division, edge-current resolution, and precision regressions.
- One non-failing Matplotlib warning stated that Axes3D could not be imported due to multiple Matplotlib installations; the 70 tests still passed.
- Audit worktree was clean after execution. No benchmark, full suite, hosted workflow or production campaign ran; no source or test files were changed during execution.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc193-2026-12-16_16-38-31`.

- `pytest.log` SHA-256 `151f04c8ee7243bff3e5214985c65cdf51c881c3d7a89d57fdc470d7e0963e01`
- `pytest-status.json` SHA-256 `71aa57f7378a2dac58ba49618ccdcb4d96320f427015e213f751a31d5fb4765a`
- `run_once.py` SHA-256 `df0d60060576a5e6b20eca601823bdf8dd93680ec762ee8436b60dbd55cb73e1`
