# RPC-192 execution report

**Outcome: EXECUTED.** The one authorized focused pytest command exited 0: **52 passed** in 5.63 s pytest time (6.172 s monotonic elapsed). All eight Newton contract tests that failed before the mixin default correction now pass, and the six new ordinary-2D integration cases remain passing. No test was changed and no tolerance was relaxed.

## Candidate and environment

- Exact candidate: `33fcb705b37808d7a90022b3bb19e1cad3fca380`, parent `3f4f724e851a2f8dc606ebf3632e019ddcad0b75`, checked out detached in the registered audit worktree.
- `/usr/bin/python3` 3.10.12; import origin `/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py`.
- `simulation_code_digest()`: `23227c7f6f2b913439281b0970d1d424a080cc5fce08726b7c1e93d9c45ebe9c`.
- Focused command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_ordinary_2d_integration.py software/tests/test_microphysics_local_eqs_action.py software/tests/test_planar_eqs_verification.py software/tests/test_newton_contract.py`; exit 0, 52 passed, 5.63 s.
- The solver mixin's class-level `None` default restores compatibility for test-local `RPC2DLinearSolverMixin` models while the production spatial model retains explicit instance-level opt-in. The focused run confirms Newton control, ordinary-2D integration routing, local action, planar EQS and solver contract tests pass together.
- Audit worktree was clean after execution. No benchmark, full suite, hosted workflow or production simulation ran; no source or test files were changed during execution.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc192-2026-12-16_16-29-54`.

- `pytest.log` SHA-256 `722d128a2c0514b72fb02fa17332631936fe85d9a20b71dc6d193f6f76add67c`
- `pytest-status.json` SHA-256 `7ae391991484296b8a6ad7b561150d747390232f568da6bf06f45d3c8febfcd1`
- `run_once.py` SHA-256 `3b0f668284fde4b9f412b2da3c6ff84315954dc0d50dfabb22eb79f9017e23ad`
