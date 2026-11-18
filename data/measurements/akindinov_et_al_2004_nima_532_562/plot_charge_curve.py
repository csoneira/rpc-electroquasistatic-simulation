#!/usr/bin/env python3
"""Plot source, prepared q(E,P,g) points, and the solver's interpolated curve."""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
REPOSITORY_ROOT = next(
    parent for parent in HERE.parents if (parent / "pyproject.toml").is_file()
)
sys.path.insert(0, str(REPOSITORY_ROOT / "software" / "src"))

from mrpc_analysis.shared.charge_closure_provenance import (  # noqa: E402
    plot_table_and_runtime,
)

TABLE_CSV = (
    REPOSITORY_ROOT
    / "configs"
    / "shared"
    / "charge_closures"
    / "alice_250um_empirical.csv"
)
OUTPUT_PNG = HERE / "charge_closure_preparation.png"


def main() -> None:
    source = pd.read_csv(HERE / "charge_curve.csv")
    fig, ax = plt.subplots(figsize=(8.6, 5.7), constrained_layout=True)

    # Convert the original digitized coordinates using the documented mappings:
    # E_gap = 8 * V_5gaps [kV/cm], q_gap = Q_total_10gaps / 10.
    raw_field = source["digitized_V_5gaps_kV"].to_numpy(float) * 8.0
    raw_charge = source["digitized_Q_total_10gaps_pC"].to_numpy(float) / 10.0
    ax.scatter(
        raw_field,
        raw_charge,
        marker="D",
        facecolors="none",
        edgecolors="#222222",
        s=55,
        label="Original digitization mapped to per-gap q(E)",
        zorder=4,
    )

    plot_table_and_runtime(
        ax,
        closure_id="alice_250um_empirical",
        table_path=TABLE_CSV,
        field_max_kV_cm=125.0,
        point_size=24.0,
    )
    ax.set(
        xlabel="Absolute gas field E (kV/cm)",
        ylabel="Deposited charge q per gap (pC/event/gap)",
        title="ALICE 250 µm: digitization, prepared table, and runtime lookup",
        xlim=(0.0, 125.0),
    )
    ax.set_ylim(bottom=0.0)
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8, frameon=False, loc="best")
    fig.savefig(OUTPUT_PNG, dpi=200)
    plt.close(fig)
    print(f"Saved preparation plot to {OUTPUT_PNG}")


if __name__ == "__main__":
    main()
