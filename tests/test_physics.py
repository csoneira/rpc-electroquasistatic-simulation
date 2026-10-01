from copy import deepcopy

import numpy as np

from mrpc_sim.config import load_config
from mrpc_sim.physics import (
    avalanche_charge_per_gap_C,
    deposited_charge_derivative_C_per_V_m,
    deposited_charge_per_event_C,
    current_response,
    reference_deposited_charge_C,
)


def _cfg():
    return deepcopy(load_config("configs/default.json"))


def _e0(cfg):
    return (
        float(cfg["electrical"]["voltage_per_gap_V"])
        / (float(cfg["geometry"]["gap_mm"]) * 1e-3)
    )


def test_reference_deposited_charge_positive():
    cfg = _cfg()
    assert reference_deposited_charge_C(cfg) > 0.0
    assert avalanche_charge_per_gap_C(cfg) > 0.0


def test_default_logistic_q_at_nominal_equals_reference_q():
    cfg = _cfg()
    e0 = _e0(cfg)
    q = deposited_charge_per_event_C(np.array([e0]), e0, cfg)[0]
    assert np.isclose(q, reference_deposited_charge_C(cfg))


def test_default_q_closure_reproduces_historical_sigmoid_loading():
    cfg = _cfg()
    e0 = _e0(cfg)
    fields = np.array([0.5, 0.75, 0.9, 1.0, 1.2]) * e0
    q_new = deposited_charge_per_event_C(fields, e0, cfg)
    q_old_equivalent = (
        reference_deposited_charge_C(cfg)
        * current_response(fields / e0, cfg)
    )
    assert np.allclose(q_new, q_old_equivalent)


def test_constant_q_model_is_field_independent_and_has_zero_derivative():
    cfg = _cfg()
    cfg["deposited_charge"]["model"] = "constant"
    e0 = _e0(cfg)
    fields = np.array([0.2, 0.7, 1.0, 1.4]) * e0
    q = deposited_charge_per_event_C(fields, e0, cfg)
    dq = deposited_charge_derivative_C_per_V_m(fields, e0, cfg)
    assert np.allclose(q, reference_deposited_charge_C(cfg))
    assert np.allclose(dq, 0.0)


def test_fixed_reference_charge_can_replace_toy_avalanche_scale():
    cfg = _cfg()
    cfg["deposited_charge"]["model"] = "constant"
    cfg["deposited_charge"]["reference_q_source"] = "fixed_pC"
    cfg["deposited_charge"]["reference_q_pC"] = 2.5
    e0 = _e0(cfg)
    q = deposited_charge_per_event_C(np.array([e0]), e0, cfg)[0]
    assert np.isclose(q, 2.5e-12)


def test_empirical_q_table_is_interpolated_in_E_over_E0():
    cfg = _cfg()
    cfg["deposited_charge"]["model"] = "empirical_table"
    cfg["deposited_charge"]["empirical_table"] = {
        "E_over_E0": [0.5, 1.0, 1.5],
        "q_pC": [0.5, 3.0, 4.0],
    }
    e0 = _e0(cfg)
    q = deposited_charge_per_event_C(
        np.array([0.75 * e0, 1.25 * e0]), e0, cfg
    )
    assert np.allclose(q / 1e-12, [1.75, 3.5])
