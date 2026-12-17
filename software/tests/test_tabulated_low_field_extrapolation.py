import numpy as np

from mrpc_sim.stage1_run.step_1_deposition.rate_loading import deposited_charge_and_derivative_C


def _cfg(low_policy=None):
    tab = {
        "E_abs_V_m": [0.6, 1.0],
        "q_pC": [0.1, 1.0],
    }
    if low_policy is not None:
        tab["low_field_extrapolation"] = low_policy
    return {
        "rate_loading": {
            "deposited_charge_model": "tabulated_absolute_field",
            "tabulated_absolute_field": tab,
        }
    }


def test_tabulated_default_low_field_policy_remains_endpoint_clamp():
    q, dq = deposited_charge_and_derivative_C(
        np.array([0.5, 0.6, 0.8]), _cfg()
    )
    assert np.isclose(q[0], 0.1e-12)
    assert np.isclose(q[1], 0.1e-12)
    assert dq[0] == 0.0


def test_tabulated_zero_low_field_policy_recovers_no_avalanche_limit():
    q, dq = deposited_charge_and_derivative_C(
        np.array([0.5, 0.6, 0.8]), _cfg("zero")
    )
    assert q[0] == 0.0
    assert dq[0] == 0.0
    assert np.isclose(q[1], 0.1e-12)
    assert q[2] > q[1]


def test_tabulated_invalid_low_field_policy_is_rejected():
    try:
        deposited_charge_and_derivative_C(np.array([0.5]), _cfg("linear"))
    except ValueError as exc:
        assert "low_field_extrapolation" in str(exc)
    else:
        raise AssertionError("invalid low-field extrapolation policy was accepted")
