from __future__ import annotations

from pathlib import Path

import numpy as np

from mrpc_sim.shared.config import load_config
from mrpc_sim.stage0_setup.rpc_world import build_rpc_world_setup
from mrpc_sim.proposal.expansion import expand_scan, load_scan_catalog, resolve_base_config

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "legacy/configs/studies/marq_tof_tracker_2026/marq_tof_tracker_2026.json"
CATALOG = ROOT / "legacy/configs/marq_tof_tracker_2026_scans.json"


def test_marq_config_matches_published_stack_and_planar_rate_study():
    cfg = load_config(CONFIG)
    g = cfg["geometry"]
    e = cfg["electrical"]

    assert g["n_gaps"] == 5
    assert np.isclose(g["gap_mm"], 0.26)
    assert np.isclose(g["glass_thickness_mm"], 0.4)
    assert np.isclose(g["domain_mm"], 500.0)
    assert np.isclose(g["spacer_width_mm"], 0.0)
    assert np.isclose(e["voltage_per_gap_V"] * g["n_gaps"], 13000.0)

    setup = build_rpc_world_setup(
        cfg,
        layout="aligned",
        spacer_shape="disk",
        rho_ohm_m=1.3e10,
    )
    assert len(setup.detector.metadata["gap_bounds_z_m"]) == 5
    assert not any(region.role == "spacer" for region in setup.world.regions)
    assert len(setup.world.surfaces) == 2
    top = max(
        setup.world.surfaces,
        key=lambda surface: surface.boundary_condition["value_V"],
    )
    assert np.isclose(top.boundary_condition["value_V"], 13000.0)


def test_marq_rate_catalog_expands_expected_sensitivity_grid():
    catalog = load_scan_catalog(CATALOG)
    definition, points = expand_scan(catalog, "marq_tof_tracker_2026_rate")
    _, base_cfg = resolve_base_config(CATALOG, definition)

    assert len(points) == 32
    assert sorted({p["parameters"]["rate_Hz_cm2"] for p in points}) == [
        0.013,
        10.0,
        30.0,
        100.0,
        300.0,
        1000.0,
        3000.0,
        10000.0,
    ]
    assert sorted({p["parameters"]["rho_ohm_cm"] for p in points}) == [
        3e11,
        6e11,
        1.3e12,
        3e12,
    ]
    assert base_cfg["rate_loading"]["deposited_charge_model"] == "lippmann_riegler_qEg_lut"
