#!/usr/bin/env python3
from __future__ import annotations

"""DFH aligned/staggered sensitivity using a nearby experimental charge scale.

The anchor is the 4.6 pC total avalanche charge quoted for DSRPC2015 in
Mariana Petris' 2021 CBM-TOF design-review material. DSRPC2015 is a 2x5-gap,
140 um, low-resistivity-glass MSMGRPC. For the present mean-loading model we
convert that total ten-gap charge to an unconditional per-gap scale by the
explicit assumption q_dep,gap = 4.6 pC / 10 = 0.46 pC.

The production adaptive time-domain EQS solver is used here because the source
vector carries the local gap-field sign. In the strongly heterogeneous
staggered case a direct stationary Newton jump can cross the sign discontinuity;
the physical relaxation path is numerically robust and was therefore retained.
The run is carried to 100 s, where the previous 300 s campaign had already
reached sub-4e-4 fractional field change per accepted step.

This is a sensitivity study, not a calibration of the 170 um direct-flow DFH
chamber or of its 97.5% C2H2F4 + 2.5% SF6 gas mixture.
"""

from copy import deepcopy
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mrpc_sim.config import load_config
from mrpc_sim.runner2d_nodal_adaptive import run_operating_point
from run_mariana_presentation_campaign import (
    _plot_gap_profiles_pair,
    _plot_reduced_field_map,
    _result_metrics,
)

CFG_PATH = REPO_ROOT / "legacy/configs/studies/dfh_disk_study/mariana_dfh_disk_study.json"
OUT = REPO_ROOT / "docs/documentation/publication/mariana_presentation_results"
Q_TOTAL_PC = 4.6
N_GAPS_SOURCE = 10
Q_PER_GAP_PC = Q_TOTAL_PC / N_GAPS_SOURCE
END_TIME_S = 100.0
CHECKPOINTS_S = [0.0, 0.01, 0.1, 1.0, 10.0, 50.0, 100.0]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = load_config(CFG_PATH)
    rho = float(cfg["electrical"]["rho_low_ohm_cm"])
    rows = []

    for rate in (0.013, 50000.0):
        results = {}
        for layout in ("aligned", "staggered"):
            local = deepcopy(cfg)
            local["rate_loading"]["deposited_charge_model"] = "constant"
            local["rate_loading"]["reference_charge"] = {
                "source": "fixed_pC",
                "value_pC": Q_PER_GAP_PC,
            }
            result = run_operating_point(
                local,
                point_id=f"dfh_anchor_0p46pC_{rate:g}_{layout}",
                label="DFH 0.46 pC/gap experimental-anchor sensitivity",
                rho_ohm_cm=rho,
                rate_hz_cm2=rate,
                layout=layout,
                shape="disk",
                end_time_s=END_TIME_S,
                checkpoints=CHECKPOINTS_S,
            )
            results[layout] = result
            row, usable = _result_metrics(result, "constant_0p46pC_per_gap", rate)
            row["solver"] = "production adaptive time-domain EQS"
            row["end_time_s"] = END_TIME_S
            rows.append(row)
            usable.to_csv(OUT / f"08_dfh_anchor_usable_gaps_{rate:g}_{layout}.csv", index=False)
            result.history.to_csv(OUT / f"08_dfh_anchor_history_{rate:g}_{layout}.csv", index=False)

        values = []
        for result in results.values():
            _, _, E = result.model.field_elements(result.V)
            gas = result.model.region_elem == 1
            values.extend((100.0 * (E[gas] / result.model.E0 - 1.0)).tolist())
        robust = float(np.percentile(np.abs(values), 99.0)) if values else 5.0
        span = max(5.0, min(80.0, robust))
        for layout, result in results.items():
            _plot_reduced_field_map(
                result,
                cfg,
                f"DFH charge-anchor sensitivity: {layout}, {rate:g} Hz/cm², q=0.46 pC/gap, t={END_TIME_S:g} s",
                OUT / f"08_dfh_anchor_reduced_field_{rate:g}_{layout}.svg",
                span,
            )
        _plot_gap_profiles_pair(results, cfg, "constant_0p46pC_per_gap", rate, OUT)

    metrics = pd.DataFrame(rows)
    metrics.to_csv(OUT / "08_dfh_anchor_layout_metrics.csv", index=False)
    provenance = {
        "source_total_charge_pC": Q_TOTAL_PC,
        "source_detector": "DSRPC2015",
        "source_detector_geometry": "2x5 gas gaps, 140 um gaps, low-resistivity glass",
        "conversion_assumption": "q_dep per modeled gap = total quoted avalanche charge / 10 gaps",
        "q_dep_per_gap_pC": Q_PER_GAP_PC,
        "target_geometry": "representative DFH 2x5 architecture modeled as one five-gap 170 um half-stack",
        "target_gas_mixture": "97.5% C2H2F4 + 2.5% SF6",
        "solver": "production adaptive time-domain EQS to 100 s",
        "interpretation": "sensitivity anchor only; not a calibrated q(E) closure for the target chamber",
        "source_reference": "Mariana Petris, CBM-TOF MRPC design change review, 23 Nov 2021; DSRPC2015 avalanche charge 4.6 pC estimated from mCBM beam time",
    }
    with (OUT / "08_dfh_anchor_provenance.json").open("w", encoding="utf-8") as handle:
        json.dump(provenance, handle, indent=2)

    print(metrics.to_string(index=False))


if __name__ == "__main__":
    main()
