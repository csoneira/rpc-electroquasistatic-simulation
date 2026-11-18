from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from mrpc_sim.shared.config import load_config
from mrpc_sim.stage0_setup.geometry2d import spacer_centers_by_gap_mm
from mrpc_sim.proposal.expansion import expand_scan, load_scan_catalog

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "configs" / "marq_tof_tracker_2026_spacer_array.json"
CATALOG = ROOT / "configs" / "marq_tof_tracker_2026_spacer_array_scans.json"


def test_marq_spacer_array_geometry_matches_committed_source_transfer():
    cfg = load_config(CONFIG)
    geometry = cfg["geometry"]
    assert geometry["n_gaps"] == 5
    assert geometry["gap_mm"] == 0.26
    assert geometry["glass_thickness_mm"] == 0.4
    assert geometry["domain_mm"] == 200.0
    assert geometry["spacer_width_mm"] == 2.0
    assert geometry["disk_profile"] == "flat"

    expected_centers = np.arange(4.0, 197.0, 16.0)
    centers_by_gap = spacer_centers_by_gap_mm(cfg, "aligned")
    assert len(centers_by_gap) == 5
    for centers in centers_by_gap:
        assert np.allclose(centers, expected_centers)

    case = cfg["spacer_array_case"]
    assert case["sheet_size_mm"] == [200.0, 200.0]
    assert case["dot_diameter_mm"] == 2.0
    assert case["dot_thickness_mm"] == 0.26
    assert case["drawing_interpretation"]["pitch_mm"] == 16.0
    assert case["drawing_interpretation"]["edge_offset_mm"] == 4.0
    assert case["drawing_interpretation"]["centers_mm"] == expected_centers.tolist()


def test_marq_spacer_array_campaign_is_compact_eight_point_scan():
    catalog = load_scan_catalog(CATALOG)
    definition, points = expand_scan(catalog, "marq_tof_tracker_2026_spacer_array_rate")
    assert definition["end_time_s"] == 20.0
    assert len(points) == 8

    rates = sorted({float(point["parameters"]["rate_Hz_cm2"]) for point in points})
    rhos = sorted({float(point["parameters"]["rho_ohm_cm"]) for point in points})
    assert rates == [0.013, 300.0, 1000.0, 3000.0]
    assert rhos == [1.3e12, 3.0e12]

    for point in points:
        parameters = point["parameters"]
        assert parameters["layout"] == "aligned"
        assert parameters["spacer_shape"] == "disk"
        assert parameters["gap_mm"] == 0.26
        assert parameters["glass_thickness_mm"] == 0.4
        assert parameters["voltage_per_gap_V"] == 2600.0
        assert parameters["deposited_charge_model"] == "lippmann_riegler_qEg_lut"


def test_spacer_array_config_records_dimensionality_caveat():
    with CONFIG.open(encoding="utf-8") as handle:
        raw = json.load(handle)
    note = raw["spacer_array_case"]["model_dimensionality_note"]
    assert "x-z" in note
    assert "extruded" in note
    assert "full 3D detector-average" in note
