from dataclasses import replace

import numpy as np

from mrpc_sim_legacy.stationary_townsend_feedback import (
    StationaryTownsendFeedbackParameters,
    compare_stationary_metal_and_pestov,
    critical_field_kV_cm,
    gamma_for_criticality_at_field,
    reproduction_number,
)
from mrpc_sim_legacy.registry.registry import ProjectRegistry


def test_nominal_gamma_predicts_critical_field_from_q_lut():
    p = StationaryTownsendFeedbackParameters(gamma_eff=1.0e-5)
    Ecrit = critical_field_kV_cm(p)
    assert np.isclose(Ecrit, 115.44875443556077, atol=1.0e-9)
    assert np.isclose(reproduction_number(Ecrit, p), 1.0, atol=1.0e-10)
    assert reproduction_number(p.nominal_field_kV_cm, p) > 1.0


def test_metal_has_no_finite_stationary_branch_but_pestov_does():
    p = StationaryTownsendFeedbackParameters(gamma_eff=1.0e-5)
    result = compare_stationary_metal_and_pestov(p)

    assert result["metal_state"] == "supercritical_no_finite_nonzero_stationary_branch"
    assert not result["metal_zero_activity_stable"]
    assert not result["metal_finite_nonzero_stationary_branch"]

    assert result["pestov_state"] == "finite_self_regulated_R_equals_1_branch"
    assert result["pestov_positive_branch"]
    assert np.isclose(result["pestov_stationary_field_kV_cm"], 115.44875443556077, atol=1e-9)
    assert np.isclose(result["pestov_stationary_gap_current_A"], 4.551245564439228e-9, rtol=1e-10)
    assert np.isclose(result["pestov_stationary_activity_Hz_cm2"], 2.840635642698247e7, rtol=1e-10)


def test_gamma_threshold_separates_subcritical_and_supercritical_metal():
    p = StationaryTownsendFeedbackParameters()
    gamma_threshold = gamma_for_criticality_at_field(p.nominal_field_kV_cm, p)
    assert np.isclose(gamma_threshold, 5.4519863812910415e-6, rtol=1e-10)

    low = replace(p, gamma_eff=3.0e-6)
    high = replace(p, gamma_eff=1.0e-5)
    assert compare_stationary_metal_and_pestov(low)["metal_zero_activity_stable"]
    assert not compare_stationary_metal_and_pestov(high)["metal_zero_activity_stable"]


def test_stationary_townsend_case_registry_is_resolvable():
    registry = ProjectRegistry()
    points = registry.expand_case("stationary_townsend_feedback_comparison")
    assert [point["detector_id"] for point in points] == [
        "parallel_plate_chamber_metal",
        "pestov_counter_resistive",
    ]
