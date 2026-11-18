from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from mrpc_sim.breakdown_feedback import (
    BreakdownFeedbackParameters,
    simulate_breakdown_feedback,
    summarize_breakdown_feedback,
)


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "publication" / "reference_data"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    p = BreakdownFeedbackParameters()
    data = simulate_breakdown_feedback(p)
    summary = summarize_breakdown_feedback(data, p)

    data.iloc[::10].to_csv(
        OUT / "parallel_plate_vs_pestov_time_evolution_1ns.csv",
        index=False,
    )
    pd.DataFrame([summary]).to_csv(
        OUT / "parallel_plate_vs_pestov_feedback_summary.csv",
        index=False,
    )

    fig, ax = plt.subplots(figsize=(8.2, 5.2))
    ax.semilogy(
        data["time_ns"],
        data["metal_gap_current_A"],
        label="Metallic parallel-plate chamber: gap current",
    )
    ax.semilogy(
        data["time_ns"],
        data["pestov_gap_current_A"],
        label="Pestov-like resistive counter: gap current",
    )
    ax.semilogy(
        data["time_ns"],
        data["pestov_HV_supply_current_A"].clip(lower=1e-15),
        linestyle="--",
        label="Pestov-like counter: HV supply current",
    )
    ax.set_xlabel("Time after seed avalanche [ns]")
    ax.set_ylabel("Current [A]")
    ax.set_title("Discharge-feedback test: metallic PPC vs resistive Pestov-like counter")
    ax.grid(True, which="both", alpha=0.22)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "parallel_plate_vs_pestov_current_vs_time.svg")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.2, 5.0))
    ax.plot(
        data["time_ns"],
        data["metal_gap_field_kV_cm"],
        label="Metallic parallel-plate chamber",
    )
    ax.plot(
        data["time_ns"],
        data["pestov_gap_field_kV_cm"],
        label="Pestov-like resistive counter",
    )
    ax.axhline(
        p.feedback_threshold_kV_cm,
        linestyle="--",
        label="Feedback threshold",
    )
    ax.set_xlabel("Time after seed avalanche [ns]")
    ax.set_ylabel("Local gas field [kV/cm]")
    ax.set_title("Local field feedback during discharge growth")
    ax.grid(True, alpha=0.22)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "parallel_plate_vs_pestov_field_vs_time.svg")
    plt.close(fig)


if __name__ == "__main__":
    main()
