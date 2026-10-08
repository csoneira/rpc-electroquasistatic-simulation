from __future__ import annotations

"""Independent-current-anchored Mondal 2022 GIF++ validation.

The source coordinate in this study is the *incident photon flux*, not the
strip-hit-rate proxy.  The absolute source-current normalization is fixed by an
independent GIF++ measurement for the same RPC-P3 chamber:

    j_HV = 16.7 nA/cm2 at Va = 9.9 kV and Phi_gamma ~= 403 kHz/cm2.

That point defines the unconditional effective charge per incident gamma.  The
field dependence is taken from the repository's provisional Lippmann-Riegler
q(E,g) LUT at g=2 mm, with one multiplicative normalization fixed by the
current measurement.  No efficiency-vs-rate point is used to tune the source.

The resulting 9.5 kV EQS prediction is passed through the independently
measured low-rate epsilon(V) response and compared with the digitized Fig. 11
efficiencies.  The association between the eight Fig. 11 points and the eight
published photon-flux settings is an ordered-attenuator pairing assumption and
is written explicitly to the output table.
"""

from copy import deepcopy
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.sparse.linalg import spsolve

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mrpc_sim.lippmann_riegler_lut import charge_pC
from mrpc_sim.model2d_nodal import RPC2DNodalTemporal
from mrpc_sim.rate_loading import (
    deposited_charge_per_event_C,
    register_deposited_charge_model,
)
from scripts.validation.run_mondal_2022_gifpp import (
    APPLIED_HV_V,
    DATA,
    ELECTRODE_THICKNESS_MM,
    GAP_MM,
    RHO_OHM_CM,
    RHO_OHM_M,
    fit_low_rate_efficiency,
    load_digitized,
    logistic_efficiency,
    minimal_planar_mesh,
    mondal_cfg,
)

OUT = ROOT / "results" / "validation" / "mondal_2022_gifpp"
OUT.mkdir(parents=True, exist_ok=True)

GAMMA_FLUX_KHZ_CM2 = np.asarray([18.0, 40.0, 59.0, 87.0, 128.0, 187.0, 275.0, 403.0])
GAMMA_FLUX_HZ_CM2 = GAMMA_FLUX_KHZ_CM2 * 1000.0

ANCHOR_HV_V = 9900.0
ANCHOR_GAMMA_FLUX_HZ_CM2 = 403_000.0
ANCHOR_CURRENT_DENSITY_A_CM2 = 16.7e-9
TOTAL_ELECTRODE_THICKNESS_CM = 2.0 * ELECTRODE_THICKNESS_MM * 0.1
GAP_CM = GAP_MM * 0.1

# Use the full reported current, rather than subtracting dark/muon contributions,
# so the inferred photon-source current is deliberately conservative (maximal).
Q_GAMMA_ANCHOR_PC = (
    ANCHOR_CURRENT_DENSITY_A_CM2 / ANCHOR_GAMMA_FLUX_HZ_CM2 * 1e12
)
ANCHOR_DELTA_V_V = (
    ANCHOR_CURRENT_DENSITY_A_CM2 * RHO_OHM_CM * TOTAL_ELECTRODE_THICKNESS_CM
)
ANCHOR_VGAP_V = ANCHOR_HV_V - ANCHOR_DELTA_V_V
ANCHOR_E_KV_CM = ANCHOR_VGAP_V / GAP_CM / 1000.0
LR_Q_AT_ANCHOR_PC = float(
    np.asarray(charge_pC(np.asarray([ANCHOR_E_KV_CM]), GAP_MM)).reshape(-1)[0]
)
LR_CURRENT_NORMALIZATION = Q_GAMMA_ANCHOR_PC / LR_Q_AT_ANCHOR_PC

CUSTOM_CLOSURE = "mondal_current_anchored_lr_gamma"


def _current_anchored_lr_charge(E_over_E0: np.ndarray, cfg: dict) -> np.ndarray:
    ratio = np.asarray(E_over_E0, dtype=float)
    gap_mm = float(cfg["geometry"]["gap_mm"])
    voltage_per_gap = float(cfg["electrical"]["voltage_per_gap_V"])
    E0_kV_cm = voltage_per_gap / (gap_mm * 1e-3) / 1e5
    E_kV_cm = np.maximum(ratio, 0.0) * E0_kV_cm
    return LR_CURRENT_NORMALIZATION * charge_pC(E_kV_cm, gap_mm) * 1e-12


register_deposited_charge_model(CUSTOM_CLOSURE, _current_anchored_lr_charge)


def cfg_current_anchored(hv_V: float) -> dict:
    cfg = deepcopy(mondal_cfg(hv_V, 1.0))
    cfg["rate_loading"]["deposited_charge_model"] = CUSTOM_CLOSURE
    return cfg


def stationary_newton(
    model: RPC2DNodalTemporal,
    V_seed: np.ndarray | None = None,
    *,
    tol_V: float = 1e-8,
    max_iter: int = 60,
) -> np.ndarray:
    """Stationary production EQS solve with analytic source Jacobian/backtracking."""
    if V_seed is None:
        vf0 = spsolve(model.Gff, -model.Gfb @ model.fixed_V)
        V = model.full_from_free(vf0)
    else:
        V = np.asarray(V_seed, dtype=float).copy()
        V[model.fixed_idx] = model.fixed_V

    for _ in range(max_iter):
        vf = V[model.free_idx]
        deposition = model.deposition_result(V)
        I = deposition.current_A
        F = model.Gff @ vf + model.Gfb @ model.fixed_V - I[model.free_idx]
        J = model.Gff + model._source_jac(V, deposition)
        delta = spsolve(J, -F)
        if np.max(np.abs(delta)) < tol_V:
            return V

        old = float(np.max(np.abs(F)))
        lam = 1.0
        for _ in range(14):
            trial = V.copy()
            trial[model.free_idx] = vf + lam * delta
            trial[model.fixed_idx] = model.fixed_V
            It, _ = model.source_vector(trial)
            Ft = (
                model.Gff @ trial[model.free_idx]
                + model.Gfb @ model.fixed_V
                - It[model.free_idx]
            )
            if np.max(np.abs(Ft)) <= old or lam <= 1.0 / 8192.0:
                V = trial
                break
            lam *= 0.5
        else:
            raise RuntimeError("stationary Newton line search failed")

        if np.max(np.abs(lam * delta)) < tol_V:
            return V

    raise RuntimeError("Mondal current-anchored stationary Newton did not converge")


def run_gamma_curve() -> pd.DataFrame:
    cfg = cfg_current_anchored(APPLIED_HV_V)
    x, z = minimal_planar_mesh()
    model = RPC2DNodalTemporal(x, z, "aligned", "disk", RHO_OHM_M, 0.0, cfg)
    V = stationary_newton(model)
    E0_V_m = APPLIED_HV_V / (GAP_MM * 1e-3)
    rows: list[dict] = []

    rates = np.concatenate(([0.0], GAMMA_FLUX_HZ_CM2))
    for rate in rates:
        model.flux_Hz_cm2 = float(rate)
        V = stationary_newton(model, V_seed=V)
        E_gap_V_m = float(np.mean(np.abs(model.gap_effective_fields(V)[0])))
        ratio = E_gap_V_m / E0_V_m
        q_C = float(deposited_charge_per_event_C(np.asarray([ratio]), cfg)[0])
        Vgap = E_gap_V_m * GAP_MM * 1e-3
        j_A_cm2 = float(rate) * q_C
        rows.append(
            {
                "photon_flux_Hz_cm2": float(rate),
                "Vgap_EQS_V": float(Vgap),
                "deltaV_EQS_V": float(APPLIED_HV_V - Vgap),
                "E_gap_kV_cm": float(E_gap_V_m / 1e5),
                "E_over_E0": float(ratio),
                "q_eff_pC_per_incident_gamma": float(q_C / 1e-12),
                "predicted_current_density_nA_cm2": float(j_A_cm2 * 1e9),
            }
        )
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "current_anchored_gamma_qE_scan.csv", index=False)
    return df


def main() -> None:
    hv = load_digitized(DATA / "efficiency_vs_hv.csv", ("hv_V", "efficiency_percent"))
    rate_data = load_digitized(
        DATA / "efficiency_vs_hit_rate.csv",
        ("hit_rate_Hz_cm2", "efficiency_percent"),
    )
    if hv is None or rate_data is None:
        raise RuntimeError("Digitized Mondal Fig. 8 and Fig. 11 data are required")
    if len(rate_data) != len(GAMMA_FLUX_HZ_CM2):
        raise RuntimeError("Expected eight Fig. 11 points for eight published photon-flux settings")

    popt, _ = fit_low_rate_efficiency(hv)
    plateau, V50, width = map(float, popt)
    scan = run_gamma_curve()
    simulated = scan[scan["photon_flux_Hz_cm2"] > 0.0].copy().reset_index(drop=True)
    simulated["predicted_efficiency_percent"] = logistic_efficiency(
        simulated["Vgap_EQS_V"].to_numpy(dtype=float), plateau, V50, width
    )

    measured = rate_data.sort_values("hit_rate_Hz_cm2").reset_index(drop=True).copy()
    measured["photon_flux_Hz_cm2_ordered_pairing"] = GAMMA_FLUX_HZ_CM2
    measured["pairing_status"] = "inferred ordered pairing of common eight attenuation settings"

    eff = measured["efficiency_percent"].to_numpy(dtype=float)
    valid = (eff > 0.0) & (eff < 0.98 * plateau)
    inferred_V = np.full_like(eff, np.nan)
    ratio_eff = eff[valid] / (plateau - eff[valid])
    inferred_V[valid] = V50 + width * np.log(ratio_eff)
    measured["Veff_inferred_from_efficiency_V"] = inferred_V

    required_deltaV = APPLIED_HV_V - inferred_V
    required_j_A_cm2 = required_deltaV / (RHO_OHM_CM * TOTAL_ELECTRODE_THICKNESS_CM)
    measured["current_density_required_by_field_sag_nA_cm2"] = required_j_A_cm2 * 1e9
    measured["current_anchored_predicted_efficiency_percent"] = simulated[
        "predicted_efficiency_percent"
    ].to_numpy(dtype=float)
    measured["current_anchored_predicted_Vgap_V"] = simulated["Vgap_EQS_V"].to_numpy(dtype=float)
    measured["current_anchored_predicted_current_density_nA_cm2"] = simulated[
        "predicted_current_density_nA_cm2"
    ].to_numpy(dtype=float)
    measured.to_csv(OUT / "current_anchored_gamma_comparison.csv", index=False)

    rmse = float(
        np.sqrt(
            np.mean(
                (
                    simulated["predicted_efficiency_percent"].to_numpy(dtype=float)
                    - measured["efficiency_percent"].to_numpy(dtype=float)
                )
                ** 2
            )
        )
    )

    high_i = len(measured) - 1
    high_inferred_V = float(inferred_V[high_i])
    high_required_deltaV = APPLIED_HV_V - high_inferred_V
    rho_required_if_j_anchor = high_required_deltaV / (
        ANCHOR_CURRENT_DENSITY_A_CM2 * TOTAL_ELECTRODE_THICKNESS_CM
    )

    # Figure 1: primary forward validation on incident-gamma flux.
    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    ax.scatter(
        GAMMA_FLUX_KHZ_CM2,
        measured["efficiency_percent"],
        s=52,
        label="Mondal Fig. 11 efficiency (ordered attenuation pairing)",
        zorder=5,
    )
    ax.plot(
        GAMMA_FLUX_KHZ_CM2,
        simulated["predicted_efficiency_percent"],
        lw=2.2,
        marker="o",
        label="EQS + current-anchored Lippmann-Riegler q(E) shape",
    )
    ax.set_xlabel("Incident photon flux [kHz/cm²]")
    ax.set_ylabel("Muon efficiency [%]")
    ax.set_title("Mondal 2022: independent-current-anchored forward prediction")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT / "current_anchored_efficiency_vs_gamma_flux.png", dpi=190)
    plt.close(fig)

    # Figure 2: voltage inferred from efficiency vs independent EQS prediction.
    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    ax.scatter(
        GAMMA_FLUX_KHZ_CM2[valid],
        inferred_V[valid] / 1000.0,
        s=52,
        label="Veff inferred from Figs. 8 + 11",
        zorder=5,
    )
    ax.plot(
        GAMMA_FLUX_KHZ_CM2,
        simulated["Vgap_EQS_V"] / 1000.0,
        lw=2.2,
        marker="o",
        label="Current-anchored EQS prediction",
    )
    ax.set_xlabel("Incident photon flux [kHz/cm²]")
    ax.set_ylabel("Effective gas-gap voltage [kV]")
    ax.set_title("Mondal 2022: field sag inferred from efficiency vs current-anchored EQS")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "current_anchored_Veff_vs_gamma_flux.png", dpi=190)
    plt.close(fig)

    # Figure 3: current density required by a field-only interpretation.
    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    ax.scatter(
        GAMMA_FLUX_KHZ_CM2[valid],
        required_j_A_cm2[valid] * 1e9,
        s=52,
        label="Current required if efficiency loss is entirely Ohmic field sag",
        zorder=5,
    )
    ax.plot(
        GAMMA_FLUX_KHZ_CM2,
        simulated["predicted_current_density_nA_cm2"],
        lw=2.2,
        marker="o",
        label="Current-anchored q(E) prediction at 9.5 kV",
    )
    ax.scatter(
        [ANCHOR_GAMMA_FLUX_HZ_CM2 / 1000.0],
        [ANCHOR_CURRENT_DENSITY_A_CM2 * 1e9],
        marker="*",
        s=150,
        label="Measured current anchor: 9.9 kV",
        zorder=6,
    )
    ax.set_xlabel("Incident photon flux [kHz/cm²]")
    ax.set_ylabel("Current density [nA/cm²]")
    ax.set_title("Mondal 2022: measured/predicted current vs field-sag requirement")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8.2)
    fig.tight_layout()
    fig.savefig(OUT / "current_density_field_sag_consistency.png", dpi=190)
    plt.close(fig)

    # Figure 4: the independently normalized gamma-source q(E) closure.
    E_plot = np.linspace(35.0, 52.0, 300)
    q_lr_raw = np.asarray(charge_pC(E_plot, GAP_MM), dtype=float)
    q_scaled = LR_CURRENT_NORMALIZATION * q_lr_raw
    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    ax.plot(E_plot, q_lr_raw, lw=1.8, ls="--", label="Repository Lippmann-Riegler 2 mm extrapolation")
    ax.plot(E_plot, q_scaled, lw=2.2, label="Same q(E) shape, normalized by GIF++ current")
    ax.scatter([ANCHOR_E_KV_CM], [Q_GAMMA_ANCHOR_PC], s=60, label="Independent current anchor", zorder=5)
    ax.set_xlabel("Effective gap field [kV/cm]")
    ax.set_ylabel("Effective source charge [pC / incident gamma]")
    ax.set_title("Mondal RPC-P3: current-anchored incident-gamma q(E) closure")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8.4)
    fig.tight_layout()
    fig.savefig(OUT / "current_anchored_gamma_qE.png", dpi=190)
    plt.close(fig)

    lines = [
        "Mondal 2022 current-anchored incident-gamma validation",
        "",
        "Independent source anchor (not fitted to Fig. 11):",
        f"  measured current density = {ANCHOR_CURRENT_DENSITY_A_CM2*1e9:.6g} nA/cm2",
        f"  anchor applied HV = {ANCHOR_HV_V:.6g} V",
        f"  incident photon flux = {ANCHOR_GAMMA_FLUX_HZ_CM2/1000.0:.6g} kHz/cm2",
        f"  unconditional effective q = {Q_GAMMA_ANCHOR_PC:.6g} pC/incident gamma",
        f"  nominal-rho Ohmic drop at anchor = {ANCHOR_DELTA_V_V:.6g} V",
        f"  inferred anchor effective field = {ANCHOR_E_KV_CM:.6g} kV/cm",
        f"  raw LR 2 mm q at anchor field = {LR_Q_AT_ANCHOR_PC:.6g} pC",
        f"  LR-shape normalization factor = {LR_CURRENT_NORMALIZATION:.6g}",
        "",
        "9.5 kV forward comparison:",
        f"  efficiency RMSE = {rmse:.6g} percentage points",
        f"  highest-flux predicted Vgap = {float(simulated.iloc[-1]['Vgap_EQS_V']):.6g} V",
        f"  highest-flux predicted efficiency = {float(simulated.iloc[-1]['predicted_efficiency_percent']):.6g} %",
        f"  highest-flux measured efficiency = {float(measured.iloc[-1]['efficiency_percent']):.6g} %",
        f"  highest-flux efficiency-inferred Veff = {high_inferred_V:.6g} V",
        f"  rho required to produce that inferred drop with j=16.7 nA/cm2 = {rho_required_if_j_anchor:.6e} ohm cm",
        f"  reported nominal rho = {RHO_OHM_CM:.6e} ohm cm",
        "",
        "Interpretation/caveats:",
        "- The 16.7 nA/cm2 point is the total reported chamber current under the highest photon irradiation at 9.9 kV; using all of it as photon-induced current maximizes the electrical sag and is therefore conservative.",
        "- The LR 2 mm q(E) branch is a provisional gap extrapolation; only its field-dependence shape is used after independent current normalization.",
        "- The eight Fig. 11 efficiencies are paired to the eight published photon-flux settings by common monotonic attenuation order; this pairing is inferred, not directly tabulated in the publication.",
        "- Fig. 11 efficiency is an electronics-level observable with a 50 fC threshold and self-triggered bandwidth constraints; a mismatch with field-only EQS does not by itself falsify the EQS electrical model.",
    ]
    (OUT / "current_anchored_gamma_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
