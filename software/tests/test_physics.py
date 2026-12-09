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
    ratio = np.array([0.8, 1.0, 1.1])
    q = deposited_charge_per_event_C(ratio, cfg)
    j = current_density_A_cm2(flux, ratio, cfg)
    assert np.allclose(j, flux * q)


def test_constant_charge_model_has_no_field_dependence():
    cfg = deepcopy(load_shared_default_config())
    cfg["rate_loading"]["deposited_charge_model"] = "constant"
    ratio = np.array([0.1, 0.7, 1.0, 1.5])
    q = deposited_charge_per_event_C(ratio, cfg)
    assert np.allclose(q, q[0])


def test_tabulated_charge_model_interpolates_empirical_q_values():
    cfg = deepcopy(load_shared_default_config())
    cfg["rate_loading"]["deposited_charge_model"] = "tabulated"
    cfg["rate_loading"]["tabulated"] = {
        "E_over_E0": [0.5, 1.0, 1.5],
        "q_pC": [1.0, 3.0, 5.0],
    }
    q = deposited_charge_per_event_C(np.array([0.75, 1.25]), cfg)
    assert np.allclose(q / 1e-12, [2.0, 4.0])


def test_alice_250um_empirical_charge_is_tabulated_in_absolute_field():
    cfg = deepcopy(load_config("software/tests/fixtures/configs/validation/physics/test_physics_charge_models.json"))
    cfg["rate_loading"]["deposited_charge_model"] = "alice_250um_empirical"

    # At 2.4 kV across one 0.25 mm gap, E0 = 96 kV/cm.
    cfg["electrical"]["voltage_per_gap_V"] = 2400
    q_96 = deposited_charge_per_event_C(np.array([1.0]), cfg)[0]

    # The same absolute 96 kV/cm field at a 2.8 kV nominal point has E/E0 = 96/112.
    cfg["electrical"]["voltage_per_gap_V"] = 2800
    q_same_absolute_field = deposited_charge_per_event_C(
        np.array([96.0 / 112.0]),
        cfg,
    )[0]

    assert np.isclose(q_96 / 1e-12, 0.19819410680415672)
    assert np.isclose(q_same_absolute_field, q_96)


def test_alice_250um_empirical_derivative_is_with_respect_to_field_ratio():
    cfg = deepcopy(load_config("software/tests/fixtures/configs/validation/physics/test_physics_charge_models.json"))
    cfg["rate_loading"]["deposited_charge_model"] = "alice_250um_empirical"
    cfg["electrical"]["voltage_per_gap_V"] = 2400

    # 98 kV/cm lies halfway between the 96 and 100 kV/cm table entries.
    ratio = np.array([98.0 / 96.0])
    q, dq_dratio = deposited_charge_and_derivative_C(ratio, cfg)
    q96 = 0.19819410680415672
    q100 = 0.21475703256484904
    expected_q_pC = 0.5 * (q96 + q100)
    expected_dq_dratio_pC = (q100 - q96) / 4.0 * 96.0

    assert np.isclose(q[0] / 1e-12, expected_q_pC)
    assert np.isclose(dq_dratio[0] / 1e-12, expected_dq_dratio_pC)


def test_alice_250um_empirical_uses_shared_field_endpoint_rules():
    cfg = deepcopy(load_config("software/tests/fixtures/configs/validation/physics/test_physics_charge_models.json"))
    cfg["rate_loading"]["deposited_charge_model"] = "alice_250um_empirical"
    cfg["electrical"]["voltage_per_gap_V"] = 2400

    from mrpc_sim.stage1_run.step_1_deposition.rate_loading import ChargeClosureDomainWarning
    with pytest.warns(ChargeClosureDomainWarning, match="112 kV/cm"):
        q, dq = deposited_charge_and_derivative_C(np.array([0.5, 1.5]), cfg)
    assert np.allclose(q / 1e-12, [0.0, 0.5030107124729517])
    assert np.allclose(dq, 0.0)


def test_tabulated_charge_models_preserve_multidimensional_field_shape():
    cfg = deepcopy(load_config("software/tests/fixtures/configs/validation/physics/test_physics_charge_models.json"))
    cfg["rate_loading"]["deposited_charge_model"] = "alice_250um_empirical"
    cfg["electrical"]["voltage_per_gap_V"] = 2400
    ratio = np.array([[92.0 / 96.0, 1.0], [104.0 / 96.0, 112.0 / 96.0]])
    q, dq = deposited_charge_and_derivative_C(ratio, cfg)
    assert q.shape == ratio.shape
    assert dq.shape == ratio.shape
    assert np.allclose(
        q / 1e-12,
        [
            [0.1731894317847888, 0.19819410680415672],
            [0.2855421686746987, 0.5030107124729517],
        ],
    )
