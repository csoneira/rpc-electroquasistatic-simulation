from types import SimpleNamespace

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import solve_stationary_eqs
from test_planar_eqs_verification import planar_model


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("output", [0.0, np.nan])
def test_cached_capacitance_bad_solution_is_rejected(dimension, output):
    model = planar_model(dimension, 1)
    model.initial_state()
    model._factorized_capacitance = SimpleNamespace(
        solve=lambda rhs: np.full_like(rhs, output),
    )
    with pytest.raises(RuntimeError, match="capacitance did not converge"):
        model.initial_state()


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_cached_passive_step_bad_solution_is_rejected(dimension, monkeypatch):
    model = planar_model(dimension, 1)
    state = model.initial_state()
    dt = 1e-3
    model.implicit_step(state, dt)
    bad = SimpleNamespace(solve=lambda rhs: np.zeros_like(rhs))
    if dimension == "2D":
        model._step_factorization = bad
    else:
        monkeypatch.setattr(model, "_step_factor_for_dt", lambda *_: (bad, 0.0, False, dt))
    with pytest.raises(RuntimeError, match="passive implicit step did not converge"):
        model.implicit_step(state, dt)


def test_stationary_selects_active_backend_config_and_rejects_transient_alias():
    model = planar_model("2D", 1, active=True)
    model.cfg["temporal3d"]["stationary"] = {"linear_solver": "base_ilu_gmres"}
    model.cfg["temporal2d"]["newton"] = {"linear_solver": "base_ilu_gmres"}
    solve_stationary_eqs(model)
    model.cfg["temporal2d"]["stationary"] = {"linear_solver": "base_ilu_gmres"}
    with pytest.raises(ValueError, match="temporal2d.*transient-only"):
        solve_stationary_eqs(model)



def test_stationary_policy_respects_config_and_explicit_iteration_override():
    model = planar_model("2D", 1, active=True)
    model.cfg["temporal2d"]["stationary"] = {"max_iter": 1}
    with pytest.raises(RuntimeError, match="did not converge after 1 iterations"):
        solve_stationary_eqs(model)
    assert solve_stationary_eqs(model, max_iter=10).iterations > 1
