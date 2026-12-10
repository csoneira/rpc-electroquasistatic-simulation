"""Nominal boundary voltages retain their scientific meaning during HV changes."""
from types import SimpleNamespace

import numpy as np
import pytest

from mrpc_analysis.shared.electrode_currents import terminal_groups
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import _nominal_voltage_scale_V
from mrpc_sim.stage1_run.step_2_eqs_evolution.terminal_reactions import TerminalReactionOperator
from test_planar_eqs_verification import planar_model


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_nominal_setpoints_and_terminal_groups_survive_hv_updates(dimension):
    model = planar_model(dimension, 2)
    nominal = model.fixed_V.copy()
    scale = max(float(np.max(np.abs(nominal))), 1.)
    groups = terminal_groups(model)
    terminal = TerminalReactionOperator(model)
    snapshot = model.nominal_fixed_V
    np.testing.assert_array_equal(snapshot, nominal)
    snapshot[:] = -123.
    np.testing.assert_array_equal(model.nominal_fixed_V, nominal)

    for hv_scale in (0., 0.25, 1.):
        model.apply_operations(hv_scale=hv_scale, flux_scale=0.)
        np.testing.assert_array_equal(model.fixed_V, nominal * hv_scale)
        np.testing.assert_array_equal(model.nominal_fixed_V, nominal)
        assert _nominal_voltage_scale_V(model) == scale
        for expected, actual in zip(groups, terminal_groups(model)):
            np.testing.assert_array_equal(actual, expected)
        current_terminal = TerminalReactionOperator(model)
        np.testing.assert_array_equal(current_terminal.levels, terminal.levels)
        np.testing.assert_array_equal(current_terminal.groups, terminal.groups)


@pytest.mark.parametrize("nominal, expected", [
    ([-6000., 2000.], 6000.),
    ([0., 0.], 1.),
    ([-0.2, 0.1], 1.),
])
def test_relative_voltage_scale_uses_volts_not_reference_field(nominal, expected):
    model = SimpleNamespace(nominal_fixed_V=np.array(nominal),
                            fixed_idx=np.arange(len(nominal)), E0=9e9)
    assert _nominal_voltage_scale_V(model) == expected


def test_relative_voltage_scale_rejects_missing_or_invalid_nominal_data():
    model = SimpleNamespace(fixed_idx=np.array([0, 1]), E0=9e9)
    with pytest.raises(AttributeError, match="nominal_fixed_V"):
        _nominal_voltage_scale_V(model)
    for invalid in ([100.], [100., np.nan], [100., np.inf]):
        model.nominal_fixed_V = np.array(invalid)
        with pytest.raises(ValueError, match="nominal_fixed_V"):
            _nominal_voltage_scale_V(model)
