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
        cfg={}, flux_Hz_cm2=0.0, N=4, free_idx=np.array([1, 2]),
        fixed_idx=np.array([0, 3]), fixed_V=np.array([10.0, 0.0]),
        Gff=g, Gfb=csc_matrix((2, 2)), Cff=c,
        full_from_free=lambda vf: np.r_[10.0, vf, 0.0],
    )
    seed = np.array([10.0, 9.0, 4.0, 0.0])  # Total floating charge = 10 C.
    result = solve_stationary_eqs(model, seed)
    np.testing.assert_allclose(result.potential_V, [10.0, 6.0, 6.0, 0.0])
    assert result.residual_inf_A == pytest.approx(0.0)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("gap_cells", [2, 5])
def test_active_stationary_preserves_charge_in_insulating_gap(dimension, gap_cells):
    from test_planar_eqs_verification import GLASS_M, RHO_OHM_CM

    model = planar_model(dimension, gap_cells, active=True)
    seed = model.initial_state()
    nodes_per_plane = model.N // model.nz
    inner_z = np.flatnonzero((model.z > 2e-3 + 1e-12) & (model.z < 3e-3 - 1e-12))
    inner_nodes = (inner_z[:, None] * nodes_per_plane + np.arange(nodes_per_plane)).ravel()
    seed[inner_nodes] += 5.0
    result = solve_stationary_eqs(model, seed)
    series_resistance_area = 2 * GLASS_M * RHO_OHM_CM / 100
    expected = HV / (1 + series_resistance_area * 1e7 * 30e-12 / HV)
    np.testing.assert_allclose(
        model.gap_effective_fields(result.potential_V) * GAP_M, expected, rtol=1e-10,
    )
    seed_charge = (model.C @ seed)[inner_nodes]
    final_charge = (model.C @ result.potential_V)[inner_nodes]
    np.testing.assert_allclose(final_charge, seed_charge, rtol=1e-9, atol=1e-18)


@pytest.mark.parametrize("depth", [0.01, 1.0, 10.0])
def test_surface_current_tolerance_scales_with_receiver_area(depth):
    area = np.array([depth / 2])
    kernel = SimpleNamespace(
        receiver_nodes=np.array([0]), receiver_area_m2=area,
        K_sigma_C_m2_per_event=csc_matrix([[1.0]]),
    )
    current = np.r_[0.8 * area, 0.0, 0.0, 0.0]
    model = SimpleNamespace(
        N=4, G=csc_matrix((4, 4)), free_idx=np.arange(4), depth=depth,
        x=np.array([0.0, 1.0]), z=np.array([0.0, 0.1]),
        deposition_result=lambda _: SimpleNamespace(kernel=kernel, current_A=current),
    )
    assert scaled_stationary_current_balance(
        model, np.zeros(4), density_atol=0.0, rtol=0.0, surface_atol=1.0,
    )
    assert not scaled_stationary_current_balance(
        model, np.zeros(4), density_atol=0.0, rtol=0.0, surface_atol=0.7,
    )


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_below_threshold_receiver_is_not_classified_as_charge_conserving(dimension):
    from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
        _floating_charge_constraints,
    )

    model = planar_model(dimension, 2, active=True)
    model.cfg["rate_loading"]["tabulated_absolute_field"] = {
        "E_abs_V_m": [0.0, 4.8e6, 6e6], "q_pC": [0.0, 0.0, 30.0],
    }
    seed = model.initial_state()
    assert model.deposition_result(seed).kernel.K_sigma_C_m2_per_event.nnz == 0
    above = seed.copy()
    nodes_per_plane = model.N // model.nz
    upper_row = np.argmin(np.abs(model.z - 3e-3))
    above[upper_row * nodes_per_plane:(upper_row + 1) * nodes_per_plane] += 2000.0
    active = model.deposition_result(above)
    receivers = np.flatnonzero(active.current_A)
    assert receivers.size > 0
    assert np.all(np.isin(receivers, model.free_idx))

    # Remove conduction to isolate each node while retaining the actual
    # production deposition and capacitance operators.
    model.Gff = csc_matrix(model.Gff.shape)
    model.Gfb = csc_matrix(model.Gfb.shape)
    membership, _ = _floating_charge_constraints(
        model, model.deposition_connectivity_kernels(seed),
    )
    # Each active local source transfers charge between two floating nodes.
    # Neither receiver has an individually conserved charge, but the pair does.
    dense = membership.toarray()
    for node in receivers:
        row = np.flatnonzero(model.free_idx == node)[0]
        group = np.flatnonzero(dense[row])
        assert group.size == 1
        assert np.count_nonzero(dense[:, group[0]]) == 2
    middle_row = np.argmin(np.abs(model.z - 2.5e-3))
    middle_node = middle_row * nodes_per_plane
    row = np.flatnonzero(model.free_idx == middle_node)[0]
    group = np.flatnonzero(dense[row])
    assert group.size == 1
    assert np.count_nonzero(dense[:, group[0]]) == 1
