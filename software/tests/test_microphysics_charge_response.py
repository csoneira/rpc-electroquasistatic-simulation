"""Physical charge response does not use a nominal operating field."""
from copy import deepcopy

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.charge_closures import (
    ChargeClosureRegistryError, evaluate_charge_closure, load_charge_closure_registry,
)
from mrpc_sim.stage1_run.step_1_deposition.rate_loading import CHARGE_MODELS, deposited_charge_and_derivative_C
from mrpc_sim.stage1_run.step_1_deposition.step_02_optional_charge_response import evaluate_charge_response


def test_normalized_charge_model_is_removed():
    assert "tabulated" not in CHARGE_MODELS
    assert "tabulated" not in load_charge_closure_registry()
    cfg = {"rate_loading": {"deposited_charge_model": "tabulated"}}
    with pytest.raises(ChargeClosureRegistryError):
        evaluate_charge_closure([1e7], cfg)
    with pytest.raises(ValueError, match="unknown deposited-charge model"):
        deposited_charge_and_derivative_C([1e7], cfg)


@pytest.mark.parametrize("name,gap,field", [
    ("alice_250um_empirical", .25, 9.8e6),
    ("lippmann_riegler_qEg_lut", .2, 1.8e7),
    ("abbrescia_2024_alice_std_anchor", .25, 1e7),
])
def test_absolute_tables_require_no_nominal_voltage(name, gap, field):
    cfg = {"geometry": {"gap_mm": gap},
           "environment": {"internal_pressure_mbar": 1013.},
           "rate_loading": {"deposited_charge_model": name}}
    x = np.array([[field, field]])
    a = evaluate_charge_response(E_abs_V_m=x, cfg=cfg)
    for nominal in (0., 1000., 5000.):
        b = deepcopy(cfg)
        b["electrical"] = {"voltage_per_gap_V": nominal}
        other = evaluate_charge_response(E_abs_V_m=x, cfg=b)
        np.testing.assert_array_equal(other.charge_C_per_event, a.charge_C_per_event)
        np.testing.assert_array_equal(other.dcharge_dfield_C_m_V, a.dcharge_dfield_C_m_V)
    assert np.all(a.charge_C_per_event >= 0.)
    assert np.all(np.isfinite(a.dcharge_dfield_C_m_V))


def test_physical_table_zero_charge_knot_keeps_derivative():
    cfg = {"rate_loading": {"deposited_charge_model": "tabulated_absolute_field",
            "tabulated_absolute_field": {"E_abs_V_m": [0., 5e6, 1e7], "q_pC": [0., 0., 2.]}}}
    r = evaluate_charge_response(E_abs_V_m=[[0., 5e6, 7.5e6]], cfg=cfg)
    np.testing.assert_allclose(r.charge_C_per_event, [[0., 0., 1e-12]], atol=0., rtol=1e-14)
    np.testing.assert_allclose(r.dcharge_dfield_C_m_V, [[0., 4e-19, 4e-19]], atol=0., rtol=1e-14)
    for a in (r.charge_C_per_event, r.dcharge_dfield_C_m_V):
        with pytest.raises(ValueError):
            a.setflags(write=True)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("polarity", [-1., 0., 1.])
def test_actual_deposition_and_jacobian_independent_of_nominal_voltage(dimension, polarity):
    """Same trial potential, source law and operation, different nominal HV."""
    from test_planar_eqs_verification import planar_spec
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model

    spec_a = planar_spec(dimension, 2, active=True)
    spec_b = planar_spec(dimension, 2, active=True)
    spec_b.cfg["electrical"]["voltage_per_gap_V"] *= 2.
    a, b = build_model(spec_a), build_model(spec_b)
    assert b.E0 == 2.*a.E0
    a.apply_operations(hv_scale=1., flux_scale=.25)
    b.apply_operations(hv_scale=.5, flux_scale=.25)
    np.testing.assert_array_equal(a.fixed_idx, b.fixed_idx)
    np.testing.assert_array_equal(a.fixed_V, b.fixed_V)
    trial = polarity*np.linspace(-100., 100., a.N)
    trial[a.fixed_idx] = a.fixed_V

    def evaluate(model):
        field = model.gap_effective_fields(trial)
        np.testing.assert_array_equal(np.sign(field), np.full_like(field, polarity))
        dep = model.deposition_result(trial)
        np.testing.assert_allclose(dep.dcharge_dfield_C_m_V,
                                   np.full_like(field, 30e-12/6e6),
                                   rtol=1e-14, atol=0.)
        jac = model.deposition_residual_jacobian(dep).toarray()
        assert np.any(jac != 0.)
        if polarity == 0.:
            assert not np.any(dep.current_A)
        else:
            assert np.any(dep.current_A)
        np.testing.assert_allclose(model.deposition_current_A(trial), dep.current_A,
                                   rtol=1e-13, atol=1e-24)
        if dimension == "3D":
            terms = model._local_deposition_terms(trial)
            np.testing.assert_allclose(model._local_source_jacobian(terms[2]).toarray(),
                                       jac, rtol=1e-13, atol=1e-25)
        return dep, jac

    da, ja = evaluate(a)
    db, jb = evaluate(b)
    for name in ("current_A", "charge_C_per_event", "dcharge_dfield_C_m_V",
                 "dcurrent_density_dfield_A_cm2_m_V", "field_sign"):
        np.testing.assert_array_equal(getattr(da, name), getattr(db, name))
    np.testing.assert_array_equal(da.dcurrent_dfield_A_m_V_per_source.toarray(),
                                  db.dcurrent_dfield_A_m_V_per_source.toarray())
    np.testing.assert_array_equal(ja, jb)
