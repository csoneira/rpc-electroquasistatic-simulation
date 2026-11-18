import numpy as np

from mrpc_sim.stage1_run.step_1_deposition.rate_loading import (
    current_density_A_cm2,
    deposited_charge_and_derivative_C,
)


def test_zero_charge_closure_is_source_free_at_any_field_and_flux():
    cfg = {"rate_loading": {"deposited_charge_model": "zero"}}
    ratio = np.array([0.0, 0.5, 1.0, 1.5, 2.0])

    q, dq = deposited_charge_and_derivative_C(ratio, cfg)
    j = current_density_A_cm2(1.0e6, ratio, cfg)

    assert np.array_equal(q, np.zeros_like(ratio))
    assert np.array_equal(dq, np.zeros_like(ratio))
    assert np.array_equal(j, np.zeros_like(ratio))
