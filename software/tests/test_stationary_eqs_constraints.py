from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csc_matrix

from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    scaled_stationary_current_balance, solve_stationary_eqs,
)
from test_planar_eqs_verification import GAP_M, HV, planar_model


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_passive_stationary_handles_three_insulating_gap_cells(dimension):
    model = planar_model(dimension, 3)
    model.apply_operations(hv_scale=1.0, flux_scale=0.0)
    result = solve_stationary_eqs(model)
    np.testing.assert_allclose(
        model.gap_effective_fields(result.potential_V) * GAP_M, HV, rtol=1e-10,
    )
    assert scaled_stationary_current_balance(
        model, result.potential_V, density_atol=1e-4, rtol=1e-8,
    )
    assert not scaled_stationary_current_balance(
        model, model.initial_state(), density_atol=1e-4, rtol=1e-8,
    )


def test_isolated_conductor_preserves_nonzero_total_charge():
    # A two-node conductor has no conductive connection to either boundary.
    # Capacitors of 2 F and 3 F connect it to fixed 10 V and 0 V, respectively.
    g = csc_matrix([[4.0, -4.0], [-4.0, 4.0]])
    c = csc_matrix([[3.0, -1.0], [-1.0, 4.0]])
    model = SimpleNamespace(
        cfg={}, _flux_Hz_cm2=0.0, N=4, free_idx=np.array([1, 2]),
        fixed_idx=np.array([0, 3]), fixed_V=np.array([10.0, 0.0]),
        Gff=g, Gfb=csc_matrix((2, 2)), Cff=c,
        full_from_free=lambda vf: np.r_[10.0, vf, 0.0],
    )
    seed = np.array([10.0, 9.0, 4.0, 0.0])  # Total floating charge = 10 C.
    result = solve_stationary_eqs(model, seed)
    np.testing.assert_allclose(result.potential_V, [10.0, 6.0, 6.0, 0.0])
    assert result.residual_inf_A == pytest.approx(0.0)
