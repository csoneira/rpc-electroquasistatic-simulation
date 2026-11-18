from __future__ import annotations

from pathlib import Path

import numpy as np

from mrpc_sim.shared.config import load_config
from mrpc_sim.stage0_setup.geometry2d import spacer_centers_by_gap_mm
from mrpc_sim.proposal.expansion import expand_scan, load_scan_catalog

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "configs" / "marq_tof_tracker_2026_spacer_materials.json"
CATALOG = ROOT / "configs" / "marq_tof_tracker_2026_spacer_materials_scans.json"

GLASS_RHO_OHM_CM = 1.3e12
GLASS_SIGMA_S_M = 1.0 / (GLASS_RHO_OHM_CM / 100.0)


def test_spacer_material_study_inherits_fixed_marq_dot_geometry():
    cfg = load_config(CONFIG)
    geometry = cfg["geometry"]
    assert geometry["n_gaps"] == 5
    assert geometry["gap_mm"] == 0.26
    assert geometry["glass_thickness_mm"] == 0.4
    assert geometry["domain_mm"] == 200.0
    assert geometry["spacer_width_mm"] == 2.0

    expected_centers = np.arange(4.0, 197.0, 16.0)
    centers_by_gap = spacer_centers_by_gap_mm(cfg, "aligned")
    assert len(centers_by_gap) == 5
    for centers in centers_by_gap:
        assert np.allclose(centers, expected_centers)

    assert cfg["electrical"]["rho_low_ohm_cm"] == GLASS_RHO_OHM_CM
    assert cfg["electrical"]["rho_high_ohm_cm"] == GLASS_RHO_OHM_CM


def test_spacer_material_campaign_has_sixteen_points_and_eight_coupled_cases():
    catalog = load_scan_catalog(CATALOG)
    definition, points = expand_scan(
        catalog, "marq_tof_tracker_2026_spacer_materials"
    )
    assert definition["end_time_s"] == 20.0
    assert len(points) == 16

    rates = sorted({float(point["parameters"]["rate_Hz_cm2"]) for point in points})
    assert rates == [0.013, 1000.0]
    assert {float(point["parameters"]["rho_ohm_cm"]) for point in points} == {
        GLASS_RHO_OHM_CM
    }

    material_pairs = {
        (
            float(point["parameters"]["epsilon_r_spacer"]),
            float(point["parameters"]["sigma_spacer_S_m"]),
        )
        for point in points
    }
    assert len(material_pairs) == 8

    expected_pairs = {
        (3.24, 1.0e-15),
        (3.4, 6.666666666666667e-16),
        (7.0, GLASS_SIGMA_S_M / 100.0),
        (7.0, GLASS_SIGMA_S_M),
        (7.0, GLASS_SIGMA_S_M * 10.0),
        (7.0, GLASS_SIGMA_S_M * 100.0),
        (7.0, GLASS_SIGMA_S_M * 1.0e4),
        (7.0, GLASS_SIGMA_S_M * 1.0e6),
    }
    assert material_pairs == expected_pairs

    for point in points:
        parameters = point["parameters"]
        assert parameters["layout"] == "aligned"
        assert parameters["spacer_shape"] == "disk"
        assert parameters["gap_mm"] == 0.26
        assert parameters["glass_thickness_mm"] == 0.4
        assert parameters["voltage_per_gap_V"] == 2600.0
        assert parameters["deposited_charge_model"] == "lippmann_riegler_qEg_lut"


def test_material_metadata_records_sources_and_model_boundary():
    cfg = load_config(CONFIG)
    study = cfg["spacer_material_study"]
    ids = [case["id"] for case in study["material_cases"]]
    assert ids[0] == "mylar_A_23C"
    assert ids[1] == "kapton_HN_23C"
    assert "glass_matched" in ids
    assert "spark" in study["model_scope"]
    assert "surface" in study["model_scope"]
    assert len(study["source_urls"]) == 2
