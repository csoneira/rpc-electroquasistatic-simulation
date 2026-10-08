import numpy as np

from mrpc_sim.deposition import (
    LocalGapColumnGeometry,
    evaluate_local_gap_column_deposition,
)


def _constant_cfg(q_pC=2.0):
    return {
        "rate_loading": {
            "deposited_charge_model": "constant",
            "reference_charge": {"source": "fixed_pC", "value_pC": q_pC},
        }
    }


def test_local_qe_backend_is_a_charge_conserving_k_operator():
    geometry = LocalGapColumnGeometry(
        lower_nodes=np.array([[0, 1]]),
        upper_nodes=np.array([[2, 3]]),
        dual_width_x_m=np.array([0.1, 0.2]),
        depth_m=1.0,
        blocked_columns=np.array([[False, True]]),
        n_eqs_nodes=4,
    )
    result = evaluate_local_gap_column_deposition(
        E_V_m=np.array([[1.0e5, 1.0e5]]),
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=np.array([10.0, 20.0]),
        geometry=geometry,
        cfg=_constant_cfg(),
    )

    # j = Phi*q in A/cm2 for the active local column; the blocked spacer column
    # receives no avalanche source.
    assert np.allclose(result.gap_current_density_A_cm2, [[2.0e-11, 0.0]])
    assert np.allclose(result.current_A, [2.0e-8, 0.0, -2.0e-8, 0.0])
    assert abs(result.net_deposition_current_A) < 1e-24

    # The explicit K representation has one source column and two receiving
    # surface rows per (gap, x) source bin.
    assert result.kernel.source_shape == (1, 2)
    assert result.kernel.K_sigma_C_m2_per_event.shape == (4, 2)
    assert result.kernel.backend_id == "local_gap_column_qE_zero_spread"


def test_local_k_reverses_surface_sign_when_gap_field_reverses():
    geometry = LocalGapColumnGeometry(
        lower_nodes=np.array([[0]]),
        upper_nodes=np.array([[1]]),
        dual_width_x_m=np.array([0.5]),
        depth_m=1.0,
        blocked_columns=np.array([[False]]),
        n_eqs_nodes=2,
    )
    result = evaluate_local_gap_column_deposition(
        E_V_m=np.array([[-1.0e5]]),
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=np.array([10.0]),
        geometry=geometry,
        cfg=_constant_cfg(1.0),
    )

    assert result.gap_current_density_A_cm2[0, 0] < 0.0
    assert result.current_A[0] < 0.0
    assert result.current_A[1] > 0.0
    assert abs(result.net_deposition_current_A) < 1e-24
