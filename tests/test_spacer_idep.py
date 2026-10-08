from __future__ import annotations

import numpy as np

from mrpc_sim.deposition import (
    GAUSSIAN_SPECIES_SPREAD_BACKEND,
    LocalGapColumnGeometry,
    evaluate_gaussian_species_spread_deposition,
)
from mrpc_sim.model2d_nodal import RPC2DNodalTemporal
from mrpc_sim.spacer_idep import assemble_spacer_idep_to_eqs, spacer_side_area_m2


def _cfg(*, tabulated=False):
    rate_loading = (
        {
            "deposited_charge_model": "tabulated",
            "tabulated": {"E_over_E0": [0.0, 2.0], "q_pC": [1.0, 3.0]},
        }
        if tabulated
        else {
            "deposited_charge_model": "constant",
            "reference_charge": {"source": "fixed_pC", "value_pC": 2.0},
        }
    )
    return {
        "rate_loading": rate_loading,
        "deposition": {
            "backend": GAUSSIAN_SPECIES_SPREAD_BACKEND,
            "gaussian_species_spread": {
                "electron_sigma_mm": 3.0,
                "ion_sigma_mm": 1.0,
                "truncate_sigma": 4.0,
                "respect_blocked_segments": True,
            },
        },
    }


def _toy_geometry(*, spacer_shape="disk"):
    x = np.arange(5, dtype=float) * 1.0e-3
    z = np.array([0.0, 0.5e-3, 1.0e-3])
    area = spacer_side_area_m2(
        spacer_shape,
        gap_m=1.0e-3,
        fishing_line_diameter_m=1.0e-3,
        depth_m=1.0,
    )
    geometry = LocalGapColumnGeometry(
        lower_nodes=np.array([[0, 1, 2, 3, 4]]),
        upper_nodes=np.array([[10, 11, 12, 13, 14]]),
        dual_width_x_m=np.full(5, 1.0e-3),
        depth_m=1.0,
        blocked_columns=np.array([[False, True, True, True, False]]),
        n_eqs_nodes=15,
        x_m=x,
        spacer_side_area_m2=area,
    )
    return geometry, x, z


def _evaluate_and_assemble(E, *, spacer_shape="disk", tabulated=False):
    geometry, x, z = _toy_geometry(spacer_shape=spacer_shape)
    flux = np.array([10.0, 0.0, 0.0, 0.0, 0.0])
    raw = evaluate_gaussian_species_spread_deposition(
        E_V_m=E,
        E0_V_m=1.0e5,
        local_flux_Hz_cm2=flux,
        geometry=geometry,
        cfg=_cfg(tabulated=tabulated),
    )
    assembled = assemble_spacer_idep_to_eqs(
        raw,
        local_flux_Hz_cm2=flux,
        x_m=x,
        z_m=z,
        nx=5,
        gap_bounds_z_m=((0.0, 1.0e-3),),
        spacer_shape=spacer_shape,
        depth_m=1.0,
    )
    return raw, assembled


def test_disk_spacer_intercepted_charge_becomes_idep_without_losing_charge():
    raw, result = _evaluate_and_assemble(np.full((1, 5), 1.0e5))

    assert raw.unassembled_receiver_current_A != 0.0
    assert np.all(result.kernel.receiver_nodes >= 0)
    assert result.unassembled_receiver_current_A == 0.0
    assert np.isclose(result.net_physical_deposition_current_A, 0.0, atol=1e-24)
    assert np.isclose(result.net_deposition_current_A, 0.0, atol=1e-24)
    assert np.allclose(
        result.kernel.column_charge_balance_C(),
        raw.kernel.column_charge_balance_C(),
        atol=1e-24,
    )

    spacer_rows = np.asarray(
        [i for i, kind in enumerate(result.kernel.receiver_kinds) if kind == "spacer_gas_face"]
    )
    spacer_nodes = np.unique(result.kernel.receiver_nodes[spacer_rows])
    assert spacer_rows.size > 2
    assert np.sum(np.abs(result.current_A[spacer_nodes])) > 0.0


def test_fishing_line_spacer_current_is_injected_at_midplane_nodes():
    raw, result = _evaluate_and_assemble(
        np.full((1, 5), 1.0e5),
        spacer_shape="fishing_line",
    )

    spacer_rows = np.asarray(
        [i for i, kind in enumerate(result.kernel.receiver_kinds) if kind == "spacer_gas_face"]
    )
    spacer_nodes = np.unique(result.kernel.receiver_nodes[spacer_rows])
    # z midpoint is row 1 for the toy mesh; left/right x indices are 1 and 3.
    assert set(spacer_nodes).issubset({6, 8})
    assert np.sum(np.abs(result.current_A[spacer_nodes])) > 0.0
    assert np.isclose(result.net_deposition_current_A, 0.0, atol=1e-24)
    assert np.allclose(
        result.kernel.column_charge_balance_C(),
        raw.kernel.column_charge_balance_C(),
        atol=1e-24,
    )


def test_spacer_idep_qe_derivative_matches_finite_difference():
    E0 = 1.0e5
    E = np.full((1, 5), E0)
    _, result = _evaluate_and_assemble(E, tabulated=True)
    analytic = result.dcurrent_dratio_A_per_source[:, 0].toarray().reshape(-1)

    eps = 1.0e-6
    Ep = E.copy()
    Em = E.copy()
    Ep[0, 0] = E0 * (1.0 + eps)
    Em[0, 0] = E0 * (1.0 - eps)
    _, plus = _evaluate_and_assemble(Ep, tabulated=True)
    _, minus = _evaluate_and_assemble(Em, tabulated=True)
    numeric = (plus.current_A - minus.current_A) / (2.0 * eps)

    assert np.allclose(analytic, numeric, rtol=2e-5, atol=1e-16)


def test_canonical_model_dispatches_gaussian_k_and_injects_spacer_idep():
    cfg = {
        "geometry": {
            "n_gaps": 1,
            "gap_mm": 0.25,
            "glass_thickness_mm": 0.35,
            "spacer_width_mm": 0.50,
            "domain_mm": 10.0,
            "aligned_offset_mm": 5.0,
            "stagger_offsets_mm": [5.0],
        },
        "electrical": {
            "voltage_per_gap_V": 2500.0,
            "epsilon_r_glass": 7.0,
            "epsilon_r_gas": 1.0,
            "epsilon_r_spacer": 3.0,
            "sigma_gas_S_m": 0.0,
            "sigma_spacer_S_m": 1.0e-12,
        },
        "temporal2d": {"fishing_line_diameter_mm": 0.25},
        "rate_loading": {
            "deposited_charge_model": "constant",
            "reference_charge": {"source": "fixed_pC", "value_pC": 2.0},
        },
        "deposition": {
            "backend": GAUSSIAN_SPECIES_SPREAD_BACKEND,
            "gaussian_species_spread": {
                # Make interception unambiguous: only the electron endpoint has
                # lateral spread in this end-to-end test.
                "electron_sigma_mm": 0.40,
                "ion_sigma_mm": 0.0,
                "truncate_sigma": 4.0,
                "respect_blocked_segments": True,
            },
        },
        # Localize the source immediately to the left of the spacer. Uniform
        # illumination is a poor test here because signed electron/ion spacer
        # currents can cancel by symmetry even though both are nonzero.
        "irradiation": {
            "profile": "delta",
            "normalization": "mean",
            "parameters": {"center_mm": 4.0},
        },
        "avalanche": {},
    }
    x = np.array([0.0, 0.0040, 0.00475, 0.0050, 0.00525, 0.0060, 0.0100])
    z = np.array([0.0, 0.00035, 0.000475, 0.00060, 0.00095])
    model = RPC2DNodalTemporal(
        x,
        z,
        "aligned",
        "disk",
        1.0e10,
        1000.0,
        cfg,
    )
    result = model.deposition_result(model.initial_state())

    assert result.kernel.backend_id == GAUSSIAN_SPECIES_SPREAD_BACKEND
    assert np.all(result.kernel.receiver_nodes >= 0)
    spacer_rows = np.asarray(
        [i for i, kind in enumerate(result.kernel.receiver_kinds) if kind == "spacer_gas_face"]
    )
    assert spacer_rows.size > 0
    spacer_nodes = np.unique(result.kernel.receiver_nodes[spacer_rows])
    assert np.sum(np.abs(result.current_A[spacer_nodes])) > 0.0
    assert np.isclose(np.sum(result.current_A), 0.0, atol=1e-22)
