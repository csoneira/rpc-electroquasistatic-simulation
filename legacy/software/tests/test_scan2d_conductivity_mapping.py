from mrpc_sim.shared.config import load_shared_default_config
from mrpc_sim.proposal.expansion import config_for_point


def test_scan_point_maps_finite_gas_and_spacer_conductivity():
    base = load_shared_default_config()
    point = config_for_point(
        base,
        {
            "sigma_gas_S_m": 2.0e-17,
            "sigma_spacer_S_m": 3.0e-16,
        },
    )
    assert point["electrical"]["sigma_gas_S_m"] == 2.0e-17
    assert point["electrical"]["sigma_spacer_S_m"] == 3.0e-16
