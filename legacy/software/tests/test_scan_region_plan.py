from __future__ import annotations

from pathlib import Path

from mrpc_sim.proposal.plan import build_proposal_plan

ROOT = Path(__file__).resolve().parents[2]


def test_scan_catalog_builds_region_with_separate_numerical_policy():
    plan = build_proposal_plan(
        ROOT / "legacy" / "configs" / "parameter_scans.json",
        "rate_test",
    )

    # 7 rates x 2 resistivities x 2 layouts.
    assert len(plan.region.points) == 28
    assert len(plan.physical_coordinates_by_point) == 28
    assert plan.stop_policy.end_time_s == 50000.0

    first = plan.region.points[0]
    coordinates = plan.physical_coordinates_by_point[first.point_id]
    assert first.rate_hz_cm2 == float(coordinates["rate_Hz_cm2"])
    assert first.rho_ohm_cm == float(coordinates["rho_ohm_cm"])
    assert first.layout == coordinates["layout"]
    assert first.spacer_shape == coordinates["spacer_shape"]

    # Numerical controls are explicitly outside the physical-coordinate map.
    assert "mesh" not in coordinates
    assert "adaptive_time" not in coordinates
    assert plan.numerical_policy.coupling["mode"] == "implicit_newton"
    assert plan.numerical_policy.mesh
    assert plan.numerical_policy.time_integration
    assert plan.numerical_policy.solver


def test_scan_region_points_have_unique_ids_and_independent_configs():
    plan = build_proposal_plan(
        ROOT / "legacy" / "configs" / "parameter_scans.json",
        "test_physics_charge_models",
    )
    ids = [point.point_id for point in plan.region.points]
    assert len(ids) == len(set(ids)) == 12

    first, second = plan.region.points[:2]
    original_second_voltage = second.cfg["electrical"]["voltage_per_gap_V"]
    first.cfg["electrical"]["voltage_per_gap_V"] = -123.0
    assert second.cfg["electrical"]["voltage_per_gap_V"] == original_second_voltage
