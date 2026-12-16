# RPC-191 execution report

**Outcome: PARTIAL.** The one authorized focused pytest command exited 1 after 6.988 s monotonic elapsed: 44 passed, 8 failed. All eight failures are existing Newton contract tests in `test_newton_contract.py`; each fixture's lightweight `Model` lacks `_experimental_local_action`, which the new 2D solver path now reads. No retry or repair was performed. The six cases in the new ordinary-2D integration test module passed; the failures are confined to the Newton contract module.

## Execution identity and scope

- Candidate: `1f82d5755210d6d226202911fe1544c9e4d7b374`, exact detached registered audit worktree. Candidate parent was `37139b45fa91b71025b042764736ad4fbc24c658`; authorized changed paths matched the packet allowlist.
- `/usr/bin/python3` 3.10.12; import origin `/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py`.
- `simulation_code_digest()`: `75f4636ef7c364561cff89870a22bbe4aea3e3e1d98ded514773c60bbeab1d3d`.
- Command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_ordinary_2d_integration.py software/tests/test_microphysics_local_eqs_action.py software/tests/test_planar_eqs_verification.py software/tests/test_newton_contract.py`, with `PYTHONDONTWRITEBYTECODE=1`, candidate `PYTHONPATH`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, `MPLBACKEND=Agg`, and OMP/OpenBLAS/MKL threads each set to 1.
- Exit 1; monotonic elapsed 6.987934 s; result 44 passed, 8 failed in 6.40 s.
- Every failure terminates at `action = self._experimental_local_action` in `spatial_model_2d_linear_solver.py`, raising `AttributeError` for a test-local `Model`. Failing IDs are recorded verbatim in `pytest.log`.
- The audit worktree remained clean after execution. No benchmark or production simulation ran; no source or test files were changed.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc191-2026-12-16_16-24-36`.

- `pytest.log` SHA-256 `760905202943c91f940aac41e999bcc2516fe9741237baf2f79c29345e3ec908`
- `pytest-status.json` SHA-256 `8d43557dd85d7f14ca5c3d491eb7128940c4f815686b163390e44389ffbe9d67`
- `run_once.py` SHA-256 `577676df68666fc4c1fddc2560c2a671ea18bec9d4357c40d94bfeacf889e997`

ChatGPT review is required to determine the appropriate bounded correction and verification before further integration.
