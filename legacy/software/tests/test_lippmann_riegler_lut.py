import numpy as np

from mrpc_analysis.specific.lippmann_riegler_dc.lippmann_riegler_lut import (
    DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
    charge_pC,
    family_tail_slopes,
    fitted_gap_field_scaling_alpha,
    low_field_support_edge_kV_cm,
    source_curves,
)


def test_native_source_points_are_recovered_exactly():
    curves = source_curves(1013.0)
    for gap, (E, q) in curves.items():
        got = charge_pC(E, gap, 1013.0)
        assert np.allclose(got, q, rtol=1e-12, atol=0.0)


def test_low_field_turnoff_is_smooth_finite_width_not_hard_step():
    gap = 0.3
    edge = low_field_support_edge_kV_cm(gap, 1013.0)
    width = DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM

    at_edge = float(charge_pC(edge, gap, 1013.0))
    base_at_edge = float(
        charge_pC(edge, gap, 1013.0, low_field_turnoff_width_kV_cm=None)
    )
    midway = float(charge_pC(edge - 0.5 * width, gap, 1013.0))
    base_midway = float(
        charge_pC(
            edge - 0.5 * width,
            gap,
            1013.0,
            low_field_turnoff_width_kV_cm=None,
        )
    )
    at_off = float(charge_pC(edge - width, gap, 1013.0))
    below_off = float(charge_pC(edge - 1.5 * width, gap, 1013.0))

    assert np.isclose(at_edge, base_at_edge, rtol=1e-14, atol=0.0)
    assert 0.0 < midway < base_midway
    assert at_off == 0.0
    assert below_off == 0.0


def test_native_gap_family_never_crosses_over_extended_field_range():
    field = np.linspace(0.0, 250.0, 5001)
    q01 = charge_pC(field, 0.1, 1013.0)
    q02 = charge_pC(field, 0.2, 1013.0)
    q03 = charge_pC(field, 0.3, 1013.0)
    # Equality is allowed in the common avalanche-off region.
    assert np.all(q01 <= q02)
    assert np.all(q02 <= q03)


def test_shared_tail_slopes_are_positive():
    low, high = family_tail_slopes(1013.0)
    assert low > 0.0
    assert high > 0.0


def test_gap_interpolation_and_extrapolation_are_nonnegative_and_finite():
    for gap in [0.05, 0.15, 0.25, 0.5, 1.0, 2.0]:
        values = charge_pC(np.array([20.0, 50.0, 100.0]), gap, 1013.0)
        assert np.all(np.isfinite(values))
        assert np.all(values >= 0.0)
        assert float(charge_pC(150.0, gap, 1013.0)) > 0.0


def test_low_field_support_edge_matches_native_first_fields():
    curves = source_curves(1013.0)
    for gap, (E, _) in curves.items():
        assert np.isclose(
            low_field_support_edge_kV_cm(gap, 1013.0),
            E[0],
            rtol=1e-14,
            atol=0.0,
        )
    # The 2 mm edge is extrapolated and deliberately only order-of-magnitude constrained.
    assert 40.0 < low_field_support_edge_kV_cm(2.0, 1013.0) < 70.0


def test_turnoff_can_be_disabled_for_diagnostics():
    gap = 2.0
    edge = low_field_support_edge_kV_cm(gap, 1013.0)
    off = edge - DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM - 5.0
    gated = float(charge_pC(off, gap, 1013.0))
    ungated = float(
        charge_pC(off, gap, 1013.0, low_field_turnoff_width_kV_cm=None)
    )
    assert gated == 0.0
    assert ungated > 0.0


def test_fitted_gap_scaling_exponent_is_reasonable():
    alpha = fitted_gap_field_scaling_alpha(1013.0)
    assert 0.2 < alpha < 0.5
