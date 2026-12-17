# RPC-196 execution report

**Outcome: EXECUTED.** The one authorized focused pytest command exited 0: **61 passed** in 13.48 s pytest time (14.056 s monotonic elapsed). All 12 new delta-execution cases passed; the 12 actual planar A output, 21 local-action and 16 planar-assembly tests also passed. No failures or skips.

## Candidate and environment

- Exact candidate: `b3bd1d5dbf3d20d26443db43d674705f2c2f95fc`, parent `ad53db9dc70901beab0e8a8b6a87695ca8ea72fd`, detached in the registered audit worktree.
- `/usr/bin/python3` 3.10.12; import origin `/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py`.
- `simulation_code_digest()`: `1d8d9fdb0a2a5d643533c872a961371b6c35bcee441e4de132af1d136c0cf033`.
- Command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_execution.py software/tests/test_microphysics_planar_eqs_output.py software/tests/test_microphysics_local_eqs_action.py software/tests/test_microphysics_planar_assembly.py`; exit 0, 61 passed, 13.48 s.
- Passing cases cover full/current, structured bypass and direct paths; independent source/receiver delta integration; matched species K; Jacobian and finite difference; split precision; zero flux; invalid mode/operation rejection; and the prior planar/provider/local-action/assembly regressions.
- Audit worktree was clean after execution. No benchmark or performance measurement, trajectory integration, full suite, hosted workflow or production campaign ran; no source or test files were changed during execution.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc196-2026-12-16_17-04-11`.

- `pytest.log` SHA-256 `21629ebd54ae777117b2e19d23ddfa89cfae243ca08f6f712a012ecdaba20fb5`
- `pytest-status.json` SHA-256 `db038b93f30e74873b7769d5a9d8f7ade8803a9190978a4f611714f98873b45c`
- `run_once.py` SHA-256 `0feaf02ad362a3facfec5dd74659c4eb62fdda3f3ab3f3f1a0922ab4309c3b72`
