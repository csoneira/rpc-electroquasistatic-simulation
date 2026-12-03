"""High-contrast DC currents must not be reconstructed from rounded potentials."""
import numpy as np
import pytest
from types import SimpleNamespace
from scipy.sparse import csc_matrix

from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import (
    laplacian, solve_passive_dc_currents, solve_split_voltage_currents,
)


@pytest.mark.parametrize("lead_S", [1e-6, 1e-2, 1e2, 1e6])
def test_series_lead_current_preserves_small_voltage_difference(lead_S):
    u, v = np.array([0, 1]), np.array([1, 2])
    weights = np.array([lead_S, 1e-12])
    fixed, fixed_V = np.array([0, 2]), np.array([2000., 0.])
    model = SimpleNamespace(N=3, G=laplacian(3, u, v, weights),
                            fixed_idx=fixed, fixed_V=fixed_V, _flux_Hz_cm2=0.)
    solved = solve_passive_dc_currents(model, np.array([2000., 2000., 0.]))
    expected = 2000. / (1. / lead_S + 1e12)
    np.testing.assert_allclose(solved.terminal_current_A, [expected, -expected], rtol=1e-12)
    np.testing.assert_allclose(solved.edge_current_A, [expected, expected], rtol=1e-12)
    assert solved.relative_kcl_error < 1e-12
    if lead_S == 1e6:
        assert solved.reference_V[1] + solved.correction_V[1] == 2000.
        assert solved.correction_V[1] != 0.


def test_disconnected_components_have_zero_dc_current_not_preserved_charge():
    solved = solve_split_voltage_currents(
        5, [0, 1, 3], [1, 2, 4], [1e6, 1e-12, 1.],
        [0, 2], [2000., 0.], [2000., 2000., 0., 4., 7.],
    )
    assert solved.edge_current_A[-1] == 0.
    assert np.all(solved.reference_V[3:] == 0.)


def test_current_only_api_rejects_active_model():
    model = SimpleNamespace(_flux_Hz_cm2=1.)
    with pytest.raises(ValueError, match="zero irradiation"):
        solve_passive_dc_currents(model, np.zeros(3))


def test_split_voltage_rejects_fractional_node_indices():
    with pytest.raises(ValueError, match="indices must be integers"):
        solve_split_voltage_currents(
            3, [0.5, 1], [1, 2], [1e-6, 1e-12],
            [0, 2], [2000., 0.], [2000., 2000., 0.],
        )
