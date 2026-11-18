#!/usr/bin/env python3
"""Prepare the ALICE 250 um q(E,P,g) table from its digitized source CSV."""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPOSITORY_ROOT = next(
    parent for parent in HERE.parents if (parent / "pyproject.toml").is_file()
)
SOURCE_CSV = HERE / "charge_curve.csv"
OUTPUT_CSV = (
    REPOSITORY_ROOT
    / "configs"
    / "shared"
    / "charge_closures"
    / "alice_250um_empirical.csv"
)
GAP_MM = 0.25
REFERENCE_PRESSURE_MBAR = 1013.0


def main() -> None:
    source = pd.read_csv(SOURCE_CSV)
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            ["gap_mm", "pressure_mbar", "field_kV_cm", "q_pC_per_gap"]
        )
        writer.writerows(
            (
                format(GAP_MM, ".15g"),
                format(REFERENCE_PRESSURE_MBAR, ".15g"),
                format(float(row.E_kVcm), ".15g"),
                format(float(row.q_pC_per_gap), ".17g"),
            )
            for row in source.itertuples(index=False)
        )

    from plot_charge_curve import main as plot_preparation  # local provenance plot

    plot_preparation()
    print(f"Wrote {len(source)} q(E,P,g) points to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
