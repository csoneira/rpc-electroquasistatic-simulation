from copy import deepcopy

import numpy as np
import pytest

from mrpc_sim.shared.config import load_config, load_shared_default_config
from mrpc_sim.shared.physics import current_response, toy_avalanche_reference_charge_C
from mrpc_sim.stage1_run.step_1_deposition.rate_loading import (
    current_density_A_cm2,
    deposited_charge_and_derivative_C,
    deposited_charge_per_event_C,
)


def test_current_response_nominal_is_unity():
    # Retained for the exploratory efficiency model and legacy comparison.
    cfg = load_shared_default_config()
    assert np.isclose(current_response(np.array([1.0]), cfg)[0], 1.0)


def test_avalanche_charge_positive():
    cfg = load_shared_default_config()
    assert toy_avalanche_reference_charge_C(cfg) > 0


def test_rate_loading_is_explicitly_flux_times_deposited_charge():
    cfg = load_shared_default_config()
    flux = 1234.5
    field = np.array([8e6, 1e7, 1.1e7])
    q = deposited_charge_per_event_C(field, cfg)
    j = current_density_A_cm2(flux, field, cfg)
    assert np.allclose(j, flux * q)


def test_constant_charge_model_has_no_field_dependence():
    cfg = deepcopy(load_shared_default_config())
    cfg["rate_loading"]["deposited_charge_model"] = "constant"
    field = np.array([1e6, 7e6, 1e7, 1.5e7])
    q = deposited_charge_per_event_C(field, cfg)
    assert np.allclose(q, q[0])


def test_tabulated_charge_model_interpolates_empirical_q_values():
    cfg = deepcopy(load_shared_default_config())
    cfg["rate_loading"]["deposited_charge_model"] = "tabulated_absolute_field"
    cfg["rate_loading"]["tabulated_absolute_field"] = {
        "E_abs_V_m": [0.5, 1.0, 1.5],
        "q_pC": [1.0, 3.0, 5.0],
    }
    q = deposited_charge_per_event_C(np.array([0.75, 1.25]), cfg)
    assert np.allclose(q / 1e-12, [2.0, 4.0])


def test_alice_250um_empirical_charge_is_tabulated_in_absolute_field():
    cfg = deepcopy(load_config("software/tests/fixtures/configs/validation/physics/test_physics_charge_models.json"))
    cfg["rate_loading"]["deposited_charge_model"] = "alice_250um_empirical"

    # 96 kV/cm actual field, independent of the configured voltage.
    cfg["electrical"]["voltage_per_gap_V"] = 2400
    q_96 = deposited_charge_per_event_C(np.array([9.6e6]), cfg)[0]

    # The same actual field at a different nominal operating point.
    cfg["electrical"]["voltage_per_gap_V"] = 2800
    q_same_absolute_field = deposited_charge_per_event_C(
        np.array([9.6e6]),
        cfg,
    )[0]

    assert np.isclose(q_96 / 1e-12, 0.19819410680415672)
    assert np.isclose(q_same_absolute_field, q_96)


def test_alice_250um_empirical_derivative_is_with_respect_to_physical_field():
    cfg = deepcopy(load_config("software/tests/fixtures/configs/validation/physics/test_physics_charge_models.json"))
    cfg["rate_loading"]["deposited_charge_model"] = "alice_250um_empirical"
    cfg["electrical"]["voltage_per_gap_V"] = 2400

    # 98 kV/cm lies halfway between the 96 and 100 kV/cm table entries.
    field = np.array([9.8e6])
    q, dq_dfield = deposited_charge_and_derivative_C(field, cfg)
    q96 = 0.19819410680415672
    q100 = 0.21475703256484904
    expected_q_pC = 0.5 * (q96 + q100)
    expected_dq_dfield_pC = (q100 - q96) / 4e5

    assert np.isclose(q[0] / 1e-12, expected_q_pC)
    np.testing.assert_allclose(dq_dfield[0] / 1e-12, expected_dq_dfield_pC, rtol=1e-12, atol=0.)


def test_alice_250um_empirical_uses_shared_field_endpoint_rules():
    cfg = deepcopy(load_config("software/tests/fixtures/configs/validation/physics/test_physics_charge_models.json"))
    cfg["rate_loading"]["deposited_charge_model"] = "alice_250um_empirical"
    cfg["electrical"]["voltage_per_gap_V"] = 2400

    from mrpc_sim.stage1_run.step_1_deposition.rate_loading import ChargeClosureDomainWarning
    with pytest.warns(ChargeClosureDomainWarning, match="112 kV/cm"):
        q, dq = deposited_charge_and_derivative_C(np.array([4.8e6, 1.44e7]), cfg)
    assert np.allclose(q / 1e-12, [0.0, 0.5030107124729517])
    assert np.allclose(dq, 0.0)


def test_tabulated_charge_models_preserve_multidimensional_field_shape():
    cfg = deepcopy(load_config("software/tests/fixtures/configs/validation/physics/test_physics_charge_models.json"))
    cfg["rate_loading"]["deposited_charge_model"] = "alice_250um_empirical"
    cfg["electrical"]["voltage_per_gap_V"] = 2400
    field = np.array([[9.2e6, 9.6e6], [1.04e7, 1.12e7]])
    q, dq = deposited_charge_and_derivative_C(field, cfg)
    assert q.shape == field.shape
    assert dq.shape == field.shape
    assert np.allclose(
        q / 1e-12,
        [
            [0.1731894317847888, 0.19819410680415672],
            [0.2855421686746987, 0.5030107124729517],
        ],
    )
