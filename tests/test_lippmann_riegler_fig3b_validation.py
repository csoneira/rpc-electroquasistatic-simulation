from copy import deepcopy
from pathlib import Path

import numpy as np
from scipy.sparse.linalg import spsolve

from mrpc_sim.config import load_config
from mrpc_sim.model2d_nodal import RPC2DNodalTemporal


ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "docs" / "publication" / "reference_data"


def _benchmark_cfg(charge_model):
    cfg = deepcopy(load_config("configs/default.json"))

    # Fig. 3b: 0.3 mm gas gap, 3 kV, E0 = 100 kV/cm.
    # The historical model has one 3 mm resistive plate and one ideal electrode.
    # The current one-gap nodal solver constructs two resistive plates, so the
    # stationary benchmark uses two 1.5 mm plates. This preserves exactly the
    # total resistance-area product rho*a relevant to the DC field sag.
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
            "sigma_gas_S_m": 0.0,
            "sigma_spacer_S_m": 0.0,
        }
    )
    cfg["rate_loading"]["deposited_charge_model"] = charge_model
    return cfg


def _minimal_planar_mesh():
    # Uniformity makes the stationary solution effectively one-dimensional;
    # several x nodes are retained so that the production 2D assembly is used.
    x = np.array([0.0, 0.015, 0.030])
    z = np.array([0.0, 0.0015, 0.0018, 0.0033])
    return x, z


def _steady_state(model, relaxation=0.5, tol_V=1e-11, max_iter=500):
    vf = spsolve(model.Gff, -model.Gfb @ model.fixed_V)
    V = model.full_from_free(vf)

    for _ in range(max_iter):
        I, _ = model.source_vector(V)
        rhs = I[model.free_idx] - model.Gfb @ model.fixed_V
        vf_target = spsolve(model.Gff, rhs)
        target = model.full_from_free(vf_target)

        delta = target - V
        Vnew = V + relaxation * delta
        Vnew[model.fixed_idx] = model.fixed_V
        V = Vnew

        if np.max(np.abs(relaxation * delta)) < tol_V:
            return V

    raise RuntimeError("Lippmann-Riegler stationary fixed point did not converge")


def _field_reduction_percent(flux_Hz_cm2, cfg):
    x, z = _minimal_planar_mesh()
    model = RPC2DNodalTemporal(
        x,
        z,
        "aligned",
        "disk",
        1.0e10,  # 10^12 ohm cm = 10^10 ohm m
        flux_Hz_cm2,
        cfg,
    )
    V = _steady_state(model)
    E = np.mean(model.gap_effective_fields(V)[0])
    return 100.0 * (E / model.E0 - 1.0)


def _fig11a_pressure_rescaled_cfg():
    cfg = _benchmark_cfg("tabulated")
    raw = np.genfromtxt(
        REF / "lippmann_riegler_2004_fig11a_digitized.csv",
        delimiter=",",
        names=True,
    )
    sel = np.isclose(raw["gap_mm"], 0.3)
    field_970_kV_mm = raw["field_kV_per_mm"][sel]
    q_pC = raw["mean_total_signal_charge_pC"][sel]

    # The microscopic timing-RPC curve is documented at ~970 mbar. The
    # validation maps it to nominal 1013 mbar by equal reduced field E/p:
    # E_970 = E_1013 * 970/1013.
    field_1013_kV_mm = field_970_kV_mm * (1013.0 / 970.0)
    cfg["rate_loading"]["tabulated"] = {
        "E_over_E0": (field_1013_kV_mm / 10.0).tolist(),
        "q_pC": q_pC.tolist(),
    }
    return cfg


def _validation_table():
    return np.genfromtxt(
        REF / "lippmann_riegler_fig3b_validation.csv",
        delimiter=",",
        names=True,
    )


def test_lippmann_riegler_constant_3pC_dc_limit():
    cfg = _benchmark_cfg("constant")
    cfg["rate_loading"]["reference_charge"] = {
        "source": "fixed_pC",
        "value_pC": 3.0,
    }

    flux = np.array([20.0, 100.0, 200.0, 300.0])
    got = np.array([_field_reduction_percent(f, cfg) for f in flux])
    expected = -0.03 * flux

    assert np.allclose(got, expected, rtol=0.0, atol=1e-8)


def test_lippmann_riegler_field_dependent_q_matches_dc_model():
    cfg = _fig11a_pressure_rescaled_cfg()
    table = _validation_table()
    mask = np.isfinite(table["DC_model_q_of_E_Eoverp_rescaled_percent"])
    flux = table["flux_Hz_cm2"][mask]
    dc = table["DC_model_q_of_E_Eoverp_rescaled_percent"][mask]

    got = np.array([_field_reduction_percent(f, cfg) for f in flux])

    # In the homogeneous planar stationary limit, the distributed EQS solve
    # must reduce to Riegler's DC Eq. 6 for the same q(E) closure.
    assert np.allclose(got, dc, rtol=0.0, atol=1e-8)


def test_lippmann_riegler_field_dependent_q_agrees_with_fig3b_mc():
    cfg = _fig11a_pressure_rescaled_cfg()
    ref = np.genfromtxt(
        REF / "lippmann_riegler_fig3b_reference_points.csv",
        delimiter=",",
        names=True,
        dtype=None,
        encoding="utf-8",
    )
    rows = ref[ref["series"] == "field_dependent_q"]
    flux = np.asarray(rows["flux_Hz_cm2"], dtype=float)
    literature = np.asarray(rows["average_field_reduction_percent"], dtype=float)

    got = np.array([_field_reduction_percent(f, cfg) for f in flux])
    rms_pp = float(np.sqrt(np.mean((got - literature) ** 2)))

    # Archived reproduction gives ~0.326 percentage points RMS. Keep a modest
    # margin for harmless numerical changes while still catching physics drift.
    assert rms_pp < 0.40
