import numpy as np

from mrpc_sim.stage1_run.step_1_deposition.rate_loading import (
    deposited_charge_and_derivative_C,
    register_deposited_charge_model,
)


def test_custom_deposited_charge_model_registration_with_numeric_derivative():
    def quadratic_charge(ratio, cfg):
        del cfg
        ratio = np.asarray(ratio, dtype=float)
        return 2.0e-12 * ratio**2

    register_deposited_charge_model("test_quadratic_dynamic", quadratic_charge)
    cfg = {"rate_loading": {"deposited_charge_model": "test_quadratic_dynamic"}}
    ratio = np.asarray([0.5, 1.0, 1.5])
    q, dq = deposited_charge_and_derivative_C(ratio, cfg)

    assert np.allclose(q, 2.0e-12 * ratio**2)
    assert np.allclose(dq, 4.0e-12 * ratio, rtol=2e-5, atol=1e-20)
