from copy import deepcopy

import numpy as np
from scipy.sparse.linalg import spsolve

from mrpc_sim.shared.config import load_shared_default_config
from mrpc_analysis.shared.electrode_currents import (
    backward_euler_reaction,
    direct_boundary_flux_reaction,
)
from software.tests.support import build_2d_model


def _cfg(sigma_gas_S_m=0.0):
    cfg = deepcopy(load_shared_default_config())
    cfg["geometry"].update(
        {
            "n_gaps": 1,
            "gap_mm": 0.3,
            "glass_thickness_mm": 1.5,
            "spacer_width_mm": 0.0,
            "domain_mm": 30.0,
            "aligned_offset_mm": 1000.0,
            "stagger_offsets_mm": [1000.0],
        }
    )
    cfg["electrical"].update(
        {
            "voltage_per_gap_V": 3000.0,
            "epsilon_r_glass": 8.0,
            "epsilon_r_gas": 1.0,
            "epsilon_r_spacer": 1.0,
            "sigma_gas_S_m": sigma_gas_S_m,
            "sigma_spacer_S_m": 0.0,
        }
    )
    cfg["rate_loading"]["deposited_charge_model"] = "zero"
    return cfg


def _model(cfg, flux=0.0):
    x = np.array([0.0, 0.015, 0.030])
    z = np.array([0.0, 0.0015, 0.0018, 0.0033])
    return build_2d_model(
        x,
        z,
        cfg=cfg,
        layout="aligned",
        spacer_shape="disk",
        rho_ohm_m=1.0e10,
        rate_hz_cm2=flux,
    )


def _dc_state(model):
    vf = spsolve(model.Gff, -model.Gfb @ model.fixed_V)
    return model.full_from_free(vf)


def test_passive_sign_convention_positive_top_source_current():
    # Give the gas a finite conductivity so the passive stack carries a simple
    # DC leakage current.  At +3 kV on the top electrode, conventional current
    # flows from the top source into the detector and out through the bottom.
    model = _model(_cfg(sigma_gas_S_m=1.0e-8))
    V = _dc_state(model)
    reaction = backward_euler_reaction(model, V, V, 1.0)

    assert reaction["I_plus_A"] > 0.0
    assert reaction["I_minus_A"] < 0.0
    assert np.isclose(
        reaction["I_plus_A"],
        -reaction["I_minus_A"],
        rtol=1e-12,
        atol=1e-18,
    )


def test_full_residual_matches_direct_boundary_flux():
    cfg = _cfg(sigma_gas_S_m=0.0)
    cfg["rate_loading"]["deposited_charge_model"] = "constant"
    cfg["rate_loading"]["reference_charge"] = {
        "source": "fixed_pC",
        "value_pC": 3.0,
    }
    model = _model(cfg, flux=300.0)

    # Begin from the relaxed no-irradiation DC state, then switch the source on
    # and advance with the production backward-Euler/Newton step.
    V0 = _dc_state(model)
    V1 = model.implicit_step(V0, 0.01)

    reaction = backward_euler_reaction(model, V0, V1, 0.01)
    flux = direct_boundary_flux_reaction(model, V0, V1, 0.01)

    assert reaction["free_residual_max_A"] < 1e-15
    assert abs(reaction["global_residual_sum_A"]) < 1e-15
    assert np.isclose(
        reaction["I_plus_A"], flux["I_plus_A"], rtol=1e-12, atol=1e-18
    )
    assert np.isclose(
        reaction["I_minus_A"], flux["I_minus_A"], rtol=1e-12, atol=1e-18
    )
    assert np.isclose(
        reaction["I_plus_A"] + reaction["I_minus_A"],
        0.0,
        rtol=0.0,
        atol=1e-15,
    )
