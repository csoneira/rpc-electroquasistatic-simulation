"""Analytical capacitor regression for temporal-before-spatial differencing."""
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csc_matrix

from mrpc_analysis.shared.electrode_currents import (
    backward_euler_reaction,
    direct_boundary_flux_reaction,
)
from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian
from mrpc_sim.stage1_run.step_2_eqs_evolution.terminal_reactions import (
    TerminalReactionRecorder,
)


@pytest.mark.parametrize("increment", [1e-18, -1e-18])
def test_small_nodal_increment_preserves_capacitive_reaction(increment):
    # Two x nodes, three z rows, vacuum, unit dimensions. Each vertical
    # edge has capacitance EPS0 / 2 F. Horizontal drops are zero.
    # This is an imposed trajectory for testing the diagnostic operator,
    # not a claim that the free nodes satisfy the evolution equations.
    fixed = np.array([0, 1, 4, 5])
    nominal = np.array([0., 0., 9000., 9000.])
    c = laplacian(6, np.array([0, 1, 2, 3]), np.array([2, 3, 4, 5]),
                  np.full(4, EPS0 / 2))
    zeros = np.zeros(6)
    model = SimpleNamespace(
        N=6, nx=2, nz=3, fixed_idx=fixed, free_idx=np.array([2, 3]),
        fixed_V=nominal, _nominal_fixed_V=nominal, C=c,
        G=csc_matrix((6, 6)), _flux_Hz_cm2=0.,
        dx=np.ones(1), dz=np.ones(2), depth=1.,
        epsr_elem=np.ones((2, 1)), sigma_elem=np.zeros((2, 1)),
        potential_grid=lambda v: np.asarray(v).reshape(3, 2),
        deposition_result=lambda v: SimpleNamespace(current_A=zeros),
        source_vector=lambda v: (zeros, None),
    )
    old = np.array([0., 0., 0., 0., 9000., 9000.])
    new = old.copy()
    new[2:4] = increment
    midpoint = old.copy()
    midpoint[2:4] = increment / 2
    dt = 1e-12
    expected_charge = -EPS0 * increment
    expected_current = expected_charge / dt

    reaction = backward_euler_reaction(model, old, new, dt)
    expected_nodes = expected_current * np.array([0.5, 0.5, -1., -1., 0.5, 0.5])
    np.testing.assert_allclose(reaction["displacement_vector_A"], expected_nodes,
                               rtol=1e-14, atol=0.)
    np.testing.assert_allclose(reaction["terminal_reaction_A"],
                               [expected_current, expected_current], rtol=1e-14, atol=0.)
    assert abs(reaction["global_residual_sum_A"]) <= abs(expected_current) * 1e-14

    direct = direct_boundary_flux_reaction(model, old, new, dt)
    for key in ("I_plus_A", "I_minus_A"):
        assert direct[key] == pytest.approx(expected_current, rel=1e-14, abs=0.)

    recorder = TerminalReactionRecorder(model)
    charge = recorder.accepted_charge(old, midpoint, new, dt)
    np.testing.assert_allclose(charge, [expected_charge, expected_charge],
                               rtol=1e-14, atol=0.)
