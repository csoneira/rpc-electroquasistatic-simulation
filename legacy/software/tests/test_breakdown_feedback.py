import numpy as np

from mrpc_sim_legacy.breakdown_feedback import (
    BreakdownFeedbackParameters,
    simulate_breakdown_feedback,
    summarize_breakdown_feedback,
)
from mrpc_sim_legacy.registry.registry import ProjectRegistry


def test_resistive_feedback_quenches_while_metallic_limit_stays_in_discharge():
    p = BreakdownFeedbackParameters(samples=401)
    data = simulate_breakdown_feedback(p)
    summary = summarize_breakdown_feedback(data, p)

    assert np.isclose(data["metal_gap_field_kV_cm"], p.nominal_field_kV_cm).all()
    assert summary["metal_I_at_end_A"] > 0.75 * p.discharge_current_ceiling_A

    assert summary["pestov_peak_gap_current_A"] > 1e-3
    assert summary["pestov_min_E_kV_cm"] < p.feedback_threshold_kV_cm
    assert summary["pestov_I_at_end_A"] < 1e-12

    assert summary["pestov_max_supply_current_A"] < 1e-6
    assert summary["pestov_peak_gap_current_A"] > 1e4 * summary["pestov_max_supply_current_A"]


def test_pestov_recharge_time_is_bulk_resistive_rc_scale():
    p = BreakdownFeedbackParameters()
    expected = (
        (p.resistive_rho_ohm_cm / 100.0)
        * p.resistive_plate_thickness_m
        / p.patch_area_m2
        * p.gap_capacitance_F
    )
    assert np.isclose(p.recharge_time_constant_s, expected)


def test_breakdown_registry_family_is_resolvable():
    registry = ProjectRegistry()
    points = registry.expand_case("parallel_plate_breakdown_comparison")
    assert [point["detector_id"] for point in points] == [
        "parallel_plate_chamber_metal",
        "pestov_counter_resistive",
    ]
    assert registry.material("pestov_glass_demo")["rho_ohm_cm"] == 1e9
