# RPC-203 execution report

**Outcome: EXECUTED.** Source preflight passed and the one authorized focused pytest command exited 0: **88 passed** in 7.39 s pytest time (7.905 s monotonic elapsed). All 25 IDs that failed in RPC-201/RPC-202 now pass, along with all 15 new stationary cases and the existing Newton, planar, collective, delta and trajectory regressions. No failures or skips.

## Candidate and source provenance

- Exact candidate: `e806ac763d214f3a53ee26ac5559dfc1b5bac665`, parent `93e10c430479cbb97ebcd5949e6b2520a293d524`, detached in the registered audit worktree.
- `/usr/bin/python3` 3.10.12; import origin `/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py`.
- `simulation_code_digest()`: `63e670599fdbc5d6b6de24e9cc00a9032ae6c2ca7e9d6109892e90cd9e0717a9`.
- `eqs_solver.py` at candidate worktree matched `git show HEAD:<path>` byte-for-byte, SHA-256 `f8146d00fe52d7fa866eaf864b4dd1aef2ecb9a23a2c08f1cfafab97995960a4`. Imported module and loaded function source paths both resolve to that candidate file.
- Loaded source uses `delta_execution` for binding construction, closure evaluation, structural-kernel predicate and Jacobian dispatch. It retains `delta = linear_report.solution[:vf.size]` as the numerical Newton increment. There is no `delta.evaluate` or `delta is None` predicate in the function.

## Verification

Command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_stationary.py software/tests/test_microphysics_ordinary_stationary_integration.py software/tests/test_microphysics_delta_execution.py software/tests/test_microphysics_delta_trajectory.py software/tests/test_planar_eqs_verification.py software/tests/test_collective_floating_charge.py software/tests/test_newton_contract.py`; exit 0, 88 passed, 7.39 s.

The passing suite verifies native and three-mode stationary equivalence, structural routing, distinct trial identities, independent current certificates, Newton and collective contracts, and the previous ordinary/split trajectory coverage. No benchmark or production run occurred; tests, tolerances and numerical source beyond the authorized binding rename were not changed during execution. Audit worktree was clean after execution.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc203-2026-12-16_18-09-22`.

- `environment.txt` SHA-256 `65c45a28f2ac76141f79fee2ddc5b543a116929997f2c0828c42028bd7c0f274`
- `source-verification.log` SHA-256 `ed547e6c9ab39782e11ace6e91f866aa5d344127260e4f9f457b1e3174089d61`
- `verify_source.py` SHA-256 `c55c09a83fba00eed658598437146c1853196067aae0159655844b135330e093`
- `pytest.log` SHA-256 `719d3a025ee0646540bf86a348c3e475b8b8a5b31b66cfdfa5aadb5be986986a`
- `pytest-status.json` SHA-256 `9d41ed02d3cdaa6b938005c88e7f79b18e3164e9d0b84526f16739f4b5e1a693`
- `run_once.py` SHA-256 `ceca264b8e819d75a2cd383da40ab33bfc14ba83538acdaa882fc45af86373b4`
