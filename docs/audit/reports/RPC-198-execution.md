# RPC-198 execution report

**Outcome: EXECUTED.** The one authorized focused pytest command exited 0: **68 passed** in 9.22 s pytest time (9.652 s monotonic elapsed). All 19 delta-execution tests passed, including the new lazy-kernel diagnostics/no-materialization checks; the 12 actual planar A output, 21 local-action and 16 planar-assembly tests also passed. No failures or skips.

## Candidate and environment

- Exact candidate: `ca4323d564122224027c7fffd65bc8ccaefb8457`, parent `1d9f9e7adc86ee93c76c6d9c009c803e33a2717a`, detached in the registered audit worktree.
- `/usr/bin/python3` 3.10.12; import origin `/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py`.
- `simulation_code_digest()`: `bd970ad126c207bafd3cfb0a68e8bfb4af4951354eb34e7ec3a481419af8d6fe`.
- Command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_execution.py software/tests/test_microphysics_planar_eqs_output.py software/tests/test_microphysics_local_eqs_action.py software/tests/test_microphysics_planar_assembly.py`; exit 0, 68 passed, 9.22 s.
- Passing delta coverage includes matched identity support, lazy kernel materialization, species/total current accounting, state/area/support and mutation rejection, and the previous independent full/structured/direct paths and finite-difference checks.
- Audit worktree was clean after execution. No benchmark or performance measurement, full suite, hosted workflow or production campaign ran; no source or test files were changed during execution.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc198-2026-12-16_17-20-18`.

- `pytest.log` SHA-256 `e87f05d48fd4212c7fa94416c94701b899ede5b91086738822ee519ab1aa8106`
- `pytest-status.json` SHA-256 `26e33d2cbff9bf75294d31ccc3c4f672892082ac985418a30d596546c60bb201`
- `run_once.py` SHA-256 `06996195f30edf4a4b27982ea586588aa18075bd946aca5f4c312b599c40c6b1`
