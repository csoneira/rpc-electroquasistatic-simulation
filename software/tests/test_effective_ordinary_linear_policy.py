"""Resolved ordinary linear policy must match actual solver arguments."""
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution import (
    spatial_model_2d_linear_solver, spatial_model_3d,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.ordinary_linear_policy import (
    resolve_ordinary_linear_policy,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from test_planar_eqs_verification import planar_spec


@pytest.mark.parametrize("dimension,strategy", [
    ("2D", "direct"), ("2D", "gmres"), ("3D", "direct"),
    ("3D", "base_preconditioned_gmres"), ("3D", "base_ilu_gmres"),
])
def test_recorded_active_linear_policy_matches_actual_calls(dimension, strategy, monkeypatch):
    point = planar_spec(dimension, 2, active=True)
    temporal = point.cfg[f"temporal{dimension.lower()}"]
    temporal["adaptive_time"] = dict(dt_initial_s=0.0001, dt_min_s=0.0001, dt_max_s=0.0001)
    if dimension == "2D":
        temporal["newton"] = dict(linear_solver=strategy, linear_rtol=2e-8,
                                  linear_restart=12, linear_maxiter=50)
    else:
        temporal["newton"] = dict(linear_solver=strategy, gmres_rtol=2e-8,
                                  gmres_maxiter=30, ilu_gmres_rtol=1e-8,
                                  ilu_gmres_maxiter=20, factorization_cache_size=2,
                                  preconditioner_max_dt_ratio=2.0)
    module = spatial_model_2d_linear_solver if dimension == "2D" else spatial_model_3d
    original = module.solve_sparse_system
    calls = []

    def capture(*args, **kwargs):
        calls.append(dict(kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(module, "solve_sparse_system", capture)
    result = SlowRPCSimulation(point).run_transient(end_time_s=0.0001)
    assert result.completed
    policy = result.effective_solver_settings["ordinary_linear"]
    assert policy == resolve_ordinary_linear_policy(result.model.cfg, dimension)
    assert calls
    assert policy["active"]["strategy"] == strategy
    expected = policy["active"]["linear_solver"]
    for call in calls:
        external = call.pop("preconditioner_operator", None)
        assert call == expected
        assert (external is not None) == strategy.startswith("base_")
    assert policy["passive"]["exact_dt_only"]
    assert policy["passive"]["rtol"] == 1e-8
    assert policy["residual_acceptance_factor"] == 1.05
    preconditioner = policy["active"]["preconditioner_policy"]
    if dimension == "2D":
        assert expected["rtol"] == 2e-8
        assert expected["restart"] == 12
        assert expected["maxiter"] == 50
        assert preconditioner["kind"] == ("none" if strategy == "direct" else "jacobi")
        assert policy["passive"]["cache_size"] == 1
    else:
        assert policy["passive"]["cache_size"] == 2
        if strategy == "direct":
            assert expected["rtol"] == 1e-8  # gmres_rtol does not control direct LU
            assert expected["maxiter"] is None
            assert preconditioner["kind"] == "none"
        elif strategy == "base_preconditioned_gmres":
            assert expected["rtol"] == 2e-8 and expected["maxiter"] == 30
            assert expected["fallback_to_direct"] is True
            assert preconditioner["max_dt_ratio"] == 2.0
        else:
            assert expected["rtol"] == 1e-8 and expected["maxiter"] == 20
            assert expected["fallback_to_direct"] is False
            assert preconditioner["exact_dt_only"]
            assert preconditioner["drop_tol"] == 1e-6
            assert preconditioner["fill_factor"] == 30.0


def test_named_2d_ilu_policy_is_not_base_3d_ilu():
    cfg = {"temporal2d": {"newton": {"linear_solver": "gmres", "linear_preconditioner": "ilu"}}}
    policy = resolve_ordinary_linear_policy(cfg, "2D")
    assert policy["active"]["preconditioner_policy"] == {
        "kind": "ilu", "drop_tol": 1e-4, "fill_factor": 10,
    }
    assert policy["active"]["linear_solver"]["maxiter"] is None
    assert policy["active"]["linear_solver"]["fallback_to_direct"]


@pytest.mark.parametrize("strategy", ["direct", "gmres"])
def test_2d_linear_policy_diagnostics_survive_success_and_failure(strategy, monkeypatch):
    """Report the requested policy without masking the original solver error."""
    import numpy as np
    from mrpc_sim.backends.api import ImplicitStepFailure

    point = planar_spec("2D", 2, active=True)
    point.cfg["temporal2d"]["newton"] = {
        "linear_solver": strategy.upper(), "linear_preconditioner": "JACOBI",
    }
    model = SlowRPCSimulation(point).model
    initial = model.initial_state()
    expected = model.implicit_step(initial, 0.0001)
    report = model.implicit_step_report(initial, 0.0001)
    np.testing.assert_array_equal(report.potential_V, expected)
    assert report.diagnostics["linear_solver"] == strategy
    assert report.diagnostics["linear_preconditioner"] == "jacobi"
    assert report.diagnostics["nonlinear_iterations"] > 0
    assert report.diagnostics["nonlinear_linear_residual_measured"] is True

    def fail(*args, **kwargs):
        raise RuntimeError("deliberate sparse solver failure")

    monkeypatch.setattr(spatial_model_2d_linear_solver, "solve_sparse_system", fail)
    with pytest.raises(ImplicitStepFailure, match="deliberate sparse solver failure") as caught:
        model.implicit_step_report(initial, 0.0001)
    assert isinstance(caught.value.__cause__, RuntimeError)
    assert str(caught.value.__cause__) == "deliberate sparse solver failure"
    assert caught.value.diagnostics["linear_solver"] == strategy
    assert caught.value.diagnostics["linear_preconditioner"] == "jacobi"
    assert caught.value.diagnostics["nonlinear_iterations"] == 1
    assert "nonlinear_linear_relative_residual" not in caught.value.diagnostics
    assert report.diagnostics["nonlinear_linear_residual_measured"] is True
