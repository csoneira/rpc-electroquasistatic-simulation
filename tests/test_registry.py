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
