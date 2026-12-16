"""Table support is a runtime contract, distinct from physical validation."""
from copy import deepcopy
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.rate_loading import ChargeClosureDomainWarning
from mrpc_sim.stage1_run.step_1_deposition.charge_closures import evaluate_charge_closure


def config(mode):
    return {
        "geometry": {"gap_mm": 0.2},
        "electrical": {"voltage_per_gap_V": 3600.0},
        "environment": {"internal_pressure_mbar": 1013.0},
        "rate_loading": {
            "deposited_charge_model": "lippmann_riegler_qEg_lut",
            "tabulated_qEg_lut": {"out_of_support": mode},
        },
    }


@pytest.mark.parametrize("coordinate", ["gap", "pressure", "field"])
def test_tabulated_support_warning_and_strict_rejection(coordinate):
    cfg = config("allow")
    field = np.array([0.0])
    if coordinate == "gap":
        cfg["geometry"]["gap_mm"] = 0.5
    elif coordinate == "pressure":
        cfg["environment"]["internal_pressure_mbar"] = 1200.0
    else:
        field = np.array([1.8e9])
    allowed = evaluate_charge_closure(field, cfg)
    warned = deepcopy(cfg)
    warned["rate_loading"]["tabulated_qEg_lut"]["out_of_support"] = "warn"
    with pytest.warns(ChargeClosureDomainWarning, match=coordinate):
        result = evaluate_charge_closure(field, warned)
    np.testing.assert_array_equal(result[0], allowed[0])
    np.testing.assert_array_equal(result[1], allowed[1])
    cfg["rate_loading"]["tabulated_qEg_lut"]["out_of_support"] = "error"
    with pytest.raises(ValueError, match=coordinate):
        evaluate_charge_closure(field, cfg)


def test_low_field_turnoff_is_valid_under_strict_support_policy():
    q, dq = evaluate_charge_closure(np.array([0.0]), config("error"))
    assert q[0] == 0.0
