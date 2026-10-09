from __future__ import annotations

"""Reproduce the high-rate staggered-MRPC status demonstration.

This is intentionally a bridge between the validated planar Lippmann-Riegler
closure and the heterogeneous multigap geometry that motivates this project.
It is a demonstration configuration, not a calibrated prediction for a specific
built chamber.

All detector evolution uses the canonical phase-space executor. This file owns
only the case definition and downstream analysis/plotting.
"""

from copy import deepcopy
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from mrpc_analysis.metrics import temporal_history_dataframe
from mrpc_sim.config import load_config
from mrpc_sim.rate_loading import deposited_charge_per_event_C
from mrpc_sim.simulation import (
    FixedTimeStop,
    PhaseSpaceRegion,
    RecordingPolicy,
    WorldRPCSpec,
    execute_region,
)


ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "configs" / "lippmann_like_staggered_mrpc_demo.json"
REFERENCE = (
    ROOT
    / "docs"
    / "publication"
    / "reference_data"
    / "lippmann_riegler_2004_fig11a_digitized.csv"
)
OUT_DATA = ROOT / "docs" / "publication" / "status_data"
OUT_FIG = ROOT / "docs" / "publication" / "status_figures"

FLUXES_HZ_CM2 = (300.0, 10_000.0)
RHO_OHM_CM = 1.0e12
END_TIME_S = 120.0
PRESSURE_MICRO_MBAR = 970.0
PRESSURE_RATE_MBAR = 1013.0
CHECKPOINTS = (0.0, 1.0, 3.0, 10.0, 30.0, 60.0, END_TIME_S)


def configure_lippmann_q_of_e(cfg: dict) -> dict:
    """Inject the pressure-mapped 0.3 mm Lippmann-Riegler q(E) table."""
    raw = np.genfromtxt(REFERENCE, delimiter=",", names=True)
    sel = np.isclose(raw["gap_mm"], 0.3)
    field_970_kV_mm = raw["field_kV_per_mm"][sel]
    q_pC = raw["mean_total_signal_charge_pC"][sel]

    # Equal reduced field E/p:
    # E_970 / 970 = E_1013 / 1013.
    field_1013_kV_mm = field_970_kV_mm * (
        PRESSURE_RATE_MBAR / PRESSURE_MICRO_MBAR
    )
    E0_kV_mm = (
        float(cfg["electrical"]["voltage_per_gap_V"])
        / float(cfg["geometry"]["gap_mm"])
        / 1000.0
    )
    cfg["rate_loading"]["deposited_charge_model"] = "tabulated"
    cfg["rate_loading"]["tabulated"] = {
        "E_over_E0": (field_1013_kV_mm / E0_kV_mm).tolist(),
        "q_pC": q_pC.tolist(),
    }
    return cfg


def final_metrics(result, flux: float) -> list[dict]:
    model = result.model
    E_V_m = np.abs(model.gap_effective_fields(result.V))
    E_kV_cm = E_V_m / 1e5
    q_pC = deposited_charge_per_event_C(E_V_m / model.E0, model.cfg) * 1e12
    rows = []
    for gap in range(model.n_gaps):
        active = ~model.blocked_columns[gap]
        values = E_kV_cm[gap, active]
        rows.append(
            {
                "flux_Hz_cm2": flux,
                "gap": gap + 1,
                "spacer_center_mm": model.spacer_centers[gap] * 1e3,
                "mean_effective_E_kVcm": float(np.mean(values)),
                "min_effective_E_kVcm": float(np.min(values)),
                "max_effective_E_kVcm": float(np.max(values)),
                "mean_reduction_percent": float(
                    100.0 * (np.mean(values) / (model.E0 / 1e5) - 1.0)
                ),
                "mean_q_pC": float(np.mean(q_pC[gap, active])),
            }
        )
    return rows


def plot_profiles(results: dict[float, object]) -> None:
    for flux, result in results.items():
        model = result.model
        x_mm = model.x * 1e3
        E_kV_cm = np.abs(model.gap_effective_fields(result.V)) / 1e5

        fig, ax = plt.subplots(figsize=(9.5, 4.8))
        for gap in range(model.n_gaps):
            active = ~model.blocked_columns[gap]
            ax.plot(
                x_mm[active],
                E_kV_cm[gap, active],
                linewidth=1.6,
                label=(
                    f"Gap {gap + 1}, spacer "
                    f"{model.spacer_centers[gap] * 1e3:.1f} mm"
                ),
            )
            half = 0.5 * model.spacer_width * 1e3
            center = model.spacer_centers[gap] * 1e3
            ax.axvspan(center - half, center + half, alpha=0.06)

        ax.axhline(model.E0 / 1e5, linestyle="--", linewidth=1.0, label="nominal")
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("effective gap field [kV/cm]")
        ax.set_title(f"Staggered MRPC equilibrium profiles — {flux:g} Hz/cm²")
        ax.legend(frameon=False, fontsize=8)
        fig.tight_layout()
        fig.savefig(OUT_FIG / f"mrpc_staggered_gap_profiles_{int(flux)}.svg")
        plt.close(fig)


def plot_summary(metrics: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for flux in FLUXES_HZ_CM2:
        subset = metrics[np.isclose(metrics["flux_Hz_cm2"], flux)]
        gap = subset["gap"].to_numpy(dtype=float)
        mean = subset["mean_effective_E_kVcm"].to_numpy(dtype=float)
        lo = subset["min_effective_E_kVcm"].to_numpy(dtype=float)
        hi = subset["max_effective_E_kVcm"].to_numpy(dtype=float)
        ax.errorbar(
            gap,
            mean,
            yerr=np.vstack([mean - lo, hi - mean]),
            marker="o",
            capsize=3,
            label=f"{flux:g} Hz/cm²",
        )
    ax.set_xticks([1, 2, 3])
    ax.set_xlabel("gas gap")
    ax.set_ylabel("effective field [kV/cm]")
    ax.set_title("Staggered MRPC equilibrium field summary")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT_FIG / "mrpc_staggered_rate_summary.svg")
    plt.close(fig)


def main() -> None:
    OUT_DATA.mkdir(parents=True, exist_ok=True)
    OUT_FIG.mkdir(parents=True, exist_ok=True)

    cfg = configure_lippmann_q_of_e(load_config(CONFIG))
    points = tuple(
        WorldRPCSpec(
            cfg=deepcopy(cfg),
            point_id=f"lippmann_like_{int(flux)}",
            label=f"Lippmann-like staggered MRPC, {flux:g} Hz/cm2",
            rho_ohm_cm=RHO_OHM_CM,
            rate_hz_cm2=flux,
            layout="staggered",
            spacer_shape="disk",
        )
        for flux in FLUXES_HZ_CM2
    )
    region = PhaseSpaceRegion("lippmann_like_staggered_mrpc", points)
    executed = execute_region(
        region,
        FixedTimeStop(END_TIME_S),
        recording_policy=RecordingPolicy.temporal_analysis(
            snapshot_times_s=CHECKPOINTS
        ),
    )
    by_id = executed.by_id()

    results = {}
    rows = []
    for flux in FLUXES_HZ_CM2:
        result = by_id[f"lippmann_like_{int(flux)}"]
        results[flux] = result
        rows.extend(final_metrics(result, flux))
        history = temporal_history_dataframe(result)
        history.to_csv(
            OUT_DATA / f"lippmann_like_staggered_mrpc_history_{int(flux)}.csv",
            index=False,
        )
        final_change = float(
            result.max_gap_field_change_fraction[-1]
        )
        print(
            f"flux={flux:g} Hz/cm2: final max step field change "
            f"= {final_change:.3e} E0"
        )

    metrics = pd.DataFrame(rows)
    metrics.to_csv(
        OUT_DATA / "lippmann_like_staggered_mrpc_equilibrium_metrics.csv",
        index=False,
    )
    plot_profiles(results)
    plot_summary(metrics)
    print(metrics.to_string(index=False))


if __name__ == "__main__":
    main()
