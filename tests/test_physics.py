from copy import deepcopy

import numpy as np

from mrpc_sim.config import load_config
from mrpc_sim.physics import current_response, toy_avalanche_reference_charge_C
from mrpc_sim.rate_loading import (
    current_density_A_cm2,
    deposited_charge_per_event_C,
)


def test_current_response_nominal_is_unity():
    # Retained for the exploratory efficiency model and legacy comparison.
    cfg = load_config("configs/default.json")
    assert np.isclose(current_response(np.array([1.0]), cfg)[0], 1.0)


def test_avalanche_charge_positive():
    cfg = load_config("configs/default.json")
    assert toy_avalanche_reference_charge_C(cfg) > 0


def test_rate_loading_is_explicitly_flux_times_deposited_charge():
    cfg = load_config("configs/default.json")
    flux = 1234.5
    ratio = np.array([0.8, 1.0, 1.1])
    q = deposited_charge_per_event_C(ratio, cfg)
    j = current_density_A_cm2(flux, ratio, cfg)
    assert np.allclose(j, flux * q)


def test_default_charge_model_reproduces_historical_sigmoid_as_q_of_E():
    cfg = load_config("configs/default.json")
    ratio = np.array([0.7, 0.85, 1.0])
    q0 = toy_avalanche_reference_charge_C(cfg)
    q = deposited_charge_per_event_C(ratio, cfg)
    assert np.allclose(q / q0, current_response(ratio, cfg))


def test_constant_charge_model_has_no_field_dependence():
    cfg = deepcopy(load_config("configs/default.json"))
    cfg["rate_loading"]["deposited_charge_model"] = "constant"
    ratio = np.array([0.1, 0.7, 1.0, 1.5])
    q = deposited_charge_per_event_C(ratio, cfg)
    assert np.allclose(q, q[0])


def test_tabulated_charge_model_interpolates_empirical_q_values():
    cfg = deepcopy(load_config("configs/default.json"))
    cfg["rate_loading"]["deposited_charge_model"] = "tabulated"
    cfg["rate_loading"]["tabulated"] = {
        "E_over_E0": [0.5, 1.0, 1.5],
        "q_pC": [1.0, 3.0, 5.0],
    }
    q = deposited_charge_per_event_C(np.array([0.75, 1.25]), cfg)
    assert np.allclose(q / 1e-12, [2.0, 4.0])
