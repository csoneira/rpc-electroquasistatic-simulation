# RPC-194 execution report

**Outcome: EXECUTED.** The one authorized focused pytest command exited 0: **57 passed** in 5.88 s pytest time (6.297 s monotonic elapsed). The 11 new ordinary-stationary cases passed, with no failures or skips; existing Newton, planar, collective, transient ordinary-2D and split regressions also passed.

## Candidate and environment

- Exact candidate: `387ffe3396fae6cc6ede828de2f10b07ffc8ae29`, parent `72e7518a365be70ea0db48db1c39da8a714d9e83`, detached in the registered audit worktree.
- `/usr/bin/python3` 3.10.12; import origin `/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py`.
- `simulation_code_digest()`: `432a19cf63d7ea4bfc6b47d6c6375b9c29691d66a295a613786a9e5f2bbd673c`.
- Command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_ordinary_stationary_integration.py software/tests/test_planar_eqs_verification.py software/tests/test_collective_floating_charge.py software/tests/test_newton_contract.py software/tests/test_microphysics_split_integration.py software/tests/test_microphysics_ordinary_2d_integration.py`; exit 0, 57 passed, 5.88 s.
- The new cases exercise native/modular stationary balance and routing in 2D/3D, structural/collective constraints and flat-branch rejection. The included prior suites retain coverage for Newton control, transient paths, split continuation and ordinary 2D integration.
- Audit worktree was clean after execution. No benchmark, full suite, hosted workflow or production campaign ran; no source or test files were changed during execution.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc194-2026-12-16_16-44-06`.

- `pytest.log` SHA-256 `9965fe973ceded879cdd2c178b9e4dcf88716c48fdad8793f78dfdad0d59af87`
- `pytest-status.json` SHA-256 `f8114fed27c17ca50d7cfa28d5311232866289c40c211ccb67cc43b6d3f36734`
- `run_once.py` SHA-256 `fef1ce4474e970ad74d993ea34db418b3287dea570aaa4056c98ffb86a53fbeb`
