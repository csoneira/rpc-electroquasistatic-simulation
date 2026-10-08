from __future__ import annotations

"""Field-dependent q(E) closure comparison for Mondal et al. 2022 GIF++.

This is the physically relevant follow-up to the constant-q baseline. It runs
existing repository q(E) closures self-consistently in the Mondal 2 mm planar
RPC geometry and maps the resulting effective gap voltage through the
independently digitized low-rate efficiency-vs-HV response.

No q(E) parameter is fitted to Mondal Fig. 11 in this script.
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

from mrpc_sim.model2d_nodal import RPC2DNodalTemporal
from mrpc_sim.rate_loading import deposited_charge_per_event_C
from scripts.validation.run_mondal_2022_gifpp import (
    APPLIED_HV_V,
    DATA,
    GAP_MM,
    HIT_RATES_HZ_CM2,
    RHO_OHM_M,
    fit_low_rate_efficiency,
    load_digitized,
    logistic_efficiency,
    minimal_planar_mesh,
    mondal_cfg,
)

OUT = ROOT / "results" / "validation" / "mondal_2022_gifpp"
OUT.mkdir(parents=True, exist_ok=True)

CLOSURES = {
    "lippmann_riegler_qEg_lut": "Lippmann-Riegler q(E,g) LUT (2 mm extrapolation)",
    "normalized_logistic": "Normalized logistic (historical generic closure)",
}


def cfg_for_closure(name: str) -> dict:
    cfg = deepcopy(mondal_cfg(APPLIED_HV_V, 1.0))
    cfg["rate_loading"]["deposited_charge_model"] = name
    if name == "normalized_logistic":
        # Independent historical normalization; deliberately not tuned to Fig. 11.
        cfg["rate_loading"]["reference_charge"] = {"source": "toy_avalanche"}
    elif name == "lippmann_riegler_qEg_lut":
        cfg["rate_loading"].setdefault("lippmann_riegler_qEg_lut", {})
    else:
        raise ValueError(name)
    return cfg


def stationary_newton(
    model: RPC2DNodalTemporal,
    V_seed: np.ndarray | None = None,
    *,
    tol_V: float = 1e-8,
    max_iter: int = 60,
) -> np.ndarray:
    """Solve G V = I_dep(V) with the production analytic source Jacobian.

    This is the dt->infinity counterpart of RPC2DNodalTemporal.implicit_step().
    The same residual sign convention, analytic deposition Jacobian and
    backtracking logic are used. A previous-rate solution can be supplied as a
    continuation seed.
    """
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
        accepted = False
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
                accepted = True
                break
            lam *= 0.5

        if not accepted:
            raise RuntimeError("stationary Newton line search failed")
        if np.max(np.abs(lam * delta)) < tol_V:
            return V

    raise RuntimeError("Mondal stationary Newton did not converge")


def solve_closure_curve(closure: str) -> list[dict]:
    """Rate continuation for one nonlinear q(E) closure."""
    cfg = cfg_for_closure(closure)
    x, z = minimal_planar_mesh()
    model = RPC2DNodalTemporal(x, z, "aligned", "disk", RHO_OHM_M, 0.0, cfg)
    V = stationary_newton(model)
    rows: list[dict] = []
    E0_V_m = APPLIED_HV_V / (GAP_MM * 1e-3)

    for rate in HIT_RATES_HZ_CM2:
        model.flux_Hz_cm2 = float(rate)
        V = stationary_newton(model, V_seed=V)
        E_gap_V_m = float(np.mean(np.abs(model.gap_effective_fields(V)[0])))
        ratio = E_gap_V_m / E0_V_m
        q_C = float(deposited_charge_per_event_C(np.asarray([ratio]), cfg)[0])
        Vgap = E_gap_V_m * GAP_MM * 1e-3
        rows.append(
            {
                "closure": closure,
                "rate_Hz_cm2": float(rate),
                "Vgap_V": float(Vgap),
                "E_kV_cm": float(E_gap_V_m / 1e5),
                "E_over_E0": float(ratio),
                "q_dep_pC": float(q_C / 1e-12),
                "deltaV_V": float(APPLIED_HV_V - Vgap),
            }
        )
    return rows


def main() -> None:
    hv = load_digitized(DATA / "efficiency_vs_hv.csv", ("hv_V", "efficiency_percent"))
    rate_data = load_digitized(DATA / "efficiency_vs_hit_rate.csv", ("hit_rate_Hz_cm2", "efficiency_percent"))
    if hv is None or rate_data is None:
        raise RuntimeError("Digitized Mondal Fig. 8 and Fig. 11 data are required")

    popt, _ = fit_low_rate_efficiency(hv)
    plateau, V50, width = map(float, popt)

    rows: list[dict] = []
    failures: list[str] = []
    for closure in CLOSURES:
        try:
            rows.extend(solve_closure_curve(closure))
        except RuntimeError as exc:
            failures.append(f"{closure}: {exc}")

    if not rows:
        raise RuntimeError("No field-dependent q(E) closure converged")

    df = pd.DataFrame(rows)
    df["predicted_efficiency_percent"] = logistic_efficiency(
        df["Vgap_V"].to_numpy(dtype=float), plateau, V50, width
    )
    df.to_csv(OUT / "field_dependent_qE_scan.csv", index=False)

    metrics = []
    measured_rate = rate_data["hit_rate_Hz_cm2"].to_numpy(dtype=float)
    measured_eff = rate_data["efficiency_percent"].to_numpy(dtype=float)
    for closure, label in CLOSURES.items():
        sub = df[df["closure"] == closure].sort_values("rate_Hz_cm2")
        if sub.empty or sub["rate_Hz_cm2"].max() < measured_rate.max():
            continue
        pred_eff = np.interp(
            measured_rate,
            sub["rate_Hz_cm2"].to_numpy(dtype=float),
            sub["predicted_efficiency_percent"].to_numpy(dtype=float),
        )
        rmse = float(np.sqrt(np.mean((pred_eff - measured_eff) ** 2)))
        metrics.append({"closure": closure, "label": label, "efficiency_RMSE_percent_points": rmse})
    pd.DataFrame(metrics).to_csv(OUT / "field_dependent_qE_metrics.csv", index=False)

    eff = measured_eff
    valid = (eff > 0.0) & (eff < 0.98 * plateau)
    inferred_V = np.full_like(eff, np.nan)
    ratio_eff = eff[valid] / (plateau - eff[valid])
    inferred_V[valid] = V50 + width * np.log(ratio_eff)
    total_electrode_thickness_cm = 0.4
    rho_ohm_cm = RHO_OHM_M / 1e-2
    inferred_q_pC = np.full_like(eff, np.nan)
    phi = measured_rate[valid]
    inferred_q_pC[valid] = (
        (APPLIED_HV_V - inferred_V[valid])
        / (phi * rho_ohm_cm * total_electrode_thickness_cm)
        / 1e-12
    )

    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    ax.scatter(measured_rate / 1000.0, measured_eff, s=48, label="Mondal Fig. 11 digitized", zorder=5)
    for closure, label in CLOSURES.items():
        sub = df[df["closure"] == closure]
        if not sub.empty:
            ax.plot(sub["rate_Hz_cm2"] / 1000.0, sub["predicted_efficiency_percent"], lw=2.1, label=label)
    ax.set_xlabel("Strip-hit rate [kHz/cm²]")
    ax.set_ylabel("Muon efficiency [%]")
    ax.set_title("Mondal 2022: field-dependent q(E) closures")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT / "efficiency_vs_rate_qE_closures.png", dpi=190)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    for closure, label in CLOSURES.items():
        sub = df[df["closure"] == closure]
        if not sub.empty:
            ax.plot(sub["rate_Hz_cm2"] / 1000.0, sub["Vgap_V"] / 1000.0, lw=2.1, label=label)
    ax.scatter(measured_rate[valid] / 1000.0, inferred_V[valid] / 1000.0, s=48, label="Veff inferred from Fig. 11", zorder=5)
    ax.set_xlabel("Strip-hit rate [kHz/cm²]")
    ax.set_ylabel("Effective gas-gap voltage [kV]")
    ax.set_title("Mondal 2022: inferred and simulated effective voltage")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT / "Veff_vs_rate_qE_closures.png", dpi=190)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    ax.scatter(
        (inferred_V[valid] / (GAP_MM * 1e-3)) / 1e5,
        inferred_q_pC[valid],
        s=48,
        label="Equivalent q inferred from Figs. 8+11",
        zorder=5,
    )
    for closure, label in CLOSURES.items():
        sub = df[df["closure"] == closure].sort_values("E_kV_cm")
        if not sub.empty:
            ax.plot(sub["E_kV_cm"], sub["q_dep_pC"], lw=2.1, label=label)
    ax.set_xlabel("Effective gap field [kV/cm]")
    ax.set_ylabel("Deposited charge [pC / proxy event]")
    ax.set_title("Mondal 2022: q(E) closure comparison")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT / "qE_closure_vs_inferred_equivalent_charge.png", dpi=190)
    plt.close(fig)

    lines = [
        "Mondal 2022 field-dependent q(E) closure comparison",
        "No closure parameter fitted to Fig. 11.",
        "",
    ]
    for row in metrics:
        lines.append(f"{row['closure']}: efficiency RMSE = {row['efficiency_RMSE_percent_points']:.4f} percentage points")
    if failures:
        lines.extend(["", "Nonlinear solve failures:", *failures])
    lines.extend([
        "",
        "Caveats:",
        "- Lippmann-Riegler q(E,g) at 2 mm is a provisional extrapolation from native 0.1-0.3 mm source curves.",
        "- normalized_logistic is a historical generic closure with toy-avalanche normalization, not Mondal-calibrated.",
        "- ALICE 250 um empirical closure is intentionally excluded as chamber-specific to a very different MRPC geometry.",
        "- tabulated is not a physical model until an external table is supplied.",
    ])
    (OUT / "field_dependent_qE_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
