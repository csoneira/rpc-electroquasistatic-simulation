# RPC-200 execution report

**Outcome: EXECUTED.** The one authorized focused pytest command exited 0: **78 passed** in 9.06 s pytest time (9.670 s monotonic elapsed). All ten new three-mode trajectory cases passed; existing delta execution, split integration, continuation, restart/precision and collective-invariant cases also passed. No failures or skips.

## Candidate and environment

- Exact candidate: `fa2941e855a05600f26ef0b3ffe838be00f37636`, parent `bed747901c65369d5c3edc3512fba85088baeb9e`, detached in the registered audit worktree.
- `/usr/bin/python3` 3.10.12; import origin `/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py`.
- `simulation_code_digest()`: `46814e59ecc5fd6902f64185217595cd29e9f657a9f994e89beb288b0751c1e2`.
- Command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_trajectory.py software/tests/test_microphysics_delta_execution.py software/tests/test_microphysics_split_integration.py software/tests/test_split_eqs.py software/tests/test_collective_floating_charge.py`; exit 0, 78 passed, 9.06 s.
- The trajectory assertions cover native/full/structured modes over four timed steps and stationary results, current and charge certificates, actual split fields and prescribed boundaries, unique trial metadata, current-only/paired routing, structural kernels and rejection behavior. Existing split restart, precision, continuation and collective charge invariants passed in the same command.
- One non-failing Matplotlib warning reported Axes3D unavailable due to multiple Matplotlib installations. The 78 tests passed.
- Audit worktree was clean after execution. No benchmark, full suite, hosted workflow or production campaign ran; no source or test files were changed during execution.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc200-2026-12-16_17-35-49`.

- `pytest.log` SHA-256 `5ce87ad11b1533c578bcf1bf7696627af49f393cd96318b44493b8a656fd1791`
- `pytest-status.json` SHA-256 `a5fedcf68de684416ddab846912e79c22fda5bd79e79e2786fea05074749f9a2`
- `run_once.py` SHA-256 `4b5a51c4dd9e057d7473f5015d503926ed6dda4f76b9ed8083109eca5ed00c25`
