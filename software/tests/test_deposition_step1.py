import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition import (
    GAUSSIAN_SPECIES_SPREAD_BACKEND,
    LIGHTWEIGHT_MONTE_CARLO_BACKEND,
    DepositionError,
    LocalGapColumnGeometry,
    deposition_residual_jacobian,
    evaluate_gap_column_deposition,
    evaluate_gaussian_species_spread_deposition,
    evaluate_lightweight_monte_carlo_deposition,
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


def _mc_cfg(
    *,
    q_pC=2.0,
    electron_sigma_mm=1.5,
    ion_sigma_mm=0.5,
    samples=256,
    seed=12345,
):
    cfg = _constant_cfg(q_pC)
    cfg["deposition"] = {
        "backend": LIGHTWEIGHT_MONTE_CARLO_BACKEND,
        "lightweight_monte_carlo": {
            "electron_sigma_mm": electron_sigma_mm,
            "ion_sigma_mm": ion_sigma_mm,
            "truncate_sigma": 4.0,
            "respect_blocked_segments": True,
            "samples_per_species": samples,
            "seed": seed,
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
        spacer_side_area_m2=0.25e-3,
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
    assert abs(result.net_physical_deposition_current_A) < 1e-24

    assert result.kernel.source_shape == (1, 2)
    assert result.kernel.K_sigma_C_m2_per_event.shape == (4, 2)
    assert result.kernel.backend_id == "local_gap_column_qE_zero_spread"
    assert result.kernel.component_ids == ("positive_ion", "electron")
    assert result.kernel.surface_ids == (
        "rpc_detector_0:gap0:lower_resistive_surface",
        "rpc_detector_0:gap0:upper_resistive_surface",
    )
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
    assert abs(result.net_physical_deposition_current_A) < 1e-24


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
    assert abs(result.net_physical_deposition_current_A) < 1e-24

    ion = result.kernel.component_matrix("positive_ion")
    electron = result.kernel.component_matrix("electron")
    source = 2
    assert ion[:5, source].nnz > 1
    assert ion[5:, source].nnz == 0
    assert electron[:5, source].nnz == 0
    assert electron[5:, source].nnz > 1

    x = geometry.x_m
    ion_q = ion[:5, source].toarray().reshape(-1) * result.kernel.receiver_area_m2[:5]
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


def test_spacer_interception_is_not_renormalized_onto_remaining_plate():
    blocked_geometry = _five_column_geometry(
        blocked=[False, False, True, False, False]
    )
    open_geometry = _five_column_geometry()
    cfg = _spread_cfg(electron_sigma_mm=2.0, ion_sigma_mm=0.5)
    flux = np.array([10.0, 0.0, 0.0, 0.0, 0.0])
    E = np.full((1, 5), 1.0e5)

    blocked = evaluate_gaussian_species_spread_deposition(
        E_V_m=E,
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=flux,
        geometry=blocked_geometry,
        cfg=cfg,
    )
    open_result = evaluate_gaussian_species_spread_deposition(
        E_V_m=E,
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=flux,
        geometry=open_geometry,
        cfg=cfg,
    )

    source = 0
    blocked_e = blocked.kernel.component_matrix("electron")[:, source].toarray().reshape(-1)
    open_e = open_result.kernel.component_matrix("electron")[:, source].toarray().reshape(-1)

    # The accessible near-side plate density is unchanged; it is not boosted to
    # compensate charge intercepted by the spacer.
    assert np.allclose(blocked_e[5:7], open_e[5:7], rtol=1e-13, atol=0.0)
    # Nothing reaches plate patches on the far side when first-hit interception
    # is enabled.
    assert np.all(blocked_e[8:10] == 0.0)

    spacer_left = "rpc_detector_0:gap0:spacer0:left_side"
    intercepted_e = blocked.kernel.surface_column_charge_C(
        spacer_left, "electron"
    )[source]
    assert intercepted_e < 0.0

    # Physical K remains conservative, but some current is deliberately not
    # assembled to EQS nodes because spacer surface charge is not yet an EQS DOF.
    assert np.allclose(blocked.kernel.column_charge_balance_C(), 0.0, atol=1e-24)
    assert abs(blocked.net_physical_deposition_current_A) < 1e-24
    assert blocked.unassembled_receiver_current_A != 0.0
    assert blocked.net_deposition_current_A != 0.0


def test_finite_spread_with_spacer_requires_physical_spacer_area():
    geometry = LocalGapColumnGeometry(
        lower_nodes=np.array([[0, 1, 2]]),
        upper_nodes=np.array([[3, 4, 5]]),
        dual_width_x_m=np.full(3, 1.0e-3),
        depth_m=1.0,
        blocked_columns=np.array([[False, True, False]]),
        n_eqs_nodes=6,
        x_m=np.arange(3, dtype=float) * 1.0e-3,
    )
    with pytest.raises(DepositionError, match="spacer_side_area_m2"):
        evaluate_gaussian_species_spread_deposition(
            E_V_m=np.full((1, 3), 1.0e5),
            E0_V_m=1.0e5,
            local_flux_Hz_cm2=np.array([10.0, 0.0, 0.0]),
            geometry=geometry,
            cfg=_spread_cfg(),
        )


def test_lightweight_mc_is_reproducible_conservative_and_spacer_aware():
    geometry = _five_column_geometry(
        blocked=[False, False, True, False, False]
    )
    cfg = _mc_cfg(samples=256, seed=77)
    kwargs = dict(
        E_V_m=np.full((1, 5), 1.0e5),
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=np.array([10.0, 0.0, 0.0, 0.0, 0.0]),
        geometry=geometry,
        cfg=cfg,
    )
    first = evaluate_lightweight_monte_carlo_deposition(**kwargs)
    second = evaluate_lightweight_monte_carlo_deposition(**kwargs)

    assert first.kernel.backend_id == LIGHTWEIGHT_MONTE_CARLO_BACKEND
    assert np.array_equal(
        first.kernel.K_sigma_C_m2_per_event.toarray(),
        second.kernel.K_sigma_C_m2_per_event.toarray(),
    )
    assert np.allclose(first.kernel.column_charge_balance_C(), 0.0, atol=1e-24)
    assert abs(first.net_physical_deposition_current_A) < 1e-24

    source = 0
    assert np.isclose(
        first.kernel.component_column_charge_C("positive_ion")[source],
        2.0e-12,
        atol=1e-24,
    )
    assert np.isclose(
        first.kernel.component_column_charge_C("electron")[source],
        -2.0e-12,
        atol=1e-24,
    )
    spacer_left = "rpc_detector_0:gap0:spacer0:left_side"
    assert first.kernel.surface_column_charge_C(spacer_left, "electron")[source] < 0.0


def test_dispatcher_selects_lightweight_mc_backend():
    geometry = _five_column_geometry()
    result = evaluate_gap_column_deposition(
        E_V_m=np.full((1, 5), 1.0e5),
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=np.ones(5),
        geometry=geometry,
        cfg=_mc_cfg(samples=32),
    )
    assert result.kernel.backend_id == LIGHTWEIGHT_MONTE_CARLO_BACKEND


def test_nonlocal_gaussian_jacobian_matches_finite_difference():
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
        numeric[:, col] = -(evaluate(vp).current_A - evaluate(vm).current_A) / (
            2.0 * eps
        )

    assert np.allclose(J, numeric, rtol=2e-5, atol=1e-16)
    relative_asymmetry = np.linalg.norm(J - J.T) / np.linalg.norm(J)
    symmetric_part_eigenvalues = np.linalg.eigvalsh(0.5 * (J + J.T))
    assert relative_asymmetry > 0.4
    assert np.count_nonzero(symmetric_part_eigenvalues < 0.0) >= 1


def test_lightweight_mc_jacobian_matches_finite_difference_with_fixed_seed():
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
            "backend": LIGHTWEIGHT_MONTE_CARLO_BACKEND,
            "lightweight_monte_carlo": {
                "electron_sigma_mm": 1.2,
                "ion_sigma_mm": 0.4,
                "truncate_sigma": 4.0,
                "samples_per_species": 128,
                "seed": 91,
            },
        },
    }
    E0 = 1.0e5
    gap = 1.0e-3
    flux = np.array([10.0, 20.0, 30.0])
    V = np.array([0.0, 0.0, 0.0, 80.0, 100.0, 120.0])

    def evaluate(v):
        E = (v[geometry.upper_nodes] - v[geometry.lower_nodes]) / gap
        return evaluate_lightweight_monte_carlo_deposition(
            E_V_m=E,
            E0_V_m=E0,
            local_flux_Hz_cm2=flux,
            geometry=geometry,
            cfg=cfg,
        )

    result = evaluate(V)
    J = deposition_residual_jacobian(
        result=result,
        geometry=geometry,
        E0_V_m=E0,
        gap_m=gap,
        global_to_free=np.arange(6, dtype=int),
    ).toarray()

    eps = 1.0e-5
    numeric = np.zeros((6, 6))
    for col in range(6):
        vp = V.copy()
        vm = V.copy()
        vp[col] += eps
        vm[col] -= eps
        numeric[:, col] = -(evaluate(vp).current_A - evaluate(vm).current_A) / (
            2.0 * eps
        )

    assert np.allclose(J, numeric, rtol=2e-5, atol=1e-16)
