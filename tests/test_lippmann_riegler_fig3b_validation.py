from copy import deepcopy
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.sparse.linalg import spsolve

from mrpc_sim.config import load_config
from mrpc_sim.lippmann_riegler_lut import charge_pC
from mrpc_sim.model2d_nodal import RPC2DNodalTemporal
from mrpc_sim.rate_loading import deposited_charge_per_event_C


ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "docs" / "publication" / "reference_data"
FIG11A_PRESSURE_MBAR = 970.0
FIG3B_PRESSURE_MBAR = 1013.0
LUT_TURNOFF_WIDTH_KV_CM = 10.0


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


def _lut_cfg():
    """Canonical production LUT used as the primary Fig. 3b reconstruction."""
    cfg = _benchmark_cfg("lippmann_riegler_qEg_lut")
    cfg["rate_loading"]["lippmann_riegler_qEg_lut"] = {
        "pressure_mbar": FIG3B_PRESSURE_MBAR,
        "low_field_turnoff_width_kV_cm": LUT_TURNOFF_WIDTH_KV_CM,
        "derivative_step_kV_cm": 1e-3,
    }
    return cfg


def _linear_tabulated_cfg():
    """Legacy direct interpolation retained only as an audit diagnostic.

    This reproduces the earlier validation construction: the 0.3 mm Fig. 11a
    points are pressure mapped and passed through the generic piecewise-linear
    tabulated closure. It is no longer the canonical source for this benchmark.
    """
    cfg = _benchmark_cfg("tabulated")
    raw = np.genfromtxt(
        REF / "lippmann_riegler_2004_fig11a_digitized.csv",
        delimiter=",",
        names=True,
    )
    sel = np.isclose(raw["gap_mm"], 0.3)
    field_970_kV_mm = raw["field_kV_per_mm"][sel]
    q_pC = raw["mean_total_signal_charge_pC"][sel]
    field_1013_kV_mm = field_970_kV_mm * (
        FIG3B_PRESSURE_MBAR / FIG11A_PRESSURE_MBAR
    )
    cfg["rate_loading"]["tabulated"] = {
        "E_over_E0": (field_1013_kV_mm / 10.0).tolist(),
        "q_pC": q_pC.tolist(),
    }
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


def _lut_dc_reduction_percent(flux_Hz_cm2):
    """Solve Riegler Eq. 6 with the canonical q(E,gap) LUT."""
    flux = float(flux_Hz_cm2)

    def residual(delta_percent):
        # E0 = 100 kV/cm, so numerically E[kV/cm] = 100 + delta[%].
        field_kV_cm = 100.0 + float(delta_percent)
        q_pC = float(
            charge_pC(
                field_kV_cm,
                0.3,
                pressure_mbar=FIG3B_PRESSURE_MBAR,
                low_field_turnoff_width_kV_cm=LUT_TURNOFF_WIDTH_KV_CM,
            )
        )
        return delta_percent + 0.01 * flux * q_pC

    return brentq(residual, -99.0, 0.0)


def _validation_table():
    return np.genfromtxt(
        REF / "lippmann_riegler_fig3b_validation.csv",
        delimiter=",",
        names=True,
    )


def _reference_points():
    return np.genfromtxt(
        REF / "lippmann_riegler_fig3b_reference_points.csv",
        delimiter=",",
        names=True,
        dtype=None,
        encoding="utf-8",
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


def test_canonical_lut_recovers_native_03mm_fig11a_points():
    raw = np.genfromtxt(
        REF / "lippmann_riegler_2004_fig11a_digitized.csv",
        delimiter=",",
        names=True,
    )
    sel = np.isclose(raw["gap_mm"], 0.3)
    field_1013_kV_cm = (
        raw["field_kV_per_mm"][sel]
        * 10.0
        * FIG3B_PRESSURE_MBAR
        / FIG11A_PRESSURE_MBAR
    )
    expected_q_pC = raw["mean_total_signal_charge_pC"][sel]

    got_q_pC = charge_pC(
        field_1013_kV_cm,
        0.3,
        pressure_mbar=FIG3B_PRESSURE_MBAR,
        low_field_turnoff_width_kV_cm=LUT_TURNOFF_WIDTH_KV_CM,
    )
    np.testing.assert_allclose(got_q_pC, expected_q_pC, rtol=2e-13, atol=1e-18)


def test_canonical_lut_reference_value_is_reproducible():
    cfg = _lut_cfg()
    q_pC = float(deposited_charge_per_event_C(np.array([1.0]), cfg)[0] / 1e-12)

    # This is the log-q PCHIP LUT value at 100 kV/cm after the documented
    # 970 -> 1013 mbar field-axis mapping. It is not fitted to Fig. 3b.
    np.testing.assert_allclose(q_pC, 3.0642102764120485, rtol=0.0, atol=1e-12)


def test_canonical_lut_eqs_matches_same_lut_dc_fixed_point():
    cfg = _lut_cfg()
    flux = np.array([20.0, 100.0, 200.0, 300.0, 400.0, 500.0, 600.0])
    dc = np.array([_lut_dc_reduction_percent(f) for f in flux])
    got = np.array([_field_reduction_percent(f, cfg) for f in flux])

    # This is the principal electrodynamic validation for the field-dependent
    # branch: the production EQS solver and the independent Eq. 6 fixed point
    # use the same canonical LUT and must coincide.
    assert np.allclose(got, dc, rtol=0.0, atol=1e-8)


def test_archived_lut_values_match_independent_dc_solution():
    table = _validation_table()
    column = "DC_model_lippmann_riegler_qEg_lut_percent"
    mask = np.isfinite(table[column])
    flux = table["flux_Hz_cm2"][mask]
    archived = table[column][mask]
    direct = np.array([_lut_dc_reduction_percent(f) for f in flux])
    np.testing.assert_allclose(archived, direct, rtol=0.0, atol=2e-12)


def test_legacy_linear_interpolation_remains_auditable():
    cfg = _linear_tabulated_cfg()
    table = _validation_table()
    column = "DC_model_q_of_E_Eoverp_rescaled_percent"
    mask = np.isfinite(table[column])
    flux = table["flux_Hz_cm2"][mask]
    archived = table[column][mask]
    got = np.array([_field_reduction_percent(f, cfg) for f in flux])
    np.testing.assert_allclose(got, archived, rtol=0.0, atol=1e-8)


def test_literature_implied_qav_is_eq6_inversion_of_digitized_fig3b():
    table = _validation_table()
    mask = np.isfinite(table["digitized_MC_q_of_E_percent"])
    flux = table["flux_Hz_cm2"][mask]
    delta = table["digitized_MC_q_of_E_percent"][mask]
    q_implied = table["literature_implied_qav_pC"][mask]

    expected = -delta / (0.01 * flux)
    np.testing.assert_allclose(q_implied, expected, rtol=0.0, atol=1e-12)


def test_eqs_recovers_published_means_when_given_literature_implied_mean_charge():
    """Compatibility diagnostic, not an independent fit.

    Lippmann-Riegler state that the Monte Carlo mean follows their DC Eq. 6.
    Invert the digitized published mean to obtain the effective mean q_av at
    each nominal rate, then feed that same mean charge to the EQS solver. If the
    macroscopic electrodynamics is compatible, the EQS result must reproduce
    the published mean. Because q_av is inferred from the same points, this
    isolates electrodynamic compatibility; it is not a microscopic validation.
    """
    ref = _reference_points()
    rows = ref[ref["series"] == "field_dependent_q"]

    for row in rows:
        flux = float(row["flux_Hz_cm2"])
        literature = float(row["average_field_reduction_percent"])
        q_implied_pC = -literature / (0.01 * flux)

        cfg = _benchmark_cfg("constant")
        cfg["rate_loading"]["reference_charge"] = {
            "source": "fixed_pC",
            "value_pC": q_implied_pC,
        }
        got = _field_reduction_percent(flux, cfg)
        np.testing.assert_allclose(got, literature, rtol=0.0, atol=1e-8)
