# RPC-202 execution report

**Outcome: PARTIAL.** The required source preflight passed, but the one authorized focused pytest command exited 1: **63 passed, 25 failed** in 6.44 s pytest time (6.908 s monotonic elapsed). Failures now report `AttributeError: 'numpy.ndarray' object has no attribute 'evaluate'` at the nested evaluator's `delta.evaluate(...)` call in `eqs_solver.py:452`. No retry or repair was performed.

## Source provenance preflight

- Exact candidate: `1b995de7ad94d757a241333db48372e11c5c282d`, parent `25fee8f010c7c06fabdc57e97df9615ee4f30330`, detached in the registered audit worktree.
- `/usr/bin/python3` 3.10.12; import origin is the candidate worktree; simulation code digest `aba94b1ae53ff176e1bdf50f3fcd5cf60e511b8fe3b4dacd5c5eda9930aee99e`.
- `eqs_solver.py` at the candidate worktree matched `git show HEAD:<path>` byte-for-byte, SHA-256 `0c0aa386bc8ed3da9cc19ef12c82593c29351e64bf321bc72df7d892774820c9`.
- Imported module `__file__` and `solve_stationary_eqs.__code__.co_filename` both resolve to that exact candidate file. Captured `inspect.getsource()` and outer/nested evaluator disassembly confirm unconditional `evaluation_ids = count(1)`, `next(evaluation_ids)` on the delta branch, and no `nonlocal evaluations`.

## Test execution

Command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_stationary.py software/tests/test_microphysics_ordinary_stationary_integration.py software/tests/test_microphysics_delta_execution.py software/tests/test_microphysics_delta_trajectory.py software/tests/test_planar_eqs_verification.py software/tests/test_collective_floating_charge.py software/tests/test_newton_contract.py`; exit 1, 63 passed, 25 failed, 6.44 s.

The 12 failing new delta-stationary cases are nine native-equivalence parameterizations and three routing parameterizations. The remaining 13 failures are existing ordinary-stationary equivalence/routing (8), planar stationary field checks (2), collective charge conservation (1), and Newton false-convergence checks (2). The same test IDs as RPC-201 fail; the observed exception differs from the prior `NameError`, despite the source and loaded function matching the corrected candidate. No local cause is asserted.

Exact failing IDs:

```text
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_matches_native[0.0-full]
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_matches_native[0.0-delta_structured]
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_matches_native[0.0-delta_direct]
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_matches_native[0.5-full]
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_matches_native[0.5-delta_structured]
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_matches_native[0.5-delta_direct]
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_matches_native[1.0-full]
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_matches_native[1.0-delta_structured]
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_matches_native[1.0-delta_direct]
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_routes_and_preserves_structural_kernels[full]
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_routes_and_preserves_structural_kernels[delta_structured]
software/tests/test_microphysics_delta_stationary.py::test_delta_stationary_routes_and_preserves_structural_kernels[delta_direct]
software/tests/test_microphysics_ordinary_stationary_integration.py::test_ordinary_stationary_modular_equivalence[0.0-2D]
software/tests/test_microphysics_ordinary_stationary_integration.py::test_ordinary_stationary_modular_equivalence[0.0-3D]
software/tests/test_microphysics_ordinary_stationary_integration.py::test_ordinary_stationary_modular_equivalence[0.5-2D]
software/tests/test_microphysics_ordinary_stationary_integration.py::test_ordinary_stationary_modular_equivalence[0.5-3D]
software/tests/test_microphysics_ordinary_stationary_integration.py::test_ordinary_stationary_modular_equivalence[1.0-2D]
software/tests/test_microphysics_ordinary_stationary_integration.py::test_ordinary_stationary_modular_equivalence[1.0-3D]
software/tests/test_microphysics_ordinary_stationary_integration.py::test_ordinary_stationary_routing_and_structural_kernels[2D]
software/tests/test_microphysics_ordinary_stationary_integration.py::test_ordinary_stationary_routing_and_structural_kernels[3D]
software/tests/test_planar_eqs_verification.py::test_active_planar_stationary_field_matches_scalar_voltage_sag[2D]
software/tests/test_planar_eqs_verification.py::test_active_planar_stationary_field_matches_scalar_voltage_sag[3D]
software/tests/test_collective_floating_charge.py::test_active_pair_conserves_total_charge_not_individual_charges[ordinary]
software/tests/test_newton_contract.py::test_stationary_newton_rejects_false_convergence[1000000000000000.0-did not converge]
software/tests/test_newton_contract.py::test_stationary_newton_rejects_false_convergence[-2.0-line search failed]
```

The audit worktree was clean after execution. No benchmark or production run occurred; no source or test files were changed.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc202-2026-12-16_17-56-44`.

- `source-verification.log` SHA-256 `8d8886a4555fe1d29c9311ca6cf69d205fd0ba93df471baf9a06e81c56c2d514`
- `verify_source.py` SHA-256 `e526a1441a5028c0cbf8524dbb2aae5c628f2d13589c7a09c1bde69dfb780065`
- `pytest.log` SHA-256 `44bd74a71e82587fb6b1cb58b9d0cbd90e076c8fd72486da960c490bcdc97fa3`
- `pytest-status.json` SHA-256 `1e228114a3501da8e1f8d5c6c3d7e2435eeaac369ac5429498d0c69effe240a6`
- `run_once.py` SHA-256 `6a2bd42b3d76278aba538d74328c90cceab065f3beadb6ec0fdf5ea9725825fe`
