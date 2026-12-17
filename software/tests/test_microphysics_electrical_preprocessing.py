"""Independent numerical preprocessing and actual 2D/3D split-state checks."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_input import MicrophysicsInputAdapter
from mrpc_sim.stage1_run.step_1_deposition.step_01_optional_electric_field import (
    evaluate_gap_electric_field,
)
from mrpc_sim.stage1_run.step_1_deposition.step_01_optional_source_activity import (
    evaluate_source_activity,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver
from test_planar_eqs_verification import planar_model, planar_spec
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model


def _field(**overrides):
    args = dict(gap_voltage_drop_V=[[2., -4., 0.], [6., -8., 10.]],
                gap_length_m=[.5, 2.],
                lateral_xy_m=[[0., 0.], [1., 0.], [2., 0.]])
    return evaluate_gap_electric_field(**{**args, **overrides})


def test_signed_fields_per_gap_length_and_owned_outputs():
    result = _field()
    np.testing.assert_array_equal(result.E_eff_V_m, [[4., -8., 0.], [3., -4., 5.]])
    np.testing.assert_array_equal(result.E_abs_V_m, [[4., 8., 0.], [3., 4., 5.]])
    np.testing.assert_array_equal(result.field_sign, [[1., -1., 0.], [1., -1., 1.]])
    for value in (result.E_eff_V_m, result.E_abs_V_m, result.field_sign, result.lateral_xy_m):
        with pytest.raises(ValueError):
            value.setflags(write=True)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_real_split_state_field_and_masks(dimension):
    model = planar_model(dimension, 2, active=True)
    model.apply_operations(hv_scale=.5, flux_scale=.25)
    native = model.initial_split_state()
    bound = MicrophysicsInputAdapter(model).capture(
        native, time_s=.001, state_id="trial", state_kind="trial")
    g = bound.gap_geometry
    result = evaluate_gap_electric_field(
        gap_voltage_drop_V=bound.gap_voltage_drop_V, gap_length_m=g.gap_length_m,
        lateral_xy_m=g.lateral_xy_m)
    expected = SplitEQSSolver(model).fields(native).reshape(result.E_eff_V_m.shape)
    np.testing.assert_array_equal(result.E_eff_V_m, expected)
    np.testing.assert_array_equal(result.E_abs_V_m, np.abs(expected))
    masks = evaluate_source_activity(E_eff_V_m=result.E_eff_V_m,
        flux_Hz_m2=bound.state.flux_Hz_m2, patch_area_m2=g.patch_area_m2,
        blocked=g.blocked)
    np.testing.assert_array_equal(masks.current_required, (~g.blocked)&(g.patch_area_m2>0))
    np.testing.assert_array_equal(masks.jacobian_required, masks.current_required)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_same_actual_trial_field_independent_of_nominal_operating_point(dimension):
    # Two configured HV scales, identical instantaneous prescribed values
    # and identical trial potentials. No claim about converged physics.
    spec_a = planar_spec(dimension, 2, active=True)
    spec_b = planar_spec(dimension, 2, active=True)
    spec_b.cfg["electrical"]["voltage_per_gap_V"] *= 2.
    a, b = build_model(spec_a), build_model(spec_b)
    assert b.E0 == 2.*a.E0
    a.apply_operations(hv_scale=1., flux_scale=.25)
    b.apply_operations(hv_scale=.5, flux_scale=.25)
    np.testing.assert_array_equal(a.fixed_idx, b.fixed_idx)
    np.testing.assert_array_equal(a.fixed_V, b.fixed_V)
    trial = np.linspace(-100., 100., a.N)
    trial[a.fixed_idx] = a.fixed_V
    results = []
    for model in (a, b):
        bound = MicrophysicsInputAdapter(model).capture(
            trial, time_s=.001, state_id="trial", state_kind="trial")
        g = bound.gap_geometry
        results.append(evaluate_gap_electric_field(
            gap_voltage_drop_V=bound.gap_voltage_drop_V,
            gap_length_m=g.gap_length_m, lateral_xy_m=g.lateral_xy_m))
    assert np.any(results[0].E_abs_V_m > 0)
    for name in ("E_eff_V_m", "E_abs_V_m", "field_sign", "lateral_xy_m"):
        np.testing.assert_array_equal(getattr(results[0], name), getattr(results[1], name))


@pytest.mark.parametrize("override", [
    {"gap_voltage_drop_V": [1., 2.]},
    {"gap_voltage_drop_V": [[True, False, True], [False, True, False]]},
    {"gap_length_m": 0.},
    {"gap_length_m": [1., 2., 3.]},
    {"gap_length_m": -1.},
    {"gap_length_m": np.nan},
    {"lateral_xy_m": [[0., 0.]]},
])
def test_bad_field_inputs_rejected(override):
    with pytest.raises(DepositionError):
        _field(**override)


def test_division_before_float64_rounding():
    # The split-state adapter supplies extended-precision voltage differences.
    if np.finfo(np.longdouble).max <= np.finfo(float).max:
        pytest.skip("platform has no extended exponent range")
    dv = np.longdouble(np.finfo(float).max)*2
    result = evaluate_gap_electric_field(
        gap_voltage_drop_V=np.array([[dv]], dtype=np.longdouble),
        gap_length_m=4., lateral_xy_m=[[0., 0.]])
    assert result.E_eff_V_m[0, 0] == np.finfo(float).max/2


def _activity(**overrides):
    args = dict(E_eff_V_m=[[0., 1., -1., 1., 1., -1.]],
                flux_Hz_m2=[1., 1., 1., 0., 1., 1.],
                patch_area_m2=[[1., 1., 1., 1., 0., .25]],
                blocked=[[False, False, True, False, False, False]])
    return evaluate_source_activity(**{**args, **overrides})


def test_source_masks_separate_physical_flux_and_zero_field_work():
    m = _activity()
    np.testing.assert_array_equal(m.physical_support, [[True, True, False, True, False, True]])
    np.testing.assert_array_equal(m.irradiated_support, [[True, True, False, False, False, True]])
    np.testing.assert_array_equal(m.current_required, m.irradiated_support)
    np.testing.assert_array_equal(m.jacobian_required, m.irradiated_support)
    n = _activity(zero_field_current_is_zero=True)
    np.testing.assert_array_equal(n.current_required, [[False, True, False, False, False, True]])
    np.testing.assert_array_equal(n.jacobian_required, m.jacobian_required)
    with pytest.raises(ValueError):
        n.current_required.setflags(write=True)


def test_independent_jacobian_guarantee_and_zero_uniform_flux():
    m = _activity(zero_field_jacobian_is_zero=True)
    assert m.current_required[0, 0] and not m.jacobian_required[0, 0]
    z = _activity(flux_Hz_m2=0.)
    assert np.any(z.physical_support)
    assert not np.any(z.current_required) and not np.any(z.jacobian_required)


@pytest.mark.parametrize("override", [
    {"flux_Hz_m2": -1.},
    {"flux_Hz_m2": [[1., 1., 1., 1., 1., 1.]]},
    {"patch_area_m2": [[1., 1., -1., 1., 1., 1.]]},
    {"blocked": [[0, 0, 1, 0, 0, 0]]},
    {"zero_field_jacobian_is_zero": 1},
])
def test_bad_activity_inputs_rejected(override):
    with pytest.raises(DepositionError):
        _activity(**override)
