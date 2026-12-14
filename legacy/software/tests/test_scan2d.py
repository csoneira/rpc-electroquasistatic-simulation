from copy import deepcopy
import subprocess
import sys

import pytest

from mrpc_sim.shared.config import load_config, load_shared_default_config
from mrpc_sim.proposal.expansion import (
    config_for_point,
    expand_scan,
    load_scan_catalog,
    resolve_base_config,
)


CATALOG_PATH = "legacy/configs/parameter_scans.json"


def test_reference_scan_catalog_has_expected_point_counts():
    catalog = load_scan_catalog(CATALOG_PATH)
    expected = {
        "test_physics_fast": 1,
        "test_physics_charge_models": 12,
        "test_electromechanical_two_lines": 1,
        "electromechanical_250um_distance_scan": 12,
        "timing_rpc_flux_saturation": 15,
        "test_physics_complete": 4,
        "rate_test": 28,
        "disk_diameter_high_rate": 14,
        "width_test_fixed_hv": 32,
        "width_test_fixed_reduced_field": 32,
        "minitrasgo_rpc": 2,
        "minitrasgo_hv_scan": 10,
        "minitrasgo_noise_scan": 22,
        "hv_scan": 10,
    }
    assert set(catalog["scans"]) == set(expected)
    for label, count in expected.items():
        _, points = expand_scan(catalog, label)
        assert len(points) == count
        assert points[0]["point_id"] == "p0001"
        assert points[-1]["point_id"] == f"p{count:04d}"


def test_rate_scan_sweeps_only_declared_axes():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(catalog, "rate_test")
    assert set(definition["axes"]) == {"rate_Hz_cm2", "rho_ohm_cm", "layout"}
    assert {point["parameters"]["spacer_shape"] for point in points} == {"disk"}
    assert {point["parameters"]["gap_mm"] for point in points} == {0.25}
    assert {point["parameters"]["glass_thickness_mm"] for point in points} == {0.35}
    assert {point["parameters"]["voltage_per_gap_V"] for point in points} == {3000}
    assert {point["parameters"]["layout"] for point in points} == {
        "aligned",
        "staggered",
    }


def test_high_rate_disk_diameter_scan_maps_physical_diameter():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(catalog, "disk_diameter_high_rate")
    _, base = resolve_base_config(CATALOG_PATH, definition)
    assert definition["end_time_s"] == 300
    assert len(points) == 14
    assert {
        point["parameters"]["disk_spacer_diameter_mm"] for point in points
    } == {0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0}
    assert {point["parameters"]["layout"] for point in points} == {
        "aligned",
        "staggered",
    }
    assert {point["parameters"]["rate_Hz_cm2"] for point in points} == {
        10000
    }
    assert {point["parameters"]["spacer_shape"] for point in points} == {
        "disk"
    }
    smallest = config_for_point(base, points[0]["parameters"])
    assert smallest["geometry"]["spacer_width_mm"] == 0.25


def test_disk_diameter_aliases_cannot_be_used_together():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition = catalog["scans"]["disk_diameter_high_rate"]
    definition["fixed"]["spacer_width_mm"] = 2.0
    with pytest.raises(ValueError, match="are aliases"):
        expand_scan(catalog, "disk_diameter_high_rate")


def test_disk_diameter_coordinate_requires_disk_shape():
    catalog = load_scan_catalog(CATALOG_PATH)
    catalog["scans"]["disk_diameter_high_rate"]["fixed"][
        "spacer_shape"
    ] = "fishing_line"
    with pytest.raises(ValueError, match="valid only"):
        expand_scan(catalog, "disk_diameter_high_rate")


def test_point_configuration_is_independent_and_maps_geometry_and_hv():
    base = load_shared_default_config()
    original = deepcopy(base)
    point = config_for_point(
        base,
        {
            "gap_mm": 0.5,
            "glass_thickness_mm": 0.7,
            "voltage_per_gap_V": 2250,
        },
    )
    assert point["geometry"]["gap_mm"] == 0.5
    assert point["geometry"]["glass_thickness_mm"] == 0.7
    assert point["electrical"]["voltage_per_gap_V"] == 2250
    assert base == original


def test_fixed_field_width_scan_couples_gap_and_voltage():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(
        catalog, "width_test_fixed_reduced_field"
    )
    assert set(definition["coupled_axes"]) == {
        "gap_mm",
        "voltage_per_gap_V",
    }
    assert len(points) == 32
    fields = {
        point["parameters"]["voltage_per_gap_V"]
        / point["parameters"]["gap_mm"]
        / 100.0
        for point in points
    }
    assert fields == {120.0}
    assert {
        (
            point["parameters"]["gap_mm"],
            point["parameters"]["voltage_per_gap_V"],
        )
        for point in points
    } == {
        (0.25, 3000),
        (0.5, 6000),
        (0.75, 9000),
        (1.0, 12000),
    }


def test_unknown_scan_label_is_rejected_with_available_labels():
    catalog = load_scan_catalog(CATALOG_PATH)
    with pytest.raises(ValueError, match="Available scans"):
        expand_scan(catalog, "not_a_scan")


def test_coupled_axes_must_have_equal_lengths():
    catalog = load_scan_catalog(CATALOG_PATH)
    catalog["scans"]["width_test_fixed_reduced_field"]["coupled_axes"][
        "voltage_per_gap_V"
    ].pop()
    with pytest.raises(ValueError, match="different lengths"):
        expand_scan(catalog, "width_test_fixed_reduced_field")


def test_minitrasgo_case_resolves_two_gap_geometry_and_12kv_total():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(catalog, "minitrasgo_rpc")
    _, cfg = resolve_base_config(CATALOG_PATH, definition)
    assert cfg["geometry"]["n_gaps"] == 2
    assert cfg["geometry"]["gap_mm"] == 1.0
    assert cfg["geometry"]["glass_thickness_mm"] == 2.0
    assert len(cfg["geometry"]["stagger_offsets_mm"]) == 2
    assert cfg["electrical"]["voltage_per_gap_V"] == 6000
    assert cfg["geometry"]["n_gaps"] * cfg["electrical"][
        "voltage_per_gap_V"
    ] == 12000
    assert cfg["temporal2d"]["fishing_line_diameter_mm"] == 1.0
    assert {point["parameters"]["layout"] for point in points} == {
        "aligned",
        "staggered",
    }


def test_minitrasgo_hv_scan_covers_requested_total_voltage_range():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(catalog, "minitrasgo_hv_scan")
    assert len(points) == 10
    assert {
        point["parameters"]["voltage_per_gap_V"] * 2 / 1000
        for point in points
    } == {6.0, 9.0, 12.0, 13.2, 14.4}
    assert {point["parameters"]["layout"] for point in points} == {
        "aligned",
        "staggered",
    }
    assert definition["analysis"]["near_spacer_margin_mm"] == 1.0


def test_minitrasgo_noise_scan_adds_dark_rate_to_cosmic_baseline():
    catalog = load_scan_catalog(CATALOG_PATH)
    _, points = expand_scan(catalog, "minitrasgo_noise_scan")
    assert len(points) == 22
    assert {
        point["parameters"]["noise_rate_Hz_cm2"] for point in points
    } == {index / 10 for index in range(11)}
    for point in points:
        parameters = point["parameters"]
        assert parameters["rate_Hz_cm2"] == pytest.approx(
            parameters["baseline_rate_Hz_cm2"]
            + parameters["noise_rate_Hz_cm2"]
        )


def test_fast_physics_regression_uses_small_one_gap_model():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(catalog, "test_physics_fast")
    _, cfg = resolve_base_config(CATALOG_PATH, definition)
    assert definition["display_name"] == "TEST PHYSICS FAST"
    assert definition["end_time_s"] == 300
    assert len(points) == 1
    assert cfg["geometry"]["n_gaps"] == 1
    assert cfg["geometry"]["domain_mm"] == 20.0
    assert cfg["geometry"]["gap_mm"] == 1.0
    assert cfg["geometry"]["glass_thickness_mm"] == 2.0
    assert cfg["electrical"]["voltage_per_gap_V"] == 6000
    assert cfg["temporal2d"]["fishing_line_diameter_mm"] == 1.0
    assert points[0]["parameters"]["layout"] == "aligned"
    assert points[0]["parameters"]["rho_ohm_cm"] == 2.1e10
    assert points[0]["parameters"]["rate_Hz_cm2"] == 10000


def test_charge_model_scan_covers_alice_250um_hv_range_and_supported_closures():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(catalog, "test_physics_charge_models")
    _, base_cfg = resolve_base_config(CATALOG_PATH, definition)
    assert definition["display_name"] == "TEST PHYSICS CHARGE MODELS"
    assert definition["end_time_s"] == 300
    assert len(points) == 12
    assert base_cfg["geometry"]["n_gaps"] == 1
    assert base_cfg["geometry"]["gap_mm"] == 0.25
    assert base_cfg["geometry"]["glass_thickness_mm"] == 0.35
    assert base_cfg["temporal2d"]["fishing_line_diameter_mm"] == 0.25
    assert {
        point["parameters"]["deposited_charge_model"] for point in points
    } == {"constant", "alice_250um_empirical"}
    assert {
        point["parameters"]["voltage_per_gap_V"] for point in points
    } == {2300, 2400, 2500, 2600, 2700, 2800}
    assert {
        point["parameters"]["voltage_per_gap_V"]
        / point["parameters"]["gap_mm"]
        / 100.0
        for point in points
    } == {92.0, 96.0, 100.0, 104.0, 108.0, 112.0}
    combinations = {
        (
            point["parameters"]["deposited_charge_model"],
            point["parameters"]["voltage_per_gap_V"],
        )
        for point in points
    }
    assert len(combinations) == 12
    resolved = [config_for_point(base_cfg, point["parameters"]) for point in points]
    assert {
        cfg["rate_loading"]["deposited_charge_model"] for cfg in resolved
    } == {"constant", "alice_250um_empirical"}


def test_unregistered_charge_model_scan_is_rejected():
    catalog = load_scan_catalog(CATALOG_PATH)
    catalog["scans"]["test_physics_charge_models"]["axes"][
        "deposited_charge_model"
    ].append("future_unregistered_model")
    with pytest.raises(ValueError, match="registered model"):
        expand_scan(catalog, "test_physics_charge_models")


def test_electromechanical_case_has_two_lines_and_fast_operating_point():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(
        catalog, "test_electromechanical_two_lines"
    )
    _, cfg = resolve_base_config(CATALOG_PATH, definition)
    assert definition["end_time_s"] == 300
    assert len(points) == 1
    assert cfg["geometry"]["n_gaps"] == 1
    assert cfg["geometry"]["spacer_center_offsets_mm_by_gap"] == [[-5.0, 5.0]]
    assert cfg["electrical"]["sigma_gas_S_m"] == 0.0
    assert cfg["electrical"]["sigma_spacer_S_m"] == 0.0
    assert cfg["mechanics"]["enabled"] is True
    assert cfg["mechanics"]["load_model"] == "maxwell_normal"
    parameters = points[0]["parameters"]
    assert parameters["rate_Hz_cm2"] == 10000
    assert parameters["rho_ohm_cm"] == 2.1e10
    assert parameters["layout"] == "aligned"


def test_250um_electromechanical_scan_maps_distance_to_symmetric_supports():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(
        catalog, "electromechanical_250um_distance_scan"
    )
    _, base = resolve_base_config(CATALOG_PATH, definition)
    assert len(points) == 12
    assert {point["parameters"]["gap_mm"] for point in points} == {0.25}
    assert {
        point["parameters"]["glass_thickness_mm"] for point in points
    } == {0.25}
    assert {point["parameters"]["voltage_per_gap_V"] for point in points} == {
        2500
    }
    assert {
        point["parameters"]["voltage_per_gap_V"]
        / point["parameters"]["gap_mm"]
        / 100.0
        for point in points
    } == {100.0}
    last = config_for_point(base, points[-1]["parameters"])
    assert last["geometry"]["spacer_center_offsets_mm_by_gap"] == [
        [-9.0, 9.0]
    ]
    assert last["temporal2d"]["fishing_line_diameter_mm"] == 0.25
    assert last["mechanics"]["pressure_regularization_sigma_mm"] == 0.0625


def test_spacer_distance_rejects_overlapping_or_out_of_domain_supports():
    base = load_config("software/tests/fixtures/configs/validation/electromechanical/test_electromechanical_250um_scan.json")
    common = {"spacer_shape": "fishing_line"}
    with pytest.raises(ValueError, match="exceed the spacer diameter"):
        config_for_point(base, {**common, "spacer_distance_mm": 0.25})
    with pytest.raises(ValueError, match="fit completely"):
        config_for_point(base, {**common, "spacer_distance_mm": 19.9})


def test_timing_rpc_flux_saturation_scan_holds_geometry_and_field_fixed():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(catalog, "timing_rpc_flux_saturation")
    _, base = resolve_base_config(CATALOG_PATH, definition)
    assert len(points) == 15
    assert points[0]["parameters"]["rate_Hz_cm2"] == 100
    assert points[-1]["parameters"]["rate_Hz_cm2"] == 1_000_000_000
    assert {point["parameters"]["spacer_distance_mm"] for point in points} == {
        10
    }
    assert {
        point["parameters"]["voltage_per_gap_V"]
        / point["parameters"]["gap_mm"]
        / 100.0
        for point in points
    } == {100.0}
    cfg = config_for_point(base, points[0]["parameters"])
    assert cfg["geometry"]["spacer_center_offsets_mm_by_gap"] == [[-5.0, 5.0]]


def test_complete_physics_regression_covers_original_four_corners():
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(catalog, "test_physics_complete")
    assert definition["display_name"] == "TEST PHYSICS COMPLETE"
    assert definition["end_time_s"] == 50000
    assert len(points) == 4
    assert {point["parameters"]["layout"] for point in points} == {"staggered"}
    assert {point["parameters"]["spacer_shape"] for point in points} == {
        "fishing_line"
    }
    assert {point["parameters"]["rate_Hz_cm2"] for point in points} == {
        0.013,
        10000,
    }
    assert {point["parameters"]["rho_ohm_cm"] for point in points} == {
        2.1e10,
        1.3e12,
    }


def test_confirmation_flag_prints_both_variable_sets_and_aborts(tmp_path):
    completed = subprocess.run(
        [
            sys.executable,
            "legacy/free_scripts/run_parameter_scan_2d.py",
            "minitrasgo_rpc",
            "--out-root",
            str(tmp_path),
            "--limit",
            "1",
            "--ask-for-confirm",
        ],
        input="n\n",
        text=True,
        capture_output=True,
        check=True,
    )
    assert "PHYSICAL PHASE SPACE" in completed.stdout
    assert "RUNTIME / NUMERICAL SETUP" in completed.stdout
    assert "actual x nodes per point" in completed.stdout
    assert "Proceed? [Y/n]" in completed.stdout
    assert "Simulation aborted" in completed.stdout
    assert not (tmp_path / "minitrasgo_rpc").exists()


def test_short_scan_generates_complete_point_figure_suite(tmp_path):
    subprocess.run(
        [
            sys.executable,
            "legacy/free_scripts/run_parameter_scan_2d.py",
            "minitrasgo_rpc",
            "--out-root",
            str(tmp_path),
            "--limit",
            "1",
            "--end-time-s",
            "0.002",
        ],
        text=True,
        capture_output=True,
        check=True,
    )
    figures = tmp_path / "minitrasgo_rpc" / "figures"
    expected = {
        "p0001_representative_gap_field.png",
        "p0001_full_stack_field.png",
        "p0001_spacer_region_full_stack_equal_aspect.png",
        "p0001_glass_current_full_stack.png",
        "p0001_glass_current_spacer_zoom.png",
        "p0001_field_profiles_by_gap.png",
        "p0001_time_diagnostics.png",
    }
    assert {path.name for path in (figures / "points").glob("*.png")} == expected
    assert (figures / "INDEX.md").is_file()
    summary = (tmp_path / "minitrasgo_rpc" / "data" / "scan_summary.csv").read_text()
    assert "far_field_E_p50_kVcm" in summary
    assert "near_spacer_E_p99_kVcm" in summary
    assert "near_spacer_relative_rms_pct" in summary


def test_charge_model_scan_generates_q_vs_e_comparison(tmp_path):
    subprocess.run(
        [
            sys.executable,
            "legacy/free_scripts/run_parameter_scan_2d.py",
            "test_physics_charge_models",
            "--out-root",
            str(tmp_path),
            "--limit",
            "3",
            "--end-time-s",
            "0.002",
        ],
        text=True,
        capture_output=True,
        check=True,
    )
    root = tmp_path / "test_physics_charge_models"
    assert (
        root / "figures" / "deposited_charge_models_q_vs_E.png"
    ).is_file()
    points = (root / "data" / "scan_points.csv").read_text()
    assert "constant" in points
    assert "normalized_logistic" not in points
    assert "alice_250um_empirical" in points
    assert "2300" in points
    index = (root / "figures" / "INDEX.md").read_text()
    assert "deposited_charge_models_q_vs_E.png" in index
    assert "deposited_charge_models_nominal_vs_hv.png" in index
