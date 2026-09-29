import numpy as np
from mrpc_sim.config import load_config
from mrpc_sim.physics import current_response, avalanche_charge_per_gap_C


def test_current_response_nominal_is_unity():
    cfg=load_config("configs/default.json")
    assert np.isclose(current_response(np.array([1.0]),cfg)[0],1.0)


def test_avalanche_charge_positive():
    cfg=load_config("configs/default.json")
    assert avalanche_charge_per_gap_C(cfg) > 0
