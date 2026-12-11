"""Precision and semantics of fixed-reference adaptive field excursions."""
from types import SimpleNamespace

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import (
    SlowRPCSimulation, _split_gap_field_excursions,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitEQSSolver, SplitVoltageState,
)
from test_planar_eqs_verification import planar_spec


@pytest.mark.parametrize("polarity", [-1., 1.])
def test_sub_resolution_field_excursion(polarity):
    geometry = SimpleNamespace(upper_nodes=np.array([[1]]), lower_nodes=np.array([[0]]),
                               blocked_columns=np.array([[False]]))
    model = SimpleNamespace(gap=1e-3, E0=9e6, deposition_geometry=geometry)
    old = SplitVoltageState.from_reference([0., polarity * 9000.])
    new = SplitVoltageState(old.reference_V, [0., 1e-18])
    assert np.array_equal(old.rounded_potential_V(), new.rounded_potential_V())
    signed, magnitude = _split_gap_field_excursions(model, geometry, old, new)
    expected = 1e-18 / 9000.
    assert signed == pytest.approx(expected, rel=1e-14, abs=0.)
    assert magnitude == pytest.approx(expected, rel=1e-14, abs=0.)


@pytest.mark.parametrize("blocked", [False, True])
def test_field_excursion_distinguishes_reversal_and_magnitude(blocked):
    geometry = SimpleNamespace(upper_nodes=np.array([[1, 3]]),
                               lower_nodes=np.array([[0, 2]]),
                               blocked_columns=np.array([[False, blocked]]))
    model = SimpleNamespace(gap=1., E0=10., deposition_geometry=geometry)
    old = SplitVoltageState([0., 0., 0., 0.], [0., 2., 0., 0.])
    new = SplitVoltageState(old.reference_V, [0., -2., 0., 6.])
    signed, magnitude = _split_gap_field_excursions(model, geometry, old, new)
    assert signed == pytest.approx(0.4 if blocked else 0.6)
    assert magnitude == pytest.approx(0.6)  # all gaps, including blocked
    reversal_geometry = SimpleNamespace(upper_nodes=np.array([[1]]),
                                        lower_nodes=np.array([[0]]),
                                        blocked_columns=np.array([[False]]))
    reversal_model = SimpleNamespace(gap=1., E0=10., deposition_geometry=reversal_geometry)
    reversal_old = SplitVoltageState([0., 0.], [0., 2.])
    reversal_new = SplitVoltageState([0., 0.], [0., -2.])
    assert _split_gap_field_excursions(reversal_model, reversal_geometry,
                                       reversal_old, reversal_new) == (0.4, 0.0)
    with pytest.raises(ValueError, match="unchanged reference"):
        _split_gap_field_excursions(reversal_model, reversal_geometry, reversal_old,
                                    SplitVoltageState.from_reference([0., 1.]))


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_driver_rejects_sub_resolution_signed_field_change(dimension, monkeypatch):
    # Prescribed synthetic advancement isolates the controller, not the PDE.
    # Binary-exact increments give zero step-doubling error.
    dt = 2.0**-10
    rate = 2.0**-50
    spec = planar_spec(dimension, 1)
    temporal = spec.cfg[f"temporal{dimension.lower()}"]
    temporal["newton"] = {"potential_representation": "split"}
    temporal["adaptive_time"] = dict(
        dt_initial_s=dt, dt_min_s=dt/2, dt_max_s=dt,
        enforce_max_gap_field_change=True,
        max_gap_field_change_fraction=0.75 * rate * dt / 6000.,
        potential_atol_V=1., potential_rtol=0.,
    )
    sim = SlowRPCSimulation(spec)
    assert sim.model.gap * sim.model.E0 == pytest.approx(6000.)

    def synthetic_step(self, state, step_dt, **kwargs):
        corr = state.correction_V.copy()
        nodes = np.unique(self.geometry.upper_nodes)
        assert not np.intersect1d(nodes, self.fixed).size
        corr[nodes] += rate * step_dt
        return SimpleNamespace(state=SplitVoltageState(state.reference_V, corr), iterations=1,
                               timing_details=lambda: {"nonlinear_iterations": 1})

    monkeypatch.setattr(SplitEQSSolver, "step", synthetic_step)
    rows = []
    result = sim.run_transient(end_time_s=dt, timing_callback=rows.append)
    attempts = [row for row in rows if row["event"] == "solver_attempt"]
    assert [row["status"] for row in attempts] == [
        "rejected_field_change", "accepted", "accepted",
    ]
    assert attempts[0]["details"]["normalized_temporal_error"] == 0.
    expected = rate * dt / (sim.model.gap * sim.model.E0)
    assert attempts[0]["details"]["signed_active_field_change"] == pytest.approx(
        expected, rel=1e-14, abs=0.)
    assert result.completed
    np.testing.assert_array_equal(result.accepted_dt_s, [0., dt/2, dt/2])
    np.testing.assert_allclose(result.max_gap_field_change_fraction,
                               [0., expected/2, expected/2], rtol=1e-14, atol=0.)
