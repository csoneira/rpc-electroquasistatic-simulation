"""The public source derivative is a free-node residual Jacobian in S."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver
from test_planar_eqs_verification import planar_model


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("polarity", [-1., 1.])
def test_residual_jacobian_matches_signed_current_difference(dimension, polarity):
    model = planar_model(dimension, 2, active=True)
    # Constitutive evaluation away from zero and closure knots, not a
    # boundary-compatible trajectory. Keep fixed nodes unchanged in differences.
    voltage = polarity * model.initial_state()
    deposition = model.deposition_result(voltage)
    jacobian = model.deposition_residual_jacobian(deposition)
    n = len(model.free_idx)
    assert jacobian.shape == (n, n)
    assert np.all(np.isfinite(jacobian.data))
    direction = np.linspace(-1., 1., n)
    perturbation = np.zeros(model.N)
    perturbation[model.free_idx] = direction
    h = 0.01
    plus = model.deposition_current_A(voltage + h * perturbation)[model.free_idx]
    minus = model.deposition_current_A(voltage - h * perturbation)[model.free_idx]
    expected = -(plus - minus) / (2 * h)
    assert np.max(np.abs(expected)) > 0.
    np.testing.assert_allclose(jacobian @ direction, expected,
                               rtol=1e-7, atol=1e-8 * np.max(np.abs(expected)))


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_deposition_result_is_sufficient_for_jacobian(dimension, monkeypatch):
    model = planar_model(dimension, 2, active=True)
    state = model.initial_split_state()
    solver = SplitEQSSolver(model)
    dep = model.deposition_from_gap_fields(solver.fields(state))
    expected = model.deposition_residual_jacobian(dep).toarray()
    assert np.any(expected)

    def forbidden(*args, **kwargs):
        raise AssertionError("Jacobian assembly must use evaluated deposition")

    monkeypatch.setattr(model, "deposition_result", forbidden)
    monkeypatch.setattr(model, "deposition_current_A", forbidden)
    monkeypatch.setattr(model, "deposition_from_gap_fields", forbidden)
    if dimension == "3D":
        monkeypatch.setattr(model, "_local_deposition_terms", forbidden)
    actual = model.deposition_residual_jacobian(dep).toarray()
    np.testing.assert_array_equal(actual, expected)
