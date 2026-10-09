from __future__ import annotations

"""Mondal 2022 GIF++ planar RPC rate-loading validation scaffold.

Primary source:
M. Mondal et al., NIM A 1025 (2022) 166042, arXiv:2201.00661.

The paper's strip-hit rate is used only as a proxy for the event rate entering
j = Phi*q_dep. Because the paper does not provide an unconditional deposited
charge per actual RPC event, this first stage scans explicit constant-q values.

If digitized Fig. 8 and Fig. 11 CSV files are present, the script also fits the
low-rate efficiency-vs-HV response and produces forward/inverse comparison
plots. It never fits q_dep to the efficiency-vs-rate data.
"""

from copy import deepcopy
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from scipy.sparse.linalg import spsolve

from mrpc_sim.config import load_config
from mrpc_sim.model2d_nodal import RPC2DNodalTemporal


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "validation" / "mondal_2022_gifpp"
DATA = ROOT / "data" / "mondal_2022"
OUT.mkdir(parents=True, exist_ok=True)

# Directly reported experimental geometry/material values.
GAP_MM = 2.0
ELECTRODE_THICKNESS_MM = 2.0
RHO_OHM_CM = 4.0e10
RHO_OHM_M = RHO_OHM_CM * 1.0e-2
CHAMBER_WIDTH_M = 0.30
CHAMBER_DEPTH_M = 0.30
APPLIED_HV_V = 9500.0

# Fig. 11 spans roughly 5-15 kHz/cm2. A dense grid is cheap in this planar
# minimal mesh and makes later response mapping smooth.
HIT_RATES_HZ_CM2 = np.arange(0.0, 15_000.0 + 250.0, 250.0)

# Explicit sensitivity values. These are hypotheses, not fitted results.
Q_P_CANDIDATES_PC = np.array([0.5, 1.0, 2.0, 4.0, 6.0, 10.0])


def mondal_cfg(hv_V: float, q_pC: float) -> dict:
    cfg = deepcopy(load_config(ROOT / "configs" / "default.json"))
    cfg["geometry"].update(
        {
            "n_gaps": 1,
            "gap_mm": GAP_MM,
            "glass_thickness_mm": ELECTRODE_THICKNESS_MM,
            "spacer_width_mm": 0.0,
            "domain_mm": CHAMBER_WIDTH_M * 1000.0,
            "aligned_offset_mm": 1000.0,
            "stagger_offsets_mm": [1000.0],
        }
    )
    cfg["electrical"].update(
        {
            "voltage_per_gap_V": float(hv_V),
            # Stationary rate-loading validation: isolate electrode Ohmic drop.
            # The paper reports dark current separately; it is not folded into
            # the avalanche source or represented by a guessed gas conductivity.
            "sigma_gas_S_m": 0.0,
            "sigma_spacer_S_m": 0.0,
        }
    )
    cfg["rate_loading"]["deposited_charge_model"] = "constant"
    cfg["rate_loading"]["reference_charge"] = {
        "source": "fixed_pC",
        "value_pC": float(q_pC),
    }
    return cfg


def minimal_planar_mesh() -> tuple[np.ndarray, np.ndarray]:
    """Exact planar stack: electrode / gas / electrode, no spacers."""
    x = np.array([0.0, 0.5 * CHAMBER_WIDTH_M, CHAMBER_WIDTH_M])
    t = ELECTRODE_THICKNESS_MM * 1e-3
    g = GAP_MM * 1e-3
    z = np.array([0.0, t, t + g, 2.0 * t + g])
    return x, z


def steady_state(model: RPC2DNodalTemporal, tol_V: float = 1e-11) -> np.ndarray:
    """Solve the production stationary source problem by fixed-point iteration.

    For the constant-q scan used here the source magnitude is field-independent;
    this iteration still calls model.source_vector() so source orientation and
    interface bookkeeping remain exactly those of the production model.
    """
    vf = spsolve(model.Gff, -model.Gfb @ model.fixed_V)
    V = model.full_from_free(vf)

    for _ in range(100):
        I, _ = model.source_vector(V)
        rhs = I[model.free_idx] - model.Gfb @ model.fixed_V
        vf_new = spsolve(model.Gff, rhs)
        Vnew = model.full_from_free(vf_new)
        if np.max(np.abs(Vnew - V)) < tol_V:
            return Vnew
        V = Vnew
    raise RuntimeError("Mondal stationary fixed point did not converge")


def solve_rate_point(rate_Hz_cm2: float, q_pC: float) -> dict:
    cfg = mondal_cfg(APPLIED_HV_V, q_pC)
    x, z = minimal_planar_mesh()
    model = RPC2DNodalTemporal(
        x,
        z,
        "aligned",
        "disk",
        RHO_OHM_M,
        float(rate_Hz_cm2),
        cfg,
    )
    V = steady_state(model)

    E_gap_V_m = float(np.mean(np.abs(model.gap_effective_fields(V)[0])))
    V_gap_V = E_gap_V_m * GAP_MM * 1e-3
    E0_V_m = APPLIED_HV_V / (GAP_MM * 1e-3)

    # Closed-form planar Ohmic expectation from Mondal Eq. (1).
    j_A_cm2 = float(rate_Hz_cm2) * float(q_pC) * 1e-12
    total_electrode_thickness_cm = 2.0 * ELECTRODE_THICKNESS_MM * 0.1
    deltaV_ohmic_V = j_A_cm2 * RHO_OHM_CM * total_electrode_thickness_cm

    return {
        "strip_hit_rate_proxy_Hz_cm2": float(rate_Hz_cm2),
        "q_dep_pC_per_proxy_event": float(q_pC),
        "applied_HV_V": APPLIED_HV_V,
        "V_gap_EQS_V": V_gap_V,
        "deltaV_EQS_V": APPLIED_HV_V - V_gap_V,
        "E_gap_EQS_kV_cm": E_gap_V_m / 1e5,
        "E_over_E0": E_gap_V_m / E0_V_m,
        "j_dep_A_cm2": j_A_cm2,
        "deltaV_Mondal_eq1_V": deltaV_ohmic_V,
        "deltaV_EQS_minus_eq1_V": (APPLIED_HV_V - V_gap_V) - deltaV_ohmic_V,
    }


def run_electrical_scan() -> pd.DataFrame:
    rows = [
        solve_rate_point(rate, q)
        for q in Q_P_CANDIDATES_PC
        for rate in HIT_RATES_HZ_CM2
    ]
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "constant_q_voltage_rate_scan.csv", index=False)

    # Quantitative regression check against the paper's own Ohmic limiting law.
    max_abs = float(np.max(np.abs(df["deltaV_EQS_minus_eq1_V"])))
    (OUT / "electrical_scan_summary.txt").write_text(
        "\n".join(
            [
                "Mondal 2022 GIF++ constant-q EQS sensitivity scan",
                f"applied HV = {APPLIED_HV_V:.1f} V",
                f"gap = {GAP_MM:.3f} mm",
                f"electrode thickness = {ELECTRODE_THICKNESS_MM:.3f} mm each",
                f"rho = {RHO_OHM_CM:.6e} ohm cm",
                "event-rate coordinate = measured strip-hit rate used as a proxy",
                "q_dep values are explicit sensitivity hypotheses, not fitted",
                f"max |deltaV_EQS - Mondal Eq.(1)| = {max_abs:.6e} V",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    fig, ax = plt.subplots(figsize=(8.0, 5.4))
    for q in Q_P_CANDIDATES_PC:
        sub = df[np.isclose(df["q_dep_pC_per_proxy_event"], q)]
        ax.plot(
            sub["strip_hit_rate_proxy_Hz_cm2"] / 1000.0,
            sub["V_gap_EQS_V"] / 1000.0,
            label=f"{q:g} pC/proxy event",
        )
    ax.set_xlabel("Strip-hit rate used as event-rate proxy [kHz/cm²]")
    ax.set_ylabel("Effective gas-gap voltage [kV]")
    ax.set_title("Mondal 2022 geometry: EQS voltage loss vs rate")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT / "Vgap_vs_hit_rate_q_sensitivity.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.0, 5.4))
    for q in Q_P_CANDIDATES_PC:
        sub = df[np.isclose(df["q_dep_pC_per_proxy_event"], q)]
        ax.plot(
            sub["strip_hit_rate_proxy_Hz_cm2"] / 1000.0,
            sub["E_over_E0"],
            label=f"{q:g} pC/proxy event",
        )
    ax.set_xlabel("Strip-hit rate used as event-rate proxy [kHz/cm²]")
    ax.set_ylabel("E_eff / E0")
    ax.set_title("Mondal 2022 geometry: effective field vs rate")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT / "EoverE0_vs_hit_rate_q_sensitivity.png", dpi=180)
    plt.close(fig)
    return df


def logistic_efficiency(V: np.ndarray, plateau: float, V50: float, width: float) -> np.ndarray:
    z = np.clip((np.asarray(V, dtype=float) - V50) / width, -80.0, 80.0)
    return plateau / (1.0 + np.exp(-z))


def load_digitized(path: Path, required: tuple[str, ...]) -> pd.DataFrame | None:
    if not path.exists():
        return None
    df = pd.read_csv(path)
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"{path} missing columns {missing}")
    if len(df) < 4:
        raise ValueError(f"{path} needs at least four digitized points")
    return df.sort_values(required[0]).reset_index(drop=True)


def fit_low_rate_efficiency(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    V = df["hv_V"].to_numpy(dtype=float)
    eff = df["efficiency_percent"].to_numpy(dtype=float)

    sigma = None
    if "efficiency_uncertainty_percent" in df:
        s = pd.to_numeric(df["efficiency_uncertainty_percent"], errors="coerce").to_numpy()
        if np.all(np.isfinite(s)) and np.all(s > 0):
            sigma = s

    p0 = [min(100.0, max(eff) + 1.0), float(np.median(V)), 120.0]
    bounds = ([80.0, min(V) - 1000.0, 10.0], [100.5, max(V) + 1000.0, 1500.0])
    popt, pcov = curve_fit(
        logistic_efficiency,
        V,
        eff,
        p0=p0,
        sigma=sigma,
        absolute_sigma=sigma is not None,
        bounds=bounds,
        maxfev=50_000,
    )
    return popt, pcov


def experimental_response_analysis(scan: pd.DataFrame) -> bool:
    hv_data = load_digitized(
        DATA / "efficiency_vs_hv.csv",
        ("hv_V", "efficiency_percent"),
    )
    rate_data = load_digitized(
        DATA / "efficiency_vs_hit_rate.csv",
        ("hit_rate_Hz_cm2", "efficiency_percent"),
    )
    if hv_data is None or rate_data is None:
        (OUT / "DIGITIZATION_NEEDED.txt").write_text(
            "Quantitative experimental comparison not run.\n"
            "Please provide:\n"
            "  data/mondal_2022/efficiency_vs_hv.csv   (Mondal Fig. 8)\n"
            "  data/mondal_2022/efficiency_vs_hit_rate.csv   (Mondal Fig. 11)\n"
            "See data/mondal_2022/README.md for columns and units.\n",
            encoding="utf-8",
        )
        return False

    popt, pcov = fit_low_rate_efficiency(hv_data)
    plateau, V50, width = map(float, popt)

    Vfine = np.linspace(hv_data["hv_V"].min(), hv_data["hv_V"].max(), 600)
    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    ax.scatter(hv_data["hv_V"] / 1000.0, hv_data["efficiency_percent"], label="Mondal Fig. 8 digitized")
    ax.plot(Vfine / 1000.0, logistic_efficiency(Vfine, *popt), label="3-parameter logistic response")
    ax.set_xlabel("Applied/effective gap voltage at low rate [kV]")
    ax.set_ylabel("Muon efficiency [%]")
    ax.set_title("Mondal 2022 low-rate detector response")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "efficiency_vs_hv_fit.png", dpi=180)
    plt.close(fig)

    # Forward validation: model Vgap -> independent experimental epsilon(V).
    fig, ax = plt.subplots(figsize=(8.0, 5.5))
    ax.scatter(
        rate_data["hit_rate_Hz_cm2"] / 1000.0,
        rate_data["efficiency_percent"],
        label="Mondal Fig. 11 measured",
        zorder=5,
    )
    forward_rows = []
    for q in Q_P_CANDIDATES_PC:
        sub = scan[np.isclose(scan["q_dep_pC_per_proxy_event"], q)].copy()
        pred = logistic_efficiency(sub["V_gap_EQS_V"].to_numpy(), *popt)
        ax.plot(
            sub["strip_hit_rate_proxy_Hz_cm2"] / 1000.0,
            pred,
            label=f"EQS -> ε(V), q={q:g} pC",
        )
        for rate, Vgap, eff_pred in zip(
            sub["strip_hit_rate_proxy_Hz_cm2"], sub["V_gap_EQS_V"], pred
        ):
            forward_rows.append(
                {
                    "hit_rate_Hz_cm2": rate,
                    "q_dep_pC_per_proxy_event": q,
                    "V_gap_EQS_V": Vgap,
                    "predicted_efficiency_percent": eff_pred,
                }
            )
    pd.DataFrame(forward_rows).to_csv(OUT / "predicted_efficiency_vs_rate.csv", index=False)
    ax.set_xlabel("Strip-hit rate [kHz/cm²]")
    ax.set_ylabel("Muon efficiency [%]")
    ax.set_title("Mondal 2022: measured rate loss vs EQS forward prediction")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8.0)
    fig.tight_layout()
    fig.savefig(OUT / "efficiency_vs_hit_rate_validation.png", dpi=180)
    plt.close(fig)

    # Inverse diagnostic. Reject plateau points where inversion is ill-conditioned.
    eff = rate_data["efficiency_percent"].to_numpy(dtype=float)
    valid = (eff > 0.0) & (eff < 0.98 * plateau)
    inferred_V = np.full_like(eff, np.nan)
    ratio = eff[valid] / (plateau - eff[valid])
    inferred_V[valid] = V50 + width * np.log(ratio)

    inverse = rate_data.copy()
    inverse["V_eff_inferred_V"] = inferred_V
    inverse["inverse_valid"] = valid
    inverse.to_csv(OUT / "inferred_effective_voltage_from_efficiency.csv", index=False)

    fig, ax = plt.subplots(figsize=(8.0, 5.5))
    ax.scatter(
        rate_data.loc[valid, "hit_rate_Hz_cm2"] / 1000.0,
        inferred_V[valid] / 1000.0,
        label="V_eff inferred from measured efficiency",
        zorder=5,
    )
    for q in Q_P_CANDIDATES_PC:
        sub = scan[np.isclose(scan["q_dep_pC_per_proxy_event"], q)]
        ax.plot(
            sub["strip_hit_rate_proxy_Hz_cm2"] / 1000.0,
            sub["V_gap_EQS_V"] / 1000.0,
            label=f"EQS q={q:g} pC",
        )
    ax.set_xlabel("Strip-hit rate [kHz/cm²]")
    ax.set_ylabel("Effective gas-gap voltage [kV]")
    ax.set_title("Mondal 2022: efficiency-inferred voltage vs EQS")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8.0)
    fig.tight_layout()
    fig.savefig(OUT / "inferred_Veff_vs_EQS.png", dpi=180)
    plt.close(fig)

    perr = np.sqrt(np.diag(pcov))
    (OUT / "efficiency_response_fit.txt").write_text(
        "\n".join(
            [
                "epsilon(V) = plateau / (1 + exp(-(V-V50)/width))",
                f"plateau_percent = {plateau:.8g} +/- {perr[0]:.3g}",
                f"V50_V = {V50:.8g} +/- {perr[1]:.3g}",
                f"width_V = {width:.8g} +/- {perr[2]:.3g}",
                "Inverse points require efficiency < 0.98*plateau.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return True


def main() -> None:
    scan = run_electrical_scan()
    have_data = experimental_response_analysis(scan)
    print(OUT)
    print(f"experimental digitized-data comparison executed: {have_data}")


if __name__ == "__main__":
    main()
