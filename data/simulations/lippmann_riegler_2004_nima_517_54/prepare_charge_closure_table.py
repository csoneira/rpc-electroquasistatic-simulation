#!/usr/bin/env python3
"""Prepare the production q(E,P,g) CSV from digitized Fig. 11a curves.

The scientific low-field turnoff and equal-reduced-field pressure mapping are
evaluated here and written into the table. The simulator only interpolates the
resulting values with its shared q(E,P,g) evaluator.
"""

from __future__ import annotations

import csv
from pathlib import Path
import sys

import numpy as np
import pandas as pd

REPOSITORY_ROOT = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "pyproject.toml").is_file()
)
sys.path.insert(0, str(REPOSITORY_ROOT / "software" / "src"))

from mrpc_sim.step_1_deposition.lippmann_riegler_lut import (  # noqa: E402
    DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
    SOURCE_PRESSURE_MBAR,
    charge_pC,
)

SOURCE_CSV = Path(__file__).with_name("source_curves.csv")
OUTPUT_CSV = (
    REPOSITORY_ROOT
    / "configs"
    / "shared"
    / "charge_closures"
    / "lippmann_riegler_qEg_lut.csv"
)
PRESSURE_SLICES_MBAR = (970.0, 1013.0)
FIELD_STEP_KV_CM = 0.25
FIELD_MAX_KV_CM = 200.0


def prepare_table() -> list[tuple[float, float, float, float]]:
    source = pd.read_csv(SOURCE_CSV)
    rows = []
    for pressure in PRESSURE_SLICES_MBAR:
        reduced_field_scale = pressure / SOURCE_PRESSURE_MBAR
        for gap, curve in source.groupby("gap_mm", sort=True):
            source_fields = curve["field_kV_per_mm"].to_numpy(float) * 10.0
            mapped_source_fields = source_fields * reduced_field_scale
            regular_fields = np.arange(
                0.0,
                FIELD_MAX_KV_CM + 0.5 * FIELD_STEP_KV_CM,
                FIELD_STEP_KV_CM,
            )
            fields = np.unique(
                np.round(
                    np.concatenate(
                        (
                            regular_fields,
                            mapped_source_fields[
                                mapped_source_fields <= FIELD_MAX_KV_CM
                            ],
                        )
                    ),
                    decimals=12,
                )
            )
            charges = np.asarray(
                charge_pC(
                    fields,
                    float(gap),
                    pressure_mbar=pressure,
                    low_field_turnoff_width_kV_cm=(
                        DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM
                    ),
                ),
                dtype=float,
            )
            rows.extend(
                (float(gap), pressure, float(field), float(charge))
                for field, charge in zip(fields, charges)
            )
    return rows


def main() -> None:
    rows = prepare_table()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            ["gap_mm", "pressure_mbar", "field_kV_cm", "q_pC_per_gap"]
        )
        writer.writerows(
            (format(gap, ".15g"), format(pressure, ".15g"),
             format(field, ".15g"), format(charge, ".17g"))
            for gap, pressure, field, charge in rows
        )
    from plot_source_curves import main as plot_preparation

    plot_preparation()
    print(f"Wrote {len(rows)} q(E,P,g) samples to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
