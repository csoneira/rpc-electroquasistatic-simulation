from __future__ import annotations

"""Digitized Fig. 12 validation scaffold for Abbrescia et al., EPJC 84 (2024) 300.

Target: ALICE single-gap RPC, standard gas mixture, ABS = 0, 10, 2.2.
Fig. 12 plots efficiency and current density against the already corrected
HV_gas = HV_eff - R I coordinate.  The raw current ordinate supplied by the
user was accidentally digitized in display-axis coordinates; three calibration
marks are stored separately and converted here by a linear least-squares map.

This script deliberately keeps the experimental correction and the model
validation conceptually separate.  It first audits the published Fig. 12
collapse.  It also reconstructs an approximate HV_eff coordinate from the
measured current density using the same R ~= 1e7 ohm correction stated in the
paper.  A later stage will compare this against the production EQS solver once
an independent gamma-rate / deposited-charge closure is supplied.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

from mrpc_analysis.shared.external_data import load_experimental_dataset

ROOT = next(
    parent for parent in Path(__file__).resolve().parents if (parent / "pyproject.toml").is_file()
)
OUT = ROOT / "results" / "abbrescia_alice" / "validation"
OUT.mkdir(parents=True, exist_ok=True)

# Experimental configuration used for the ALICE chamber in this analysis.
# The 50 x 50 cm2 chamber dimension is reported in ECOGas@GIF++ beam-test
# documentation; the paper uses R ~= 1e7 ohm for the total HV-electrode
# resistance when constructing Fig. 12.
CHAMBER_AREA_CM2 = 50.0 * 50.0
R_TOTAL_OHM = 1.0e7

ABS_ORDER = ["0", "10", "2.2"]
LABELS = {
    "0": "ABS = 0 (source off)",
    "10": "ABS = 10",
    "2.2": "ABS = 2.2",
}


def experimental_data(name: str) -> pd.DataFrame:
    return load_experimental_dataset("abbrescia_et_al_2024_epjc_84_300", name).data.copy()


def logistic(V: np.ndarray, plateau: float, V50: float, width: float) -> np.ndarray:
    z = np.clip((np.asarray(V, dtype=float) - V50) / width, -80.0, 80.0)
    return plateau / (1.0 + np.exp(-z))


def fit_logistic(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    V = df["HV_gas_V"].to_numpy(dtype=float)
    eff = df["efficiency_percent"].to_numpy(dtype=float)
    p0 = [min(100.0, max(eff) + 1.0), float(np.median(V)), 130.0]
    bounds = ([80.0, min(V) - 1000.0, 10.0], [101.0, max(V) + 1000.0, 1200.0])
    return curve_fit(logistic, V, eff, p0=p0, bounds=bounds, maxfev=100_000)


def load_and_calibrate_current() -> tuple[pd.DataFrame, float, float, float]:
    raw = experimental_data("fig12_current_raw")
    cal = experimental_data("fig12_current_axis_calibration")
    slope, intercept = np.polyfit(
        cal["current_axis_raw"].to_numpy(dtype=float),
        cal["current_density_uA_cm2"].to_numpy(dtype=float),
        1,
    )
    predicted = slope * cal["current_axis_raw"].to_numpy(dtype=float) + intercept
    max_resid = float(np.max(np.abs(predicted - cal["current_density_uA_cm2"].to_numpy(dtype=float))))
    out = raw.copy()
    out["current_density_uA_cm2"] = slope * out["current_axis_raw"] + intercept
    out.to_csv(OUT / "fig12_alice_std_current_calibrated.csv", index=False)
    return out, float(slope), float(intercept), max_resid


def current_at_hvgas(current: pd.DataFrame, abs_setting: str, V: np.ndarray) -> np.ndarray:
    sub = current[current["abs_setting"] == abs_setting].sort_values("HV_gas_V")
    x = sub["HV_gas_V"].to_numpy(dtype=float)
    y = sub["current_density_uA_cm2"].to_numpy(dtype=float)
    result = np.full_like(np.asarray(V, dtype=float), np.nan, dtype=float)
    inside = (V >= x.min()) & (V <= x.max())
    result[inside] = np.interp(V[inside], x, y)
    return result


def main() -> None:
    eff = experimental_data("fig12_efficiency")
    current, slope, intercept, cal_resid = load_and_calibrate_current()

    rows = []
    reconstructed = []
    fig, ax = plt.subplots(figsize=(8.4, 5.7))
    Vplot = np.linspace(eff["HV_gas_V"].min(), eff["HV_gas_V"].max(), 700)

    for abs_setting in ABS_ORDER:
        sub = eff[eff["abs_setting"] == abs_setting].sort_values("HV_gas_V")
        popt, pcov = fit_logistic(sub)
        plateau, V50, width = map(float, popt)
        knee = V50 + width * np.log(0.95 / 0.05)
        rows.append(
            {
                "abs_setting": abs_setting,
                "plateau_percent": plateau,
                "V50_gas_V": V50,
                "width_V": width,
                "HV_knee_gas_V": knee,
                "n_eff_points": len(sub),
            }
        )

        ax.scatter(sub["HV_gas_V"], sub["efficiency_percent"], s=35, label=LABELS[abs_setting])
        mask = (Vplot >= sub["HV_gas_V"].min()) & (Vplot <= sub["HV_gas_V"].max())
        ax.plot(Vplot[mask], logistic(Vplot[mask], *popt), lw=1.7)

        Vgas = sub["HV_gas_V"].to_numpy(dtype=float)
        J = current_at_hvgas(current, abs_setting, Vgas)
        # J [uA/cm2] * area [cm2] * 1e-6 [A/uA] * R [ohm]
        drop = J * CHAMBER_AREA_CM2 * 1.0e-6 * R_TOTAL_OHM
        Veff = Vgas + drop
        for vg, ve, e, j, dv in zip(Vgas, Veff, sub["efficiency_percent"], J, drop):
            if np.isfinite(j):
                reconstructed.append(
                    {
                        "abs_setting": abs_setting,
                        "HV_gas_V": vg,
                        "HV_eff_reconstructed_V": ve,
                        "efficiency_percent": float(e),
                        "current_density_interp_uA_cm2": j,
                        "RI_drop_V": dv,
                    }
                )

    params = pd.DataFrame(rows)
    params.to_csv(OUT / "fig12_efficiency_logistic_fits.csv", index=False)
    rec = pd.DataFrame(reconstructed)
    rec.to_csv(OUT / "reconstructed_fig7_from_fig12.csv", index=False)

    ax.set_xlabel("Corrected gas-gap voltage HV_gas [V]")
    ax.set_ylabel("Muon efficiency [%]")
    ax.set_title("Abbrescia 2024, ALICE STD gas: digitized Fig. 12")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "fig12_efficiency_collapse_digitized.png", dpi=190)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.4, 5.7))
    for abs_setting in ABS_ORDER:
        sub = current[current["abs_setting"] == abs_setting].sort_values("HV_gas_V")
        ax.plot(
            sub["HV_gas_V"],
            sub["current_density_uA_cm2"],
            marker="o",
            ms=4,
            lw=1.5,
            label=LABELS[abs_setting],
        )
    ax.set_xlabel("Corrected gas-gap voltage HV_gas [V]")
    ax.set_ylabel("Current density [uA/cm2]")
    ax.set_title("Abbrescia 2024, ALICE STD gas: calibrated Fig. 12 current")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "fig12_current_density_calibrated.png", dpi=190)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.4, 5.7))
    for abs_setting in ABS_ORDER:
        sub = rec[rec["abs_setting"] == abs_setting].sort_values("HV_eff_reconstructed_V")
        ax.scatter(
            sub["HV_eff_reconstructed_V"],
            sub["efficiency_percent"],
            s=38,
            label=LABELS[abs_setting],
        )
    ax.set_xlabel("Reconstructed applied/effective HV [V]")
    ax.set_ylabel("Muon efficiency [%]")
    ax.set_title("Approximate pre-correction efficiency curves reconstructed from Fig. 12")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "reconstructed_efficiency_vs_HVeff.png", dpi=190)
    plt.close(fig)

    v50_span = float(params["V50_gas_V"].max() - params["V50_gas_V"].min())
    knee_span = float(params["HV_knee_gas_V"].max() - params["HV_knee_gas_V"].min())
    lines = [
        "Abbrescia et al. 2024 Fig. 12 digitization audit — ALICE, STD gas",
        "",
        "Current-axis calibration:",
        f"  J[uA/cm2] = {slope:.10g} * y_raw + {intercept:.10g}",
        f"  max residual on 3 calibration marks = {cal_resid:.6g} uA/cm2",
        "",
        "Separate logistic fits to already-corrected HV_gas curves:",
    ]
    for r in rows:
        lines.append(
            f"  ABS={r['abs_setting']}: plateau={r['plateau_percent']:.4f} %, "
            f"V50={r['V50_gas_V']:.2f} V, width={r['width_V']:.2f} V, "
            f"HV_knee={r['HV_knee_gas_V']:.2f} V"
        )
    lines.extend(
        [
            "",
            f"  residual V50 span after published RI correction = {v50_span:.2f} V",
            f"  residual knee span after published RI correction = {knee_span:.2f} V",
            "",
            "Interpretation:",
            "- Fig. 12 is already an experimentally RI-corrected coordinate; exact overlap is not expected.",
            "- The paper describes the curves as roughly superimposing, which is consistent with a dominant resistive shift plus residual rate-dependent changes in plateau/shape.",
            "- The reconstruction of HV_eff uses R=1e7 ohm and a 50x50 cm2 ALICE chamber area, following the reported setup.",
            "- This stage is an experimental digitization audit, not yet an independent EQS prediction.",
            "- A true source-physics validation additionally needs the gamma cluster rate (Fig. 14) or another independent Phi measurement to constrain q_dep(E).",
        ]
    )
    (OUT / "fig12_digitization_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
