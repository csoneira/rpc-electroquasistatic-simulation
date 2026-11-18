#!/usr/bin/env python3
from __future__ import annotations

"""Independent rate/current validation for Abbrescia et al. 2024 ALICE STD RPC.

This validation uses only quantities measured independently of the efficiency
curve being predicted:

* Fig. 12 efficiency/current vs already-corrected HV_gas;
* Fig. 14 gamma-cluster rate measured at HV_knee;
* the paper's R ~= 1e7 ohm total electrode resistance.

At each irradiation setting we fit the efficiency curve only to locate
HV_knee (95% of that condition's plateau), interpolate the current at that
same HV_gas, subtract the source-off current, and infer

    q_gamma,knee = (J_irr - J_dark) / Phi_gamma.

The key test is leave-one-condition-out: q derived at ABS=10 is used, with no
retuning, to predict the ABS=2.2 current/voltage drop in the canonical EQS
solver; then the direction is reversed.
"""

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

ROOT = next(
    parent for parent in Path(__file__).resolve().parents if (parent / "pyproject.toml").is_file()
)
sys.path.insert(0, str(ROOT / "software" / "src"))

from mrpc_analysis.shared.external_data import load_experimental_dataset
from mrpc_analysis.shared.electrode_currents import backward_euler_reaction
from mrpc_sim.backends.two_d_types import DirectRPC2DSpec
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation

OUT = ROOT / "results" / "abbrescia_alice" / "validation"
OUT.mkdir(parents=True, exist_ok=True)

GAP_MM = 2.0
PLATE_MM = 2.0
AREA_CM2 = 50.0 * 50.0
AREA_M2 = AREA_CM2 * 1e-4
R_TOTAL_OHM = 1.0e7
TOTAL_RESISTIVE_THICKNESS_M = 2.0 * PLATE_MM * 1e-3
# rho = R A / d. This is the effective resistivity corresponding exactly to
# the R used by the authors for their Fig. 12 correction.
RHO_OHM_M = R_TOTAL_OHM * AREA_M2 / TOTAL_RESISTIVE_THICKNESS_M
DOMAIN_M = AREA_M2  # production model depth = 1 m, so width=area

# Fig. 14 ALICE/STD points corresponding to the Fig. 12 irradiation settings.
# The paper identifies ABS=10 with about 510 uGy/h and ABS=2.2 with about
# 2070 uGy/h in the ALICE position.
DOSE_FOR_ABS = {"10": 510.2040816326532, "2.2": 2069.515306122449}


def experimental_data(name: str) -> pd.DataFrame:
    return load_experimental_dataset("abbrescia_et_al_2024_epjc_84_300", name).data.copy()


def logistic(V: np.ndarray, plateau: float, V50: float, width: float) -> np.ndarray:
    z = np.clip((np.asarray(V, float) - V50) / width, -80.0, 80.0)
    return plateau / (1.0 + np.exp(-z))


def fit_knee(df: pd.DataFrame) -> dict:
    V = df["HV_gas_V"].to_numpy(float)
    eff = df["efficiency_percent"].to_numpy(float)
    p0 = [min(100.0, max(eff) + 1.0), float(np.median(V)), 130.0]
    bounds = ([80.0, min(V) - 1000.0, 10.0], [101.0, max(V) + 1000.0, 1200.0])
    p, _ = curve_fit(logistic, V, eff, p0=p0, bounds=bounds, maxfev=100_000)
    plateau, V50, width = map(float, p)
    knee = V50 + width * np.log(0.95 / 0.05)
    return {"plateau_percent": plateau, "V50_V": V50, "width_V": width, "HV_knee_gas_V": knee}


def calibrated_current() -> pd.DataFrame:
    raw = experimental_data("fig12_current_raw")
    cal = experimental_data("fig12_current_axis_calibration")
    slope, intercept = np.polyfit(cal.current_axis_raw, cal.current_density_uA_cm2, 1)
    out = raw.copy()
    out["current_density_uA_cm2"] = slope * out.current_axis_raw + intercept
    return out


def interp_current(cur: pd.DataFrame, setting: str, Vgas: float) -> float:
    d = cur[cur.abs_setting == setting].sort_values("HV_gas_V")
    x = d.HV_gas_V.to_numpy(float)
    y = d.current_density_uA_cm2.to_numpy(float)
    if not (x.min() <= Vgas <= x.max()):
        raise ValueError(f"Vgas={Vgas:g} V outside current scan for ABS={setting}")
    return float(np.interp(Vgas, x, y))


def gamma_rate_for_abs(setting: str) -> float:
    df = experimental_data("fig14_gamma_rate_vs_dose")
    dose = DOSE_FOR_ABS[setting]
    idx = int(np.argmin(np.abs(df.dose_uGy_h.to_numpy(float) - dose)))
    if abs(float(df.iloc[idx].dose_uGy_h) - dose) > 5.0:
        raise RuntimeError(f"No Fig. 14 rate point close to ABS={setting} dose")
    return float(df.iloc[idx].gamma_cluster_rate_Hz_cm2)


def cfg(V0_V: float, q_pC: float) -> dict:
    return {
        "geometry": {
            "n_gaps": 1,
            "gap_mm": GAP_MM,
            "glass_thickness_mm": PLATE_MM,
            "domain_mm": DOMAIN_M * 1e3,
            "spacer_width_mm": 1.0,
            "aligned_offset_mm": 1000.0,
            "stagger_offsets_mm": [1000.0],
        },
        "electrical": {
            "epsilon_r_glass": 5.0,
            "epsilon_r_gas": 1.0,
            "epsilon_r_spacer": 1.0,
            "sigma_gas_S_m": 0.0,
            "sigma_spacer_S_m": 0.0,
            "voltage_per_gap_V": float(V0_V),
        },
        "temporal2d": {"fishing_line_diameter_mm": GAP_MM},
        "rate_loading": {
            "deposited_charge_model": "constant",
            "reference_charge": {"source": "fixed_pC", "value_pC": float(q_pC)},
        },
        "avalanche": {},
    }


def abbrescia_spec(V0_V: float, flux_Hz_cm2: float, q_pC: float) -> DirectRPC2DSpec:
    return DirectRPC2DSpec(
        cfg=cfg(V0_V, q_pC),
        point_id="abbrescia_2024_alice_std",
        label="Abbrescia 2024 ALICE STD planar RPC",
        x_nodes_m=np.array([0.0, DOMAIN_M]),
        z_nodes_m=np.array([0.0, 0.002, 0.004, 0.006]),
        rho_ohm_m=RHO_OHM_M,
        rate_hz_cm2=float(flux_Hz_cm2),
        layout="aligned",
        spacer_shape="disk",
    )


def eqs_stationary(V0_V: float, flux_Hz_cm2: float, q_pC: float) -> dict:
    V_seed: np.ndarray | None = None
    solved = None
    # Continuation remains a case-level numerical request, but every point is
    # solved by the same canonical stationary Step-2 implementation.
    ladder = np.linspace(0.0, float(flux_Hz_cm2), 9)[1:]
    if ladder.size == 0:
        ladder = np.asarray([0.0])
    for f in ladder:
        simulation = SlowRPCSimulation(abbrescia_spec(V0_V, float(f), q_pC))
        solved = simulation.solve_stationary(
            initial_potential_V=V_seed,
            tol_V=1e-11,
            max_iter=120,
        )
        V_seed = solved.V.copy()
    assert solved is not None
    m = solved.model
    V = solved.V
    rx = backward_euler_reaction(m, V, V, 1.0)
    E_kV_cm = float(
        np.mean(solved.model.gap_effective_fields(solved.potential_V)[0]) / 1e5
    )
    Vgap = E_kV_cm * GAP_MM * 100.0
    J_A_cm2 = abs(float(rx["I_plus_A"])) / AREA_CM2
    return {
        "Vgap_EQS_V": Vgap,
        "Egap_EQS_kV_cm": E_kV_cm,
        "J_EQS_A_cm2": J_A_cm2,
        "free_residual_max_A": float(rx["free_residual_max_A"]),
        "global_residual_sum_A": float(rx["global_residual_sum_A"]),
    }


def main() -> None:
    eff = experimental_data("fig12_efficiency")
    cur = calibrated_current()

    rows = []
    dark_setting = "0"
    for setting in ("10", "2.2"):
        fit = fit_knee(eff[eff.abs_setting == setting])
        Vg = fit["HV_knee_gas_V"]
        Jtot_uA = interp_current(cur, setting, Vg)
        Jdark_uA = interp_current(cur, dark_setting, Vg)
        Jgamma_uA = Jtot_uA - Jdark_uA
        phi = gamma_rate_for_abs(setting)
        q_pC = Jgamma_uA * 1e6 / phi
        drop_gamma_V = Jgamma_uA * AREA_CM2 * 1e-6 * R_TOTAL_OHM
        rows.append({
            "abs_setting": setting,
            **fit,
            "gamma_rate_Hz_cm2": phi,
            "J_total_uA_cm2": Jtot_uA,
            "J_dark_uA_cm2": Jdark_uA,
            "J_gamma_uA_cm2": Jgamma_uA,
            "q_gamma_pC": q_pC,
            "gamma_RI_drop_V": drop_gamma_V,
            "source_only_applied_V": Vg + drop_gamma_V,
            "E_knee_gas_kV_cm": Vg / GAP_MM / 100.0,
        })

    knee = pd.DataFrame(rows)
    knee.to_csv(OUT / "fig14_knee_charge_inference.csv", index=False)

    # Leave-one-condition-out production-EQS prediction.
    cross = []
    for anchor, target in (("10", "2.2"), ("2.2", "10")):
        a = knee[knee.abs_setting == anchor].iloc[0]
        t = knee[knee.abs_setting == target].iloc[0]
        r = eqs_stationary(
            float(t.source_only_applied_V),
            float(t.gamma_rate_Hz_cm2),
            float(a.q_gamma_pC),
        )
        pred_J_uA = r["J_EQS_A_cm2"] * 1e6
        pred_drop = float(t.source_only_applied_V) - r["Vgap_EQS_V"]
        cross.append({
            "anchor_abs": anchor,
            "target_abs": target,
            "anchor_q_pC": float(a.q_gamma_pC),
            "target_gamma_rate_Hz_cm2": float(t.gamma_rate_Hz_cm2),
            "measured_target_J_gamma_uA_cm2": float(t.J_gamma_uA_cm2),
            "predicted_target_J_EQS_uA_cm2": pred_J_uA,
            "relative_current_error_percent": 100.0 * (pred_J_uA / float(t.J_gamma_uA_cm2) - 1.0),
            "measured_target_gamma_RI_drop_V": float(t.gamma_RI_drop_V),
            "predicted_target_RI_drop_V": pred_drop,
            "measured_target_HV_gas_knee_V": float(t.HV_knee_gas_V),
            "predicted_target_HV_gas_EQS_V": r["Vgap_EQS_V"],
            "HV_gas_prediction_error_V": r["Vgap_EQS_V"] - float(t.HV_knee_gas_V),
            "free_residual_max_A": r["free_residual_max_A"],
            "global_residual_sum_A": r["global_residual_sum_A"],
        })
    cross_df = pd.DataFrame(cross)
    cross_df.to_csv(OUT / "independent_rate_EQS_cross_validation.csv", index=False)

    # Experimental q at the two independently measured rate conditions.
    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    ax.plot(knee.E_knee_gas_kV_cm, knee.q_gamma_pC, marker="o", lw=1.5)
    for _, r in knee.iterrows():
        ax.annotate(f"ABS={r.abs_setting}", (r.E_knee_gas_kV_cm, r.q_gamma_pC), xytext=(6, 6), textcoords="offset points")
    ax.set_xlabel("Gas field at fitted knee [kV/cm]")
    ax.set_ylabel("Experimental q_gamma,knee = (J-J_dark)/Phi [pC]")
    ax.set_title("Abbrescia 2024 ALICE STD: independent deposited-charge scale")
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "experimental_q_knee_from_current_and_rate.png", dpi=190)
    plt.close(fig)

    # Cross prediction of the irradiation-induced current density.
    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    x = np.arange(len(cross_df))
    w = 0.34
    ax.bar(x - w/2, cross_df.measured_target_J_gamma_uA_cm2 * 1e3, width=w, label="Measured J_gamma")
    ax.bar(x + w/2, cross_df.predicted_target_J_EQS_uA_cm2 * 1e3, width=w, label="EQS, q anchored at other ABS")
    ax.set_xticks(x, [f"target ABS={v}" for v in cross_df.target_abs])
    ax.set_ylabel("Irradiation-induced current density [nA/cm2]")
    ax.set_title("Leave-one-condition-out source-current validation")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "independent_rate_current_cross_validation.png", dpi=190)
    plt.close(fig)

    q10 = float(knee[knee.abs_setting == "10"].iloc[0].q_gamma_pC)
    q22 = float(knee[knee.abs_setting == "2.2"].iloc[0].q_gamma_pC)
    q_rel = 100.0 * abs(q22 - q10) / ((q22 + q10) / 2.0)

    lines = [
        "Abbrescia et al. 2024 ALICE STD — independent gamma-rate validation",
        "",
        f"Effective rho corresponding to authors' R=1e7 ohm correction = {RHO_OHM_M:.6e} ohm m ({RHO_OHM_M*100:.6e} ohm cm)",
        "",
        "Knee-matched experimental charge inference:",
    ]
    for _, r in knee.iterrows():
        lines.append(
            f"  ABS={r.abs_setting}: Phi={r.gamma_rate_Hz_cm2:.6g} Hz/cm2, "
            f"HVgas,knee={r.HV_knee_gas_V:.2f} V, "
            f"Jgamma={r.J_gamma_uA_cm2*1e3:.4f} nA/cm2, "
            f"q_gamma={r.q_gamma_pC:.4f} pC, gamma RI drop={r.gamma_RI_drop_V:.2f} V"
        )
    lines.extend([
        f"  relative difference between the two independently inferred q values = {q_rel:.3f} %",
        "",
        "Leave-one-condition-out production EQS:",
    ])
    for _, r in cross_df.iterrows():
        lines.append(
            f"  q from ABS={r.anchor_abs} -> target ABS={r.target_abs}: "
            f"current error={r.relative_current_error_percent:+.3f} %, "
            f"HVgas error={r.HV_gas_prediction_error_V:+.3f} V, "
            f"measured/predicted gamma drop={r.measured_target_gamma_RI_drop_V:.2f}/{r.predicted_target_RI_drop_V:.2f} V"
        )
    lines.extend([
        "",
        "Interpretation:",
        "- Fig. 14 rates and Fig. 12 currents are compared only at HV_knee, exactly matching the paper's measurement definition.",
        "- The source-off current is subtracted before inferring q_gamma; the production EQS prediction therefore targets the irradiation-induced current only.",
        "- No efficiency-vs-rate point is used to normalize q in the cross-prediction.",
        "- Agreement of q_gamma between ABS=10 and 2.2 and the leave-one-out current prediction directly test j = Phi q_dep plus the resistive EQS loading mechanism.",
        "- This does not imply that the full residual change of efficiency-curve shape/plateau after RI correction is explained by the present macroscopic model.",
    ])
    text = "\n".join(lines) + "\n"
    (OUT / "independent_rate_validation_summary.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
