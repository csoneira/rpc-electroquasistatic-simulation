#!/usr/bin/env python3
"""Plot original L-R points, prepared LUT samples and runtime interpolation."""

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
    gap_colors,
    plot_table_and_runtime,
    read_qepg_rows,
)

SOURCE_CSV = HERE / "source_curves.csv"
TABLE_CSV = (
    REPOSITORY_ROOT
    / "configs"
    / "shared"
    / "charge_closures"
    / "lippmann_riegler_qEg_lut.csv"
)
OUTPUT_PNG = HERE / "charge_closure_preparation.png"


def main() -> None:
    source = pd.read_csv(SOURCE_CSV)
    table_rows = read_qepg_rows(TABLE_CSV)
    colors = gap_colors(table_rows)
    fig, ax = plt.subplots(figsize=(11.5, 7.2), constrained_layout=True)

    for index, (gap, group) in enumerate(source.groupby("gap_mm", sort=True)):
        ax.scatter(
            group["field_kV_per_mm"] * 10.0,
            group["mean_total_signal_charge_pC"],
            marker="D",
            facecolors="none",
            edgecolors=[colors[float(gap)]],
            s=52,
            label=(
                f"Original Fig. 11a digitization, g={gap:g} mm (970 mbar)"
                if index == 0
                else f"Original digitization, g={gap:g} mm"
            ),
            zorder=5,
        )

    plot_table_and_runtime(
        ax,
        closure_id="lippmann_riegler_qEg_lut",
        table_path=TABLE_CSV,
        field_max_kV_cm=220.0,
        colors=colors,
        point_size=7.0,
    )
    ax.set_yscale("symlog", linthresh=1e-9)
    ax.set(
        xlabel="Absolute gas field E (kV/cm)",
        ylabel="Mean deposited charge q (pC/event/gap)",
        title="Lippmann–Riegler: digitization, prepared q(E,P,g), runtime lookup",
        xlim=(0.0, 220.0),
    )
    ax.set_ylim(bottom=0.0)
    ax.grid(True, which="both", alpha=0.23)
    ax.legend(frameon=False, fontsize=7.5, ncol=2, loc="upper left")
    fig.savefig(OUTPUT_PNG, dpi=200)
    plt.close(fig)
    print(f"Saved preparation plot to {OUTPUT_PNG}")


if __name__ == "__main__":
    main()
