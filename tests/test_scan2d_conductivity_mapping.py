from mrpc_sim.config import load_config
from mrpc_sim.scan2d import config_for_point


def test_scan_point_maps_finite_gas_and_spacer_conductivity():
    base = load_config("configs/default.json")
    point = config_for_point(
        base,
        {
            "sigma_gas_S_m": 2.0e-17,
            "sigma_spacer_S_m": 3.0e-16,
        },
    )
    assert point["electrical"]["sigma_gas_S_m"] == 2.0e-17
    assert point["electrical"]["sigma_spacer_S_m"] == 3.0e-16
