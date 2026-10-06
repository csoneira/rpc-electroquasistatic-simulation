import numpy as np

from mrpc_sim.lippmann_riegler_lut import (
    charge_pC,
    family_tail_slopes,
    fitted_gap_field_scaling_alpha,
    source_curves,
)


def test_native_source_points_are_recovered_exactly():
    curves = source_curves(1013.0)
    for gap, (E, q) in curves.items():
        got = charge_pC(E, gap, 1013.0)
        assert np.allclose(got, q, rtol=1e-12, atol=0.0)


def test_low_field_extrapolation_decreases_charge_without_hard_zero():
    E, q = source_curves(1013.0)[0.3]
    below = float(charge_pC(E[0] - 5.0, 0.3, 1013.0))
    assert 0.0 < below < q[0]


def test_native_gap_family_never_crosses_over_extended_field_range():
    field = np.linspace(0.0, 250.0, 5001)
    q01 = charge_pC(field, 0.1, 1013.0)
    q02 = charge_pC(field, 0.2, 1013.0)
    q03 = charge_pC(field, 0.3, 1013.0)
    assert np.all(q01 < q02)
    assert np.all(q02 < q03)


def test_shared_tail_slopes_are_positive():
    low, high = family_tail_slopes(1013.0)
    assert low > 0.0
    assert high > 0.0


def test_gap_interpolation_and_extrapolation_are_positive_and_finite():
    for gap in [0.05, 0.15, 0.25, 0.5, 1.0, 2.0]:
        value = float(charge_pC(50.0, gap, 1013.0))
        assert np.isfinite(value)
        assert value > 0.0


def test_fitted_gap_scaling_exponent_is_reasonable():
    alpha = fitted_gap_field_scaling_alpha(1013.0)
    assert 0.2 < alpha < 0.5
