"""Capacitance policy metadata matches actual direct, CG and fallback solves."""
import inspect

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution import (
    linear_solver, spatial_model_2d_linear_solver, spatial_model_3d_linear_solver,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitance_policy import resolve_capacitance_policy
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from test_planar_eqs_verification import planar_spec


def _model_and_policy(dimension, method):
    point = planar_spec(dimension, 2)
    point.cfg[f"temporal{dimension.lower()}"]["newton"] = {
        "capacitance_solver": method.upper(),
        "capacitance_cg_rtol": 2e-10,
        "capacitance_cg_maxiter": 300,
    }
    simulation = SlowRPCSimulation(point)
    module = spatial_model_2d_linear_solver if dimension == "2D" else spatial_model_3d_linear_solver
    return simulation, module, resolve_capacitance_policy(simulation.model.cfg, dimension)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("method", ["direct", "jacobi_cg"])
def test_capacitance_policy_matches_actual_calls(dimension, method, monkeypatch):
    simulation, module, policy = _model_and_policy(dimension, method)
    sparse_calls, certificates = [], []
    original_solve = module.solve_sparse_system
    original_verify = module.verify_linear_solution

    def capture_solve(*args, **kwargs):
        sparse_calls.append(dict(kwargs))
        return original_solve(*args, **kwargs)

    def capture_verify(*args, **kwargs):
        bound = inspect.signature(original_verify).bind(*args, **kwargs)
        bound.apply_defaults()
        certificates.append({key: bound.arguments[key] for key in ("rtol", "atol")})
        return original_verify(*args, **kwargs)

    monkeypatch.setattr(module, "solve_sparse_system", capture_solve)
    monkeypatch.setattr(module, "verify_linear_solution", capture_verify)
    report = simulation.model.initial_state_report()
    assert np.all(np.isfinite(report.state))
    assert policy["requested_method"] == method
    assert policy["residual_acceptance_factor"] == 1.05
    assert report.diagnostics["capacitance_backward_error_inf"] >= 0.
    if method == "direct":
        assert not sparse_calls
        assert certificates == [policy["direct_verification"]]
        assert policy["direct_verification"] == {"rtol": 1e-8, "atol": 0.}
        assert report.diagnostics["capacitance_used_solver"] == "direct"
        assert policy["factorization"]["diagonal_scaling"] == (dimension == "3D")
        assert policy["factorization"]["build"] == (
            "model_construction" if dimension == "2D" else "first_required_solve"
        )
    else:
        assert sparse_calls == [policy["cg_solver"]]
        assert policy["cg_solver"]["rtol"] == 2e-10
        assert policy["cg_solver"]["maxiter"] == 300
        assert policy["cg_solver"]["assume_spd"] is True
        assert policy["cg_solver"]["fallback_to_direct"] is True
        assert report.diagnostics["capacitance_used_solver"] == "cg"
        assert not report.diagnostics["capacitance_direct_fallback"]
    result = simulation.run_transient(end_time_s=0.)
    assert result.completed
    assert result.effective_solver_settings["capacitance"] == policy


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_cached_capacitance_fallback_retains_cg_verification(dimension, monkeypatch):
    simulation, module, policy = _model_and_policy(dimension, "jacobi_cg")
    calls = []

    def fail_cg(matrix, rhs, **kwargs):
        calls.append(kwargs)
        return np.zeros_like(rhs), 1

    monkeypatch.setattr(linear_solver, "cg", fail_cg)
    model = simulation.model
    first = model.initial_state_report()
    assert len(calls) == 1
    assert first.diagnostics["capacitance_solver"] == "jacobi_cg"
    assert first.diagnostics["capacitance_used_solver"] == "direct_fallback"
    assert first.diagnostics["capacitance_direct_fallback"]
    assert policy["factorization"]["build"] == "on_direct_fallback"
    assert not policy["factorization"]["diagonal_scaling"]
    original = module.verify_linear_solution
    verifications = []

    def verify(*args, **kwargs):
        bound = inspect.signature(original).bind(*args, **kwargs)
        bound.apply_defaults()
        verifications.append({key: bound.arguments[key] for key in ("rtol", "atol")})
        return original(*args, **kwargs)

    monkeypatch.setattr(module, "verify_linear_solution", verify)
    second = model.initial_state_report()
    assert len(calls) == 1  # cached LU, no further CG attempt
    assert second.diagnostics["capacitance_used_solver"] == "direct_fallback_cached"
    assert second.diagnostics["capacitance_direct_fallback"]
    assert verifications == [policy["cached_fallback_verification"]]
    assert verifications[0] == {"rtol": 2e-10, "atol": 0.}
    np.testing.assert_array_equal(second.state, first.state)
