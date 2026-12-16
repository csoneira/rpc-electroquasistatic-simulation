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
