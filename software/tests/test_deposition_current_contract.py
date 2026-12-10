"""Public flux and current-only deposition contracts on the real spatial backends."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution.terminal_reactions import TerminalReactionOperator
from test_planar_eqs_verification import planar_model


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_reference_flux_scaling_and_nodal_current(dimension):
    model = planar_model(dimension, 2, active=True)
    nominal = model.nominal_flux_Hz_cm2
    assert nominal == 1000.
    state = model.initial_state()
    reference = model.deposition_current_A(state)
    assert reference.shape == (model.N,)
    assert np.max(np.abs(reference)) > 0.
    for scale in (0., 0.25, 1.):
        model.apply_operations(hv_scale=1., flux_scale=scale)
        assert model.nominal_flux_Hz_cm2 == nominal
        assert model.flux_Hz_cm2 == nominal * scale
        actual = model.deposition_current_A(state)
        np.testing.assert_allclose(actual, reference * scale, rtol=1e-12, atol=1e-25)
        np.testing.assert_allclose(actual, model.deposition_result(state).current_A,
                                   rtol=1e-12, atol=1e-25)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_current_only_signed_field_and_zero_field_equivalence(dimension):
    model = planar_model(dimension, 2, active=True)
    state = model.initial_state()
    positive = model.deposition_current_A(state)
    # Static constitutive evaluations, not boundary-compatible time advances.
    for voltage in (state, -state, np.zeros_like(state)):
        current = model.deposition_current_A(voltage)
        np.testing.assert_allclose(current, model.deposition_result(voltage).current_A,
                                   rtol=1e-12, atol=1e-25)
        assert abs(float(current.sum())) <= 1e-12 * float(np.abs(current).sum())
    np.testing.assert_allclose(model.deposition_current_A(-state), -positive,
                               rtol=1e-12, atol=1e-25)
    np.testing.assert_array_equal(model.deposition_current_A(np.zeros_like(state)),
                                  np.zeros(model.N))


def test_3d_terminal_reactions_use_current_only_without_full_kernel(monkeypatch):
    model = planar_model("3D", 2, active=True)
    state = model.initial_state()
    expected = model.deposition_result(state).current_A
    operator = TerminalReactionOperator(model)
    _, grouped = operator.stationary_terms(state, deposition_current_A=expected)
    original = model.deposition_current_A
    calls = []

    def capture(voltage):
        calls.append(voltage)
        return original(voltage)

    def forbidden(*args, **kwargs):
        raise AssertionError("current-only evaluation must not build the full kernel")

    monkeypatch.setattr(model, "deposition_current_A", capture)
    monkeypatch.setattr(model, "deposition_result", forbidden)
    monkeypatch.setattr(model, "deposition_from_gap_fields", forbidden)
    _, actual = operator.stationary_terms(state)
    assert len(calls) == 1 and calls[0] is state
    np.testing.assert_allclose(actual, grouped, rtol=1e-12, atol=1e-25)
