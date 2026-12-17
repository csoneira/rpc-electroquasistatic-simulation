import numpy as np

from mrpc_sim.stage1_run.step_1_deposition.rate_loading import (
    deposited_charge_and_derivative_C,
    register_deposited_charge_model,
)


def test_custom_deposited_charge_model_registfieldn_with_numeric_derivative():
    def quadratic_charge(field, cfg):
        del cfg
        field = np.asarray(field, dtype=float)
        return 2.0e-12 * field**2

    register_deposited_charge_model("test_quadratic_dynamic", quadratic_charge)
    cfg = {"rate_loading": {"deposited_charge_model": "test_quadratic_dynamic"}}
    field = np.asarray([0.5, 1.0, 1.5])
    q, dq = deposited_charge_and_derivative_C(field, cfg)

    assert np.allclose(q, 2.0e-12 * field**2)
    assert np.allclose(dq, 4.0e-12 * field, rtol=2e-5, atol=1e-20)
