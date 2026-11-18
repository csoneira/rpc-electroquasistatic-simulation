from copy import deepcopy

import numpy as np

from mrpc_sim.shared.config import load_config, load_shared_default_config
from mrpc_sim.stage0_setup.mesh2d import (
    build_temporal_2d_x_mesh,
    build_temporal_2d_z_mesh,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.model2d_nodal import (
    REGION_GAS,
    REGION_SPACER,
    RPC2DNodalTemporal,
)
from mrpc_sim_legacy.frontends.two_d_nodal import run_case, run_operating_point


def _small_cfg():
    cfg = deepcopy(
        load_shared_default_config()
    )
    cfg["geometry"]["domain_mm"] = 8.0
    cfg["geometry"]["stagger_offsets_mm"] = [
        0.0,
        -2.0,
        2.0,
    ]
    cfg["temporal2d"]["mesh"].update(
        {
            "x_fine_dx_mm": 0.05,
            "x_medium_dx_mm": 0.2,
            "x_coarse_dx_mm": 1.0,
            "x_fine_halfwidth_mm": 0.4,
            "x_medium_halfwidth_mm": 1.0,
            "z_gap_dz_mm": 0.025,
            "z_glass_dz_mm": 0.07,
        }
    )
    cfg["temporal2d"][
        "adaptive_time"
    ].update(
        {
            "dt_max_s": 0.02,
            "max_gap_field_change_fraction": 0.02,
        }
    )
    return cfg


def test_sparse_x_mesh_refines_only_near_spacer_features():
    cfg = _small_cfg()
    x_nodes, _, dx = build_temporal_2d_x_mesh(
        cfg,
        "aligned",
        "fishing_line",
    )
    centers = 0.5 * (
        x_nodes[:-1] + x_nodes[1:]
    )
    center = (
        0.5
        * cfg["geometry"]["domain_mm"]
        * 1e-3
    )
    near = np.abs(centers - center) < 0.4e-3
    far = np.abs(centers - center) > 1.5e-3
    # Configured spacings are upper bounds: each critical interval is divided
    # evenly, so its cells may be slightly smaller than the requested target.
    assert dx[near].max() <= 0.050001e-3
    assert 0.9e-3 <= dx[far].max() <= 1.000001e-3


def test_shape_specific_mesh_override_keeps_disk_normal_and_refines_line():
    cfg = _small_cfg()
    cfg["temporal2d"]["mesh_by_shape"] = {
        "fishing_line": {
            "x_fine_dx_mm": 0.01,
            "x_medium_dx_mm": 0.05,
            "x_coarse_dx_mm": 0.5,
            "x_fine_halfwidth_mm": 0.5,
            "x_medium_halfwidth_mm": 2.0,
            "z_gap_dz_mm": 0.01,
            "z_glass_dz_mm": 0.025,
        }
    }
    disk_x, _, disk_dx = build_temporal_2d_x_mesh(cfg, "aligned", "disk")
    line_x, _, line_dx = build_temporal_2d_x_mesh(
        cfg, "aligned", "fishing_line"
    )
    disk_z, _, disk_dz = build_temporal_2d_z_mesh(cfg, "disk")
    line_z, _, line_dz = build_temporal_2d_z_mesh(cfg, "fishing_line")

    assert np.isclose(disk_dx.min(), 0.025e-3)
    assert line_dx.min() <= 0.010001e-3
    assert np.isclose(disk_dz.min(), 0.025e-3)
    assert line_dz.min() <= 0.010001e-3
    assert len(line_x) > len(disk_x)
    assert len(line_z) > len(disk_z)


def test_z_mesh_contains_full_stack_and_interfaces():
    cfg = _small_cfg()
    z_nodes, _, _ = build_temporal_2d_z_mesh(cfg)
    total = (
        4 * 0.35 + 3 * 0.25
    ) * 1e-3
    assert np.isclose(z_nodes[0], 0.0)
    assert np.isclose(z_nodes[-1], total)

    expected_interfaces_mm = [
        0.35,
        0.60,
        0.95,
        1.20,
        1.55,
        1.80,
    ]
    for z_mm in expected_interfaces_mm:
        assert np.min(
            np.abs(
                z_nodes - z_mm * 1e-3
            )
        ) < 1e-12


def test_fishing_line_is_true_2d_material_region():
    cfg = _small_cfg()
    x_nodes, _, _ = build_temporal_2d_x_mesh(
        cfg,
        "aligned",
        "fishing_line",
    )
    z_nodes, _, _ = build_temporal_2d_z_mesh(cfg)
    model = RPC2DNodalTemporal(
        x_nodes,
        z_nodes,
        "aligned",
        "fishing_line",
        2.1e8,
        0.0,
        cfg,
    )
    assert np.any(
        model.region_elem == REGION_SPACER
    )
    assert np.any(
        model.region_elem == REGION_GAS
    )
    V = model.initial_state()
    Ex, _, _ = model.field_elements(V)
    assert (
        np.max(
            np.abs(
                Ex[model.gas_elem]
            )
        )
        > 0.0
    )


def test_multiple_fishing_lines_are_meshed_and_block_both_supports():
    cfg = load_config("software/tests/fixtures/configs/validation/electromechanical/test_electromechanical_two_lines.json")
    x_nodes, _, _ = build_temporal_2d_x_mesh(cfg, "aligned", "fishing_line")
    z_nodes, _, _ = build_temporal_2d_z_mesh(cfg)
    model = RPC2DNodalTemporal(
        x_nodes,
        z_nodes,
        "aligned",
        "fishing_line",
        2.1e8,
        1.0e4,
        cfg,
    )
    assert np.allclose(model.spacer_centers_by_gap[0], [0.005, 0.015])
    for center_m in (0.005, 0.015):
        column = int(np.argmin(np.abs(model.x - center_m)))
        assert model.blocked_columns[0, column]
    middle = int(np.argmin(np.abs(model.x - 0.010)))
    assert not model.blocked_columns[0, middle]
    assert np.count_nonzero(model.region_elem == REGION_SPACER) > 0



def test_canonical_source_is_flux_times_q_dep():
    cfg = _small_cfg()
    cfg["rate_loading"]["deposited_charge_model"] = "constant"
    flux = 4321.0
    x_nodes, _, _ = build_temporal_2d_x_mesh(
        cfg,
        "aligned",
        "disk",
    )
    z_nodes, _, _ = build_temporal_2d_z_mesh(cfg)
    model = RPC2DNodalTemporal(
        x_nodes,
        z_nodes,
        "aligned",
        "disk",
        2.1e8,
        flux,
        cfg,
    )
    V = model.initial_state()
    _, jmap = model.source_vector(V)
    active = ~model.blocked_columns
    q_from_source = np.abs(jmap[active]) / flux
    assert np.allclose(q_from_source, q_from_source[0])
    assert np.all(jmap[model.blocked_columns] == 0.0)

def test_gas_and_spacer_bulk_conductivity_are_assigned():
    cfg = _small_cfg()
    cfg["electrical"]["sigma_gas_S_m"] = 2.5e-17
    cfg["electrical"]["sigma_spacer_S_m"] = 7.5e-16
    x_nodes, _, _ = build_temporal_2d_x_mesh(
        cfg,
        "aligned",
        "fishing_line",
    )
    z_nodes, _, _ = build_temporal_2d_z_mesh(cfg)
    model = RPC2DNodalTemporal(
        x_nodes,
        z_nodes,
        "aligned",
        "fishing_line",
        2.1e8,
        0.0,
        cfg,
    )
    assert np.all(
        model.sigma_elem[model.gas_elem] == 2.5e-17
    )
    assert np.all(
        model.sigma_elem[model.spacer_elem] == 7.5e-16
    )


def test_zero_bulk_leakage_recovers_stationary_capacitive_limit():
    cfg = _small_cfg()
    cfg["electrical"]["sigma_gas_S_m"] = 0.0
    cfg["electrical"]["sigma_spacer_S_m"] = 0.0
    x_nodes, _, _ = build_temporal_2d_x_mesh(
        cfg,
        "aligned",
        "fishing_line",
    )
    z_nodes, _, _ = build_temporal_2d_z_mesh(cfg)
    model = RPC2DNodalTemporal(
        x_nodes,
        z_nodes,
        "aligned",
        "fishing_line",
        1.0e30,
        0.0,
        cfg,
    )
    V0 = model.initial_state()
    V1 = model.implicit_step(
        V0,
        1e-3,
    )
    assert np.allclose(
        V1,
        V0,
        rtol=1e-8,
        atol=1e-6,
    )


def test_finite_bulk_leakage_relaxes_zero_avalanche_capacitive_state():
    cfg = _small_cfg()
    cfg["electrical"]["sigma_gas_S_m"] = 1.0e-6
    cfg["electrical"]["sigma_spacer_S_m"] = 2.0e-6
    x_nodes, _, _ = build_temporal_2d_x_mesh(
        cfg,
        "aligned",
        "fishing_line",
    )
    z_nodes, _, _ = build_temporal_2d_z_mesh(cfg)
    model = RPC2DNodalTemporal(
        x_nodes,
        z_nodes,
        "aligned",
        "fishing_line",
        2.1e8,
        0.0,
        cfg,
    )
    V0 = model.initial_state()
    V1 = model.implicit_step(V0, 1.0)
    assert np.max(np.abs(V1 - V0)) > 1e-3


def test_short_temporal_run_uses_same_full_2d_model():
    cfg = _small_cfg()
    result = run_case(
        cfg,
        "lowR_hi",
        "aligned",
        "fishing_line",
        end_time_s=0.02,
        checkpoints=[0.02],
    )
    assert result.model.N > 0
    assert len(result.history) >= 2
    assert np.all(
        np.isfinite(result.V)
    )
    assert (
        result.history.iloc[-1][
            "time_s"
        ]
        == 0.02
    )


def test_arbitrary_operating_point_uses_requested_rate_and_resistivity():
    cfg = _small_cfg()
    result = run_operating_point(
        cfg,
        point_id="custom-point",
        label="custom operating point",
        rho_ohm_cm=4.2e10,
        rate_hz_cm2=37.0,
        layout="staggered",
        shape="disk",
        end_time_s=0.01,
        checkpoints=[0.01],
    )
    assert result.case == "custom-point"
    assert result.label == "custom operating point"
    assert result.layout == "staggered"
    assert np.isclose(result.model.rho, 4.2e8)
    assert np.isclose(result.model.flux_Hz_cm2, 37.0)
    assert np.all(np.isfinite(result.V))
    assert result.history.iloc[-1]["time_s"] == 0.01


def test_minitrasgo_two_gap_geometry_runs_with_same_solver():
    cfg = load_config("legacy/configs/studies/minitrasgo/minitrasgo_rpc.json")
    result = run_operating_point(
        cfg,
        point_id="minitrasgo-smoke",
        label="miniTRASGO smoke",
        rho_ohm_cm=1.3e12,
        rate_hz_cm2=0.013,
        layout="aligned",
        shape="fishing_line",
        end_time_s=0.002,
        checkpoints=[0.002],
    )
    assert result.model.n_gaps == 2
    assert result.model.n_plates == 3
    assert result.model.V_HV == 12000
    assert np.isclose(result.model.gap, 1.0e-3)
    assert np.isclose(result.model.glass_t, 2.0e-3)
    assert np.isclose(result.model.fishing_line_diameter, 1.0e-3)
    assert np.all(np.isfinite(result.V))
