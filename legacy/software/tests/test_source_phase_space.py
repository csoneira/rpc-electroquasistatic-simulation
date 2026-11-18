import numpy as np
import pytest
from scipy.sparse import csc_matrix

from mrpc_sim.stage1_run.step_1_deposition.deposition import (
    DepositionError,
    LocalGapColumnGeometry,
    SurfaceDepositionKernel,
    evaluate_local_gap_column_deposition,
)
from mrpc_sim_legacy.source_space import (
    DepositionSourceSpace,
    integrate_source_event_rate_Hz,
    integrate_source_flux_Hz_m2,
    local_gap_column_source_space,
    nodal_current_operator_C_per_event,
    validate_kernel_source_space,
)


def _constant_cfg(q_pC=2.0):
    return {
        "rate_loading": {
            "deposited_charge_model": "constant",
            "reference_charge": {"source": "fixed_pC", "value_pC": q_pC},
        }
    }


def test_arbitrary_track_state_source_space_integrates_event_rates_without_gap_x_assumption():
    q = 2.0e-12
    kernel = SurfaceDepositionKernel(
        K_sigma_C_m2_per_event=csc_matrix(
            np.array(
                [
                    [q, q, q],
                    [-q, -q, -q],
                ]
            )
        ),
        receiver_nodes=np.array([0, 1]),
        receiver_area_m2=np.ones(2),
        source_area_m2=np.ones(3),
        n_eqs_nodes=2,
        source_shape=(3,),
        backend_id="synthetic_track_state",
    )
    source_space = DepositionSourceSpace(
        source_shape=(3,),
        source_ids=("track0", "track1", "track2"),
        source_kinds=("incident_track",) * 3,
        source_metadata=(
            {
                "x_m": 1.0e-3,
                "z_m": 0.0,
                "theta_rad": 0.0,
                "particle_energy_MeV": 1000.0,
                "particle_species": "mu-",
            },
            {
                "x_m": 2.0e-3,
                "z_m": 0.0,
                "theta_rad": 0.25,
                "particle_energy_MeV": 3000.0,
                "particle_species": "mu-",
            },
            {
                "x_m": 3.0e-3,
                "z_m": 0.0,
                "theta_rad": -0.4,
                "particle_energy_MeV": 5000.0,
                "particle_species": "proton",
            },
        ),
    )

    accounting = integrate_source_event_rate_Hz(
        kernel,
        source_space,
        np.array([2.0, 3.0, 5.0]),
    )

    assert np.allclose(accounting["nodal_current_A"], [10.0 * q, -10.0 * q])
    assert np.isclose(accounting["net_physical_receiver_current_A"], 0.0, atol=1e-24)
    assert source_space.source_metadata[1]["theta_rad"] == 0.25
    assert source_space.source_metadata[2]["particle_species"] == "proton"

    operator = nodal_current_operator_C_per_event(kernel, source_space)
    assert np.allclose(
        np.asarray(operator @ np.array([2.0, 3.0, 5.0])).reshape(-1),
        accounting["nodal_current_A"],
    )


def test_local_gap_source_space_exposes_compatibility_gap_x_metadata():
    geometry = LocalGapColumnGeometry(
        lower_nodes=np.array([[0, 1], [2, 3]]),
        upper_nodes=np.array([[4, 5], [6, 7]]),
        dual_width_x_m=np.array([0.1, 0.2]),
        depth_m=1.0,
        blocked_columns=np.array([[False, True], [False, False]]),
        n_eqs_nodes=8,
        x_m=np.array([0.5, 1.5]),
    )

    source_space = local_gap_column_source_space(geometry)

    assert source_space.source_shape == (2, 2)
    assert source_space.source_ids == ("gap0:x0", "gap0:x1", "gap1:x0", "gap1:x1")
    assert source_space.source_kinds == ("local_gap_column",) * 4
    assert source_space.source_metadata[1]["gap_index"] == 0
    assert source_space.source_metadata[1]["x_index"] == 1
    assert source_space.source_metadata[1]["blocked"] is True
    assert source_space.source_metadata[3]["x_m"] == 1.5
    assert np.allclose(source_space.source_area_m2, [0.1, 0.2, 0.1, 0.2])


def test_generic_flux_adapter_exactly_recovers_legacy_local_gap_integration():
    geometry = LocalGapColumnGeometry(
        lower_nodes=np.array([[0, 1]]),
        upper_nodes=np.array([[2, 3]]),
        dual_width_x_m=np.array([0.1, 0.2]),
        depth_m=1.0,
        blocked_columns=np.array([[False, True]]),
        n_eqs_nodes=4,
        x_m=np.array([0.0, 1.0]),
    )
    local_flux_Hz_cm2 = np.array([10.0, 20.0])
    result = evaluate_local_gap_column_deposition(
        E_V_m=np.array([[1.0e5, 1.0e5]]),
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=local_flux_Hz_cm2,
        geometry=geometry,
        cfg=_constant_cfg(),
    )
    source_space = local_gap_column_source_space(geometry)
    flux_Hz_m2 = np.broadcast_to(
        local_flux_Hz_cm2[None, :] * 1e4,
        source_space.source_shape,
    )

    accounting = integrate_source_flux_Hz_m2(
        result.kernel,
        source_space,
        flux_Hz_m2,
    )

    assert np.array_equal(accounting["nodal_current_A"], result.current_A)
    assert np.array_equal(accounting["receiver_current_A"], result.receiver_current_A)
    assert np.isclose(accounting["net_physical_receiver_current_A"], 0.0, atol=1e-24)


def test_flux_conversion_is_optional_but_requires_area_when_requested():
    source_space = DepositionSourceSpace(
        source_shape=(2,),
        source_ids=("a", "b"),
        source_kinds=("track", "track"),
    )
    assert np.array_equal(
        source_space.validated_event_rate_Hz(np.array([3.0, 4.0])),
        [3.0, 4.0],
    )
    with pytest.raises(DepositionError, match="source_area_m2"):
        source_space.event_rate_from_flux_Hz_m2(np.array([1.0, 1.0]))


def test_kernel_source_space_shape_mismatch_is_rejected():
    kernel = SurfaceDepositionKernel(
        K_sigma_C_m2_per_event=csc_matrix(np.array([[1.0, 1.0], [-1.0, -1.0]])),
        receiver_nodes=np.array([0, 1]),
        receiver_area_m2=np.ones(2),
        source_area_m2=np.ones(2),
        n_eqs_nodes=2,
        source_shape=(1, 2),
        backend_id="synthetic",
    )
    source_space = DepositionSourceSpace(source_shape=(2,))

    with pytest.raises(DepositionError, match="shape"):
        validate_kernel_source_space(kernel, source_space)


def test_source_space_rejects_duplicate_ids_and_negative_event_rates():
    with pytest.raises(DepositionError, match="unique"):
        DepositionSourceSpace(
            source_shape=(2,),
            source_ids=("same", "same"),
        )

    source_space = DepositionSourceSpace(source_shape=(2,))
    with pytest.raises(DepositionError, match="non-negative"):
        source_space.validated_event_rate_Hz(np.array([1.0, -1.0]))
