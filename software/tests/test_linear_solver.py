from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import (
    solve_sparse_system,
)
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model


def test_direct_and_preconditioned_gmres_match_on_sparse_spd_system():
    matrix = csr_matrix(
        [[4.0, -1.0, 0.0], [-1.0, 4.0, -1.0], [0.0, -1.0, 3.0]]
    )
    rhs = np.array([1.0, 2.0, -1.0])

    direct = solve_sparse_system(matrix, rhs)
    iterative = solve_sparse_system(
        matrix,
        rhs,
        method="gmres",
        preconditioner="ilu",
        rtol=1e-11,
    )

    assert direct.converged
    assert iterative.converged
    assert not iterative.fallback_used
    assert iterative.iterations > 0
    assert iterative.relative_residual < 1e-10
    np.testing.assert_allclose(iterative.solution, direct.solution, rtol=1e-10)


def test_cg_requires_explicit_spd_contract_and_symmetric_matrix():
    rhs = np.ones(2)
    symmetric = csr_matrix([[2.0, -1.0], [-1.0, 2.0]])
    with pytest.raises(ValueError, match="assume_spd"):
        solve_sparse_system(symmetric, rhs, method="cg")

    nonsymmetric = csr_matrix([[2.0, 1.0], [0.0, 2.0]])
    with pytest.raises(ValueError, match="symmetric"):
        solve_sparse_system(nonsymmetric, rhs, method="cg", assume_spd=True)


def test_cg_solves_high_contrast_diagonal_system_with_jacobi():
    matrix = csr_matrix([[1e-20, 0.0], [0.0, 1.0]])
    rhs = np.array([1e-20, 1.0])
    result = solve_sparse_system(
        matrix,
        rhs,
        method="cg",
        preconditioner="jacobi",
        assume_spd=True,
        rtol=1e-12,
    )
    assert result.converged
    assert not result.fallback_used
    np.testing.assert_allclose(result.solution, [1.0, 1.0], rtol=1e-12)


def test_failed_krylov_uses_direct_fallback_and_reports_it():
    matrix = csr_matrix(
        [[4.0, -1.0, 0.0], [-1.0, 4.0, -1.0], [0.0, -1.0, 3.0]]
    )
    rhs = np.array([1.0, 2.0, -1.0])
    direct = solve_sparse_system(matrix, rhs)
    result = solve_sparse_system(
        matrix,
        rhs,
        method="gmres",
        preconditioner="jacobi",
        maxiter=1,
        restart=1,
        rtol=1e-14,
        fallback_to_direct=True,
    )
    assert result.converged
    assert result.fallback_used
    assert result.used_method == "direct_fallback"
    np.testing.assert_allclose(result.solution, direct.solution, rtol=1e-12)


def test_preconditioner_setup_failure_uses_direct_fallback():
    matrix = csr_matrix([[0.0, 1.0], [1.0, 2.0]])
    result = solve_sparse_system(
        matrix,
        np.array([1.0, 1.0]),
        method="gmres",
        preconditioner="jacobi",
        fallback_to_direct=True,
    )
    assert result.converged
    assert result.fallback_used
    assert result.iterations == 0
    np.testing.assert_allclose(matrix @ result.solution, [1.0, 1.0])


def test_failed_krylov_can_raise_when_fallback_is_disabled():
    matrix = csr_matrix(
        [[4.0, -1.0, 0.0], [-1.0, 4.0, -1.0], [0.0, -1.0, 3.0]]
    )
    with pytest.raises(RuntimeError, match="did not converge"):
        solve_sparse_system(
            matrix,
            np.array([1.0, 2.0, -1.0]),
            method="gmres",
            preconditioner="jacobi",
            maxiter=1,
            restart=1,
            rtol=1e-14,
            fallback_to_direct=False,
        )


def test_2d_transient_gmres_matches_direct_potential_field_and_deposition():
    repository = Path(__file__).resolve().parents[2]
    plan = build_proposal_plan(
        repository / "configs" / "specific" / "proposals", "lippmann_riegler"
    )
    point = next(
        point for point in plan.region.points
        if point.point_id.startswith("planar__")
        and point.dimension == "2D"
        and point.rate_hz_cm2 == 500.0
        and point.cfg["rate_loading"]["deposited_charge_model"] == "lippmann_riegler_qEg_lut"
    )
    outcomes = {}
    models = {}
    reports = {}
    for method in ("direct", "gmres"):
        cfg = deepcopy(point.cfg)
        cfg["temporal2d"]["newton"].update(
            {
                "linear_solver": method,
                "tol_V": 1e-7,
                "max_iter": 20,
                "linear_preconditioner": "ilu",
                "linear_rtol": 1e-8,
                "linear_maxiter": 300,
                "linear_restart": 40,
                "capacitance_solver": "direct",
            }
        )
        model = build_model(replace(point, cfg=cfg))
        model.apply_operations(hv_scale=1.0, flux_scale=1.0)
        initial = model.initial_state()
        reports[method] = model.implicit_step_report(initial, 0.002)
        outcomes[method] = reports[method].potential_V
        models[method] = model

    direct = outcomes["direct"]
    iterative = outcomes["gmres"]
    np.testing.assert_allclose(iterative, direct, rtol=1e-9, atol=1e-8)
    np.testing.assert_allclose(
        models["gmres"].gap_effective_fields(iterative),
        models["direct"].gap_effective_fields(direct),
        rtol=1e-9,
        atol=1e-7,
    )
    np.testing.assert_allclose(
        models["gmres"].deposition_result(iterative).current_A,
        models["direct"].deposition_result(direct).current_A,
        rtol=1e-8,
        atol=1e-18,
    )
    timing = reports["gmres"].diagnostics
    assert timing["linear_solver"] == "gmres"
    assert timing["nonlinear_linear_iterations"] > 0
    assert timing["nonlinear_direct_fallbacks"] == 0
    assert timing["nonlinear_linear_relative_residual"] < 1e-8


def test_2d_capacitance_cg_matches_direct_with_explicit_tolerance():
    repository = Path(__file__).resolve().parents[2]
    plan = build_proposal_plan(
        repository / "configs" / "specific" / "proposals", "lippmann_riegler"
    )
    point = next(
        point for point in plan.region.points
        if point.point_id.startswith("planar__")
        and point.dimension == "2D"
        and point.rate_hz_cm2 == 500.0
        and point.cfg["rate_loading"]["deposited_charge_model"] == "lippmann_riegler_qEg_lut"
    )
    states = {}
    models = {}
    for solver in ("direct", "jacobi_cg"):
        cfg = deepcopy(point.cfg)
        cfg["temporal2d"]["newton"].update(
            {"capacitance_solver": solver, "capacitance_cg_rtol": 1e-11}
        )
        model = build_model(replace(point, cfg=cfg))
        model.apply_operations(hv_scale=1.0, flux_scale=1.0)
        states[solver] = model.initial_state()
        models[solver] = model

    np.testing.assert_allclose(
        states["jacobi_cg"], states["direct"], rtol=1e-9, atol=3e-6
    )
    np.testing.assert_allclose(
        models["jacobi_cg"].gap_effective_fields(states["jacobi_cg"]),
        models["direct"].gap_effective_fields(states["direct"]),
        rtol=1e-9,
        atol=2e-3,
    )
    timing = models["jacobi_cg"]._last_capacitance_solver_timing
    assert timing["capacitance_solver"] == "jacobi_cg"
    assert not timing["capacitance_direct_fallback"]
    assert timing["capacitance_relative_residual"] < 1e-11


def test_3d_base_preconditioned_gmres_matches_direct_physical_step():
    repository = Path(__file__).resolve().parents[2]
    plan = build_proposal_plan(
        repository / "configs" / "specific" / "proposals", "active_rate_hv_turn_on"
    )
    point = next(
        point for point in plan.region.points
        if point.point_id == "direct_electrodes__p0001"
    )
    states = {}
    models = {}
    reports = {}
    for mode in ("direct", "base_preconditioned_gmres"):
        cfg = deepcopy(point.cfg)
        cfg["temporal3d"]["newton"].update(
            {
                "linear_solver": mode,
                "capacitance_solver": "direct" if mode == "direct" else "jacobi_cg",
            }
        )
        model = build_model(replace(point, cfg=cfg))
        model.apply_operations(hv_scale=1.0, flux_scale=1.0)
        initial = model.initial_state()
        reports[mode] = model.implicit_step_report(initial, 0.002, tol=1e-7, max_iter=20)
        states[mode] = reports[mode].potential_V
        models[mode] = model

    direct = states["direct"]
    iterative = states["base_preconditioned_gmres"]
    # The existing 3D base-preconditioned GMRES tolerance permits small
    # componentwise errors while keeping the physical field/current stable.
    np.testing.assert_allclose(iterative, direct, rtol=2e-7, atol=2e-6)
    np.testing.assert_allclose(
        models["base_preconditioned_gmres"].gap_effective_fields(iterative),
        models["direct"].gap_effective_fields(direct),
        rtol=1e-8,
        atol=2e-3,
    )
    np.testing.assert_allclose(
        models["base_preconditioned_gmres"]._local_deposition_current(
            models["base_preconditioned_gmres"]._local_deposition_terms(iterative)
        ),
        models["direct"]._local_deposition_current(
            models["direct"]._local_deposition_terms(direct)
        ),
        rtol=1e-9,
        atol=1e-18,
    )
    timing = reports["base_preconditioned_gmres"].diagnostics
    assert timing["linear_solver"] == "base_preconditioned_gmres"
    assert timing["nonlinear_krylov_iterations"] > 0
    assert timing["nonlinear_direct_fallbacks"] == 0


def test_3d_base_ilu_gmres_matches_direct_physical_step():
    repository = Path(__file__).resolve().parents[2]
    plan = build_proposal_plan(
        repository / "configs" / "specific" / "proposals", "active_rate_hv_turn_on"
    )
    point = next(
        point for point in plan.region.points
        if point.point_id == "direct_electrodes__p0001"
    )
    states = {}
    models = {}
    reports = {}
    for mode in ("direct", "base_ilu_gmres"):
        cfg = deepcopy(point.cfg)
        cfg["temporal3d"]["newton"].update(
            {
                "linear_solver": mode,
                "capacitance_solver": "direct",
                "gmres_maxiter": 30,
                "ilu_gmres_rtol": 2e-6,
                "ilu_drop_tol": 1e-6,
                "ilu_fill_factor": 30.0,
            }
        )
        model = build_model(replace(point, cfg=cfg))
        model.apply_operations(hv_scale=1.0, flux_scale=1.0)
        initial = model.initial_state()
        reports[mode] = model.implicit_step_report(initial, 0.002, tol=1e-7, max_iter=20)
        states[mode] = reports[mode].potential_V
        models[mode] = model

    np.testing.assert_allclose(states["base_ilu_gmres"], states["direct"], rtol=2e-7, atol=2e-6)
    timing = reports["base_ilu_gmres"].diagnostics
    assert timing["linear_solver"] == "base_ilu_gmres"
    assert timing["nonlinear_krylov_iterations"] > 0
    assert timing["nonlinear_direct_fallbacks"] == 0
    assert timing["preconditioner_builds_this_step"] == 1


def test_final_direct_solution_is_rejected_if_residual_is_large(monkeypatch):
    from types import SimpleNamespace
    from mrpc_sim.stage1_run.step_2_eqs_evolution import linear_solver

    monkeypatch.setattr(
        linear_solver, "splu",
        lambda *args, **kwargs: SimpleNamespace(solve=lambda rhs: np.zeros_like(rhs)),
    )
    with pytest.raises(RuntimeError, match="did not converge"):
        solve_sparse_system(csr_matrix([[2.0]]), np.array([1.0]))
