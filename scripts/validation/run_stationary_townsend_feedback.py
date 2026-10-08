from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pandas as pd

from mrpc_sim.stationary_townsend_feedback import (
    StationaryTownsendFeedbackParameters,
    compare_stationary_metal_and_pestov,
)


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "publication" / "reference_data"
GAMMA_VALUES = [3.0e-6, 5.5e-6, 1.0e-5, 3.0e-5, 1.0e-4]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    base = StationaryTownsendFeedbackParameters()
    rows = []
    for gamma in GAMMA_VALUES:
        p = replace(base, gamma_eff=gamma)
        rows.append(compare_stationary_metal_and_pestov(p))

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "stationary_townsend_feedback_gamma_scan.csv", index=False)

    nominal = compare_stationary_metal_and_pestov(base)
    pd.DataFrame([nominal]).to_csv(
        OUT / "stationary_townsend_feedback_nominal_summary.csv",
        index=False,
    )


if __name__ == "__main__":
    main()
