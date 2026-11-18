from __future__ import annotations

import numpy as np
import pytest

from mrpc_sim_legacy.physics_inputs import load_numeric_physics_input, physics_input_path


def test_alice_production_charge_table_preserves_all_values():
    table = load_numeric_physics_input(
        "akindinov_et_al_2004_nima_532_562/charge_curve.csv",
        ("E_kVcm", "q_pC_per_gap", "digitized_Q_total_10gaps_pC"),
    )
    np.testing.assert_array_equal(table["E_kVcm"], [92, 96, 100, 104, 108, 112])
    np.testing.assert_array_equal(
        table["q_pC_per_gap"],
        [
            0.1731894317847888,
            0.19819410680415672,
            0.21475703256484904,
            0.2855421686746987,
            0.382830657441295,
            0.5030107124729517,
        ],
    )
    np.testing.assert_allclose(
        table["q_pC_per_gap"] * 10.0,
        table["digitized_Q_total_10gaps_pC"],
        rtol=0.0,
        atol=4e-16,
    )


@pytest.mark.parametrize("path", ["../measurements/data.csv", "/tmp/data.csv"])
def test_physics_input_path_rejects_escape(path):
    with pytest.raises(ValueError):
        physics_input_path(path)
