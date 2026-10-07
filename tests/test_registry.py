from pathlib import Path

import pytest

from mrpc_sim.registry import ProjectRegistry, RegistryError


def test_registry_resolves_riegler_detector_materials():
    reg = ProjectRegistry()
    det = reg.detector("riegler_expanded")
    assert det["geometry"]["domain_width_mm"] == 100.0
    assert det["resolved_materials"]["glass"]["rho_ohm_cm"] == pytest.approx(1.0e12)
    assert det["resolved_materials"]["spacer"]["sigma_S_m"] == pytest.approx(1.0e-16)


def test_case_expansion_preserves_case_as_phase_space_definition():
    reg = ProjectRegistry()
    points = reg.expand_case("riegler_exact_vs_expanded_validation")
    assert len(points) == 12
    assert {p["detector_id"] for p in points} == {"riegler_exact", "riegler_expanded"}
    assert {p["parameters"]["HV_kV"] for p in points} == {3.0}
    assert {p["parameters"]["rate_Hz_cm2"] for p in points} == {
        100.0, 200.0, 300.0, 400.0, 500.0, 600.0
    }


def test_every_registered_case_has_explicit_environment_metadata():
    reg = ProjectRegistry()
    for case_id, case in reg.cases.items():
        assert "environment" in case, case_id
        environment = case["environment"]
        assert "gas_mixture" in environment, case_id
        assert "internal_pressure_mbar" in environment, case_id
        assert "external_pressure_mbar" in environment, case_id
        assert "temperature_K" in environment, case_id
        assert "sealed" in environment, case_id


def test_riegler_case_keeps_target_and_source_environments_distinct():
    reg = ProjectRegistry()
    point = reg.expand_case("riegler_fig3b_validation")[0]

    environment = point["environment"]
    mixture = environment["gas_mixture"]
    fractions = {c["species"]: c["fraction"] for c in mixture["components"]}
    assert fractions == {
        "C2F4H2": pytest.approx(0.85),
        "i-C4H10": pytest.approx(0.05),
        "SF6": pytest.approx(0.10),
    }
    assert environment["internal_pressure_mbar"] == pytest.approx(1013.0)
    assert environment["external_pressure_mbar"] == pytest.approx(1013.0)
    assert environment["temperature_K"] == pytest.approx(296.15)
    assert environment["derived"]["pressure_difference_mbar"] == pytest.approx(0.0)

    expected_number_density = 1013.0 * 100.0 / (1.380649e-23 * 296.15)
    assert environment["derived"]["ideal_gas_number_density_m3"] == pytest.approx(
        expected_number_density
    )

    source = point["source_model"]
    reference = source["reference_environment"]
    assert reference["pressure_mbar"] == pytest.approx(970.0)
    assert reference["temperature_K"] == pytest.approx(296.15)
    assert source["derived"]["reference_field_from_target_field_scale"] == pytest.approx(
        970.0 / 1013.0
    )


def test_environment_axes_are_part_of_case_cartesian_product():
    reg = ProjectRegistry()
    case = reg.cases["canonical_irradiation_rates"]
    case["environment"].update(
        {
            "internal_pressure_mbar": 1000.0,
            "external_pressure_mbar": 1000.0,
            "temperature_K": 293.15,
        }
    )
    case["environment_axes"] = {
        "internal_pressure_mbar": [970.0, 1013.0],
        "temperature_K": [293.15, 303.15],
    }

    points = reg.expand_case("canonical_irradiation_rates")
    assert len(points) == 5 * 2 * 2
    assert {p["environment"]["internal_pressure_mbar"] for p in points} == {
        970.0,
        1013.0,
    }
    assert {p["environment"]["temperature_K"] for p in points} == {
        293.15,
        303.15,
    }
    assert all(
        p["environment"]["derived"]["ideal_gas_number_density_m3"] > 0.0
        for p in points
    )


def test_riegler_source_rejects_wrong_gas_mixture_for_quantitative_use():
    reg = ProjectRegistry()
    case = reg.cases["riegler_fig3b_validation"]
    case["environment"]["gas_mixture"] = {
        "status": "specified",
        "basis": "volume_fraction",
        "components": [
            {"species": "C2F4H2", "fraction": 0.90},
            {"species": "i-C4H10", "fraction": 0.05},
            {"species": "SF6", "fraction": 0.05},
        ],
    }
    with pytest.raises(RegistryError, match="outside the declared source-model"):
        reg.expand_case("riegler_fig3b_validation")


def test_minitrasgo_legacy_bridge_matches_existing_config():
    reg = ProjectRegistry()
    cfg = reg.materialize_detector_config("minitrasgo_rpc")
    assert cfg["geometry"]["n_gaps"] == 2
    assert cfg["geometry"]["gap_mm"] == pytest.approx(1.0)
    assert cfg["geometry"]["glass_thickness_mm"] == pytest.approx(2.0)
    assert cfg["electrical"]["voltage_per_gap_V"] == pytest.approx(6000.0)
    assert cfg["temporal2d"]["spacer_shapes"] == ["fishing_line"]


def test_fishing_line_detector_bridge_overrides_only_spacer_shape():
    reg = ProjectRegistry()
    disk = reg.materialize_detector_config("reference_mrpc_3gap_staggered_disk")
    line = reg.materialize_detector_config("reference_mrpc_3gap_staggered_fishing_line")
    assert disk["geometry"] == line["geometry"]
    assert line["temporal2d"]["spacer_shapes"] == ["fishing_line"]
    assert line["transient2d"]["spacer_shapes"] == ["fishing_line"]


def test_incomplete_detector_is_visible_but_not_runnable():
    reg = ProjectRegistry()
    det = reg.detector("dfh_rpc", require_complete=False)
    assert det["status"] == "incomplete"
    with pytest.raises(RegistryError, match="incomplete"):
        reg.detector("dfh_rpc")


def test_material_family_resolves_members():
    reg = ProjectRegistry()
    family = reg.material("reference_glass_scan_family")
    assert set(family["resolved_members"]) == {
        "reference_glass_lowR",
        "reference_glass_highR",
    }
