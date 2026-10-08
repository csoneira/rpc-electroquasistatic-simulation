import numpy as np

from mrpc_sim.deposition import (
    GAUSSIAN_SPECIES_SPREAD_BACKEND,
    LocalGapColumnGeometry,
    deposition_residual_jacobian,
    evaluate_gaussian_species_spread_deposition,
    evaluate_local_gap_column_deposition,
)


def _constant_cfg(q_pC=2.0):
    return {
        "rate_loading": {
            "deposited_charge_model": "constant",
            "reference_charge": {"source": "fixed_pC", "value_pC": q_pC},
        }
    }


def _spread_cfg(
    *,
    q_pC=2.0,
    electron_sigma_mm=1.5,
    ion_sigma_mm=0.5,
    respect_blocked_segments=True,
):
    cfg = _constant_cfg(q_pC)
    cfg["deposition"] = {
        "backend": GAUSSIAN_SPECIES_SPREAD_BACKEND,
        "gaussian_species_spread": {
            "electron_sigma_mm": electron_sigma_mm,
            "ion_sigma_mm": ion_sigma_mm,
            "truncate_sigma": 4.0,
            "respect_blocked_segments": respect_blocked_segments,
        },
    }
    return cfg


def _five_column_geometry(*, blocked=None):
    if blocked is None:
        blocked = [False] * 5
    return LocalGapColumnGeometry(
        lower_nodes=np.array([[0, 1, 2, 3, 4]]),
        upper_nodes=np.array([[5, 6, 7, 8, 9]]),
        dual_width_x_m=np.full(5, 1.0e-3),
        depth_m=1.0,
        blocked_columns=np.asarray([blocked], dtype=bool),
        n_eqs_nodes=10,
        x_m=np.arange(5, dtype=float) * 1.0e-3,
    )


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

    assert np.allclose(result.gap_current_density_A_cm2, [[2.0e-11, 0.0]])
    assert np.allclose(result.current_A, [2.0e-8, 0.0, -2.0e-8, 0.0])
    assert abs(result.net_deposition_current_A) < 1e-24

    assert result.kernel.source_shape == (1, 2)
    assert result.kernel.K_sigma_C_m2_per_event.shape == (4, 2)
    assert result.kernel.backend_id == "local_gap_column_qE_zero_spread"
    assert result.kernel.component_ids == ("positive_ion", "electron")
    assert np.allclose(result.kernel.column_charge_balance_C(), 0.0, atol=1e-24)
    assert np.allclose(
        result.kernel.component_column_charge_C("positive_ion"),
        [2.0e-12, 0.0],
        atol=1e-24,
    )
    assert np.allclose(
        result.kernel.component_column_charge_C("electron"),
        [-2.0e-12, 0.0],
        atol=1e-24,
    )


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


def test_gaussian_species_spread_is_nonlocal_and_exactly_charge_conserving():
    geometry = _five_column_geometry()
    flux = np.array([0.0, 0.0, 10.0, 0.0, 0.0])
    result = evaluate_gaussian_species_spread_deposition(
        E_V_m=np.full((1, 5), 1.0e5),
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=flux,
        geometry=geometry,
        cfg=_spread_cfg(),
    )

    assert result.kernel.backend_id == GAUSSIAN_SPECIES_SPREAD_BACKEND
    assert np.allclose(result.kernel.column_charge_balance_C(), 0.0, atol=1e-24)
    assert abs(result.net_deposition_current_A) < 1e-24

    ion = result.kernel.component_matrix("positive_ion")
    electron = result.kernel.component_matrix("electron")
    source = 2
    # Positive E: ions land on lower receiver rows and electrons on upper rows.
    assert ion[:5, source].nnz > 1
    assert ion[5:, source].nnz == 0
    assert electron[:5, source].nnz == 0
    assert electron[5:, source].nnz > 1

    # Both kernels may touch the same finite set of bins after truncation, so
    # compare the physically meaningful charge-weighted lateral variance.
    x = geometry.x_m
    ion_q = (
        ion[:5, source].toarray().reshape(-1)
        * result.kernel.receiver_area_m2[:5]
    )
    electron_q = -(
        electron[5:, source].toarray().reshape(-1)
        * result.kernel.receiver_area_m2[5:]
    )
    ion_p = ion_q / np.sum(ion_q)
    electron_p = electron_q / np.sum(electron_q)
    ion_mean = np.sum(ion_p * x)
    electron_mean = np.sum(electron_p * x)
    ion_var = np.sum(ion_p * (x - ion_mean) ** 2)
    electron_var = np.sum(electron_p * (x - electron_mean) ** 2)
    assert electron_var > ion_var

    assert np.isclose(
        result.kernel.component_column_charge_C("positive_ion")[source],
        2.0e-12,
        rtol=1e-12,
    )
    assert np.isclose(
        result.kernel.component_column_charge_C("electron")[source],
        -2.0e-12,
        rtol=1e-12,
    )


def test_zero_width_species_spread_recovers_zero_spread_backend_exactly():
    geometry = _five_column_geometry()
    flux = np.array([2.0, 4.0, 6.0, 8.0, 10.0])
    E = np.array([[1.0e5, -1.0e5, 1.0e5, -1.0e5, 1.0e5]])
    local = evaluate_local_gap_column_deposition(
        E_V_m=E,
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=flux,
        geometry=geometry,
        cfg=_constant_cfg(1.5),
    )
    spread = evaluate_gaussian_species_spread_deposition(
        E_V_m=E,
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=flux,
        geometry=geometry,
        cfg=_spread_cfg(
            q_pC=1.5,
            electron_sigma_mm=0.0,
            ion_sigma_mm=0.0,
        ),
    )

    assert np.array_equal(spread.current_A, local.current_A)
    assert np.array_equal(
        spread.kernel.K_sigma_C_m2_per_event.toarray(),
        local.kernel.K_sigma_C_m2_per_event.toarray(),
    )


def test_spread_does_not_cross_blocked_spacer_segment_by_default():
    geometry = _five_column_geometry(blocked=[False, False, True, False, False])
    result = evaluate_gaussian_species_spread_deposition(
        E_V_m=np.full((1, 5), 1.0e5),
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=np.array([10.0, 0.0, 0.0, 0.0, 0.0]),
        geometry=geometry,
        cfg=_spread_cfg(electron_sigma_mm=10.0, ion_sigma_mm=10.0),
    )

    source = 0
    total = result.kernel.K_sigma_C_m2_per_event[:, source].toarray().reshape(-1)
    # Rows 3,4 and 8,9 are on the far side of blocked source/receiver column 2.
    assert np.all(total[[3, 4, 8, 9]] == 0.0)
    assert np.allclose(result.kernel.column_charge_balance_C(), 0.0, atol=1e-24)


def test_nonlocal_deposition_jacobian_matches_finite_difference():
    geometry = LocalGapColumnGeometry(
        lower_nodes=np.array([[0, 1, 2]]),
        upper_nodes=np.array([[3, 4, 5]]),
        dual_width_x_m=np.full(3, 1.0e-3),
        depth_m=1.0,
        blocked_columns=np.zeros((1, 3), dtype=bool),
        n_eqs_nodes=6,
        x_m=np.arange(3, dtype=float) * 1.0e-3,
    )
    cfg = {
        "rate_loading": {
            "deposited_charge_model": "tabulated",
            "tabulated": {
                "E_over_E0": [0.0, 2.0],
                "q_pC": [1.0, 3.0],
            },
        },
        "deposition": {
            "backend": GAUSSIAN_SPECIES_SPREAD_BACKEND,
            "gaussian_species_spread": {
                "electron_sigma_mm": 1.5,
                "ion_sigma_mm": 0.6,
                "truncate_sigma": 4.0,
                "respect_blocked_segments": True,
            },
        },
    }
    E0 = 1.0e5
    gap = 1.0e-3
    flux = np.array([10.0, 20.0, 30.0])
    V = np.array([0.0, 0.0, 0.0, 80.0, 100.0, 120.0])

    def evaluate(v):
        E = (v[geometry.upper_nodes] - v[geometry.lower_nodes]) / gap
        return evaluate_gaussian_species_spread_deposition(
            E_V_m=E,
            E0_V_m=E0,
            local_flux_Hz_cm2=flux,
            geometry=geometry,
            cfg=cfg,
        )

    result = evaluate(V)
    mapping = np.arange(6, dtype=int)
    J = deposition_residual_jacobian(
        result=result,
        geometry=geometry,
        E0_V_m=E0,
        gap_m=gap,
        global_to_free=mapping,
    ).toarray()

    eps = 1.0e-5
    numeric = np.zeros((6, 6))
    for col in range(6):
        vp = V.copy()
        vm = V.copy()
        vp[col] += eps
        vm[col] -= eps
        # The residual contribution is -I_dep.
        numeric[:, col] = -(evaluate(vp).current_A - evaluate(vm).current_A) / (
            2.0 * eps
        )

    assert np.allclose(J, numeric, rtol=2e-5, atol=1e-16)
