#!/usr/bin/env python3
from __future__ import annotations

"""Repeat the Zhu thin-glass EQS study at the reported working voltages.

The CBM TOF technical-design documentation reports working-HV magnitudes of
6.8, 6.7 and 6.6 kV for the 0.70, 0.50 and 0.35 mm chambers. The detector is a
symmetric double-stack MRPC with two five-gap stacks. The standard differential
double-stack convention applies opposite-polarity HV magnitudes to the stack
boundaries, so one five-gap stack spans twice the quoted magnitude. This
validation therefore uses 2720, 2680 and 2640 V per 250 um gap, corresponding
to 108.8, 107.2 and 105.6 kV/cm.

The source text states the working-HV magnitudes but does not spell out this
conversion in the surrounding paragraph. The factor-of-two mapping is therefore
recorded explicitly as the repository interpretation of the symmetric
opposite-polarity double-stack bias. It is consistent with the usual ~100 kV/cm
operating field of 250 um timing MRPCs.

The common 100 kV/cm study in run_more_rate_capability_validations.py remains
the controlled rho*d mechanism test and is not replaced by this script.
"""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))

from run_more_rate_capability_validations import (  # noqa: E402
    OUT,
    metrics_table,
    plot_family,
    scan_spec,
    validate_numerics,
    validate_order,
)


def specs() -> list[dict]:
    variants = [
        ("float_0p70mm_working_hv", 0.70, 4.2e12, 6.8, 500.0, 500.0),
        ("float_0p50mm_working_hv", 0.50, 4.3e12, 6.7, 750.0, 1000.0),
        ("float_0p35mm_working_hv", 0.35, 4.3e12, 6.6, 3200.0, 3000.0),
    ]
    out = []
    for name, thickness_mm, rho, hv_magnitude_kv, conference, progress90 in variants:
        n_gaps = 5
        stack_voltage_V = 2.0 * hv_magnitude_kv * 1000.0
        out.append(
            {
                "name": name,
                "n_gaps": n_gaps,
                "gap_mm": 0.25,
                "source_working_HV_magnitude_kV": hv_magnitude_kv,
                "modeled_stack_voltage_V": stack_voltage_V,
                "voltage_per_gap_V": stack_voltage_V / n_gaps,
                "area_cm2": 20.0 * 12.5,
                "plate_thicknesses_mm": [thickness_mm] * 6,
                "plate_rho_ohm_cm": [rho] * 6,
                "reported_conference_rate": conference,
                "reported_progress90_rate": progress90,
            }
        )
    return out


def main() -> None:
    variants = specs()
    rates = np.unique(np.r_[0.0, np.geomspace(1.0, 2.0e4, 121)])
    scans = pd.concat([scan_spec(s, rates) for s in variants], ignore_index=True)
    validate_numerics(scans, "Zhu 2013/2014 reported working voltages")

    metrics = metrics_table(scans, variants)
    validate_order(
        metrics,
        [
            "float_0p70mm_working_hv",
            "float_0p50mm_working_hv",
            "float_0p35mm_working_hv",
        ],
        "Zhu 2013/2014 reported working voltages",
    )

    source = pd.DataFrame(
        {
            "variant": [s["name"] for s in variants],
            "source_working_HV_magnitude_kV": [
                s["source_working_HV_magnitude_kV"] for s in variants
            ],
            "modeled_stack_voltage_V": [s["modeled_stack_voltage_V"] for s in variants],
            "voltage_per_gap_V": [s["voltage_per_gap_V"] for s in variants],
            "E0_kV_cm": [s["voltage_per_gap_V"] / 25.0 for s in variants],
            "reported_conference_rate_Hz_cm2": [
                s["reported_conference_rate"] for s in variants
            ],
            "reported_progress90_rate_Hz_cm2": [
                s["reported_progress90_rate"] for s in variants
            ],
        }
    )
    metrics = metrics.merge(source, on="variant", how="left")
    ref = metrics.set_index("variant").loc["float_0p70mm_working_hv"]
    metrics["relative_to_0p70_Phi_E95"] = (
        metrics.Phi_E95_Hz_cm2 / float(ref.Phi_E95_Hz_cm2)
    )
    metrics["inverse_RA_prediction_relative_to_0p70"] = (
        float(ref.resistance_area_ohm_cm2) / metrics.resistance_area_ohm_cm2
    )
    metrics["reported_conference_relative_to_0p70"] = (
        metrics.reported_conference_rate_Hz_cm2
        / float(ref.reported_conference_rate_Hz_cm2)
    )
    metrics["reported_progress90_relative_to_0p70"] = (
        metrics.reported_progress90_rate_Hz_cm2
        / float(ref.reported_progress90_rate_Hz_cm2)
    )

    OUT.mkdir(parents=True, exist_ok=True)
    scans.to_csv(OUT / "zhu_2013_2014_working_voltage_flux_scan.csv", index=False)
    metrics.to_csv(OUT / "zhu_2013_2014_working_voltage_metrics.csv", index=False)
    plot_family(
        scans,
        "zhu_2013_2014_working_voltage",
        "Zhu thin-glass scaling at reported working voltages",
    )

    print("Zhu 2013/2014 reported-working-voltage metrics")
    print(metrics.to_string(index=False))
    print(f"Wrote validation artifacts to {OUT}")


if __name__ == "__main__":
    main()
