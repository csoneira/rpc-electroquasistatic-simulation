# RPC-201 execution report

**Outcome: PARTIAL.** The one authorized focused pytest command exited 1: **63 passed, 25 failed** in 8.26 s pytest time (8.714 s monotonic elapsed). Failures all reach `NameError: free variable 'evaluations' referenced before assignment in enclosing scope` from the nested `evaluate()` function in `eqs_solver.py:449`. No retry or repair was performed.

## Candidate and environment

- Exact candidate: `429ddb6f171535e550653dfefdecb69f37cede14`, parent `45b74eb2b4a4fe0a13d818aecc51051a4459f151`, detached in the registered audit worktree.
- `/usr/bin/python3` 3.10.12; import origin `/home/csoneira/.local/state/rpc-eqs/audit-worktree/software/src/mrpc_sim/__init__.py`.
- `simulation_code_digest()`: `2c42eb13c00fc9d250a56d38a827a7cfb22f8e5dd36a23dd296726ed5244474b`.
- Command: `/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_stationary.py software/tests/test_microphysics_ordinary_stationary_integration.py software/tests/test_microphysics_delta_execution.py software/tests/test_microphysics_delta_trajectory.py software/tests/test_planar_eqs_verification.py software/tests/test_collective_floating_charge.py software/tests/test_newton_contract.py`; exit 1, 63 passed, 25 failed, 8.26 s.
- The 12 failing new delta-stationary cases are nine native-equivalence parameterizations and three routing parameterizations. The remaining 13 failures are existing ordinary-stationary equivalence/routing (8), planar stationary field checks (2), collective charge conservation (1), and Newton false-convergence checks (2). The exact pytest failure IDs are retained below and in `pytest.log`.
- The registered audit worktree was clean after execution. No benchmark, full suite, hosted workflow or production campaign ran; no source or test files were changed during execution.

## Exact failed test IDs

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

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc201-2026-12-16_17-41-45`.

- `pytest.log` SHA-256 `295d7f3da29052f198051ddd32a2d0691b2a837c7cf7b1346b5808a48acbe537`
- `pytest-status.json` SHA-256 `7eef32716d412e618db852a6ff17ac9c4f00e8439002464744da84fed7cc0b35`
- `run_once.py` SHA-256 `cf44a224c82a1e69c73379e7003d9ae2035340a5cf41a858ed14b6df0f4dfc67`
