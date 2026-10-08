#!/usr/bin/env python3
from __future__ import annotations

"""DFH aligned/staggered stationary sensitivity using a nearby charge scale.

The anchor is the 4.6 pC total avalanche charge quoted for DSRPC2015 in
Mariana Petris' 2021 CBM-TOF design-review material. DSRPC2015 is a 2x5-gap,
140 um, low-resistivity-glass MSMGRPC. For the present mean-loading model we
convert that total ten-gap charge to an unconditional per-gap scale by the
explicit assumption q_dep,gap = 4.6 pC / 10 = 0.46 pC.

The deposited-charge magnitude is constant in this sensitivity study, but the
production source vector still assigns the current direction from the local
gap-field sign. The stationary state is therefore solved self-consistently with
the production Newton residual in the dt -> infinity limit. For high flux the
solution is reached by continuation in flux, always starting each stationary
Newton solve from the previous converged state.

This is a sensitivity study, not a calibration of the 170 um direct-flow DFH
chamber or of its 97.5% C2H2F4 + 2.5% SF6 gas mixture.
"""

from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from mrpc_sim.config import load_config
from mrpc_sim.runner2d_nodal_adaptive import build_operating_point_model
from run_mariana_presentation_campaign import (
    _plot_gap_profiles_pair,
    _plot_reduced_field_map,
    _result_metrics,
)

CFG_PATH = REPO_ROOT / "configs/mariana_dfh_disk_study.json"
OUT = REPO_ROOT / "docs/publication/mariana_presentation_results"
Q_TOTAL_PC = 4.6
N_GAPS_SOURCE = 10
Q_PER_GAP_PC = Q_TOTAL_PC / N_GAPS_SOURCE


def stationary_constant_q_result(
    cfg: dict,
    rho_ohm_cm: float,
    rate_hz_cm2: float,
    layout: str,
):
    """Solve the constant-|q| production-EQS stationary state by flux continuation."""
    local = deepcopy(cfg)
    local["rate_loading"]["deposited_charge_model"] = "constant"
    local["rate_loading"]["reference_charge"] = {
        "source": "fixed_pC",
        "value_pC": Q_PER_GAP_PC,
    }
    model = build_operating_point_model(local, float(rho_ohm_cm), 0.0, layout, "disk")

    # Start at the source-free capacitive state. At zero flux this is already a
    # valid seed for the first small stationary loading increment.
    V = model.initial_state()
    target = float(rate_hz_cm2)
    if target <= 0.05:
        ladder = np.array([target], dtype=float)
    else:
        # Fine logarithmic continuation avoids a discontinuous jump if a local
        # gap field approaches zero. Include the exact target as the final step.
        ladder = np.unique(np.r_[np.geomspace(0.01, target, 36), target])

    continuation_rows = []
    for flux in ladder:
        model.flux_Hz_cm2 = float(flux)
        V = model.implicit_step(V, 1e30, tol=1e-8, max_iter=160)
        gap_fields = model.gap_effective_fields(V)
        continuation_rows.append(
            {
                "flux_Hz_cm2": float(flux),
                "min_signed_gap_field_over_E0": float(np.min(gap_fields / model.E0)),
                "median_abs_gap_field_over_E0": float(np.median(np.abs(gap_fields) / model.E0)),
                "reversed_gap_samples": int(np.sum(gap_fields < 0.0)),
            }
        )

    if not np.all(np.isfinite(V)):
        raise RuntimeError(f"non-finite stationary DFH solution for {layout}, {target:g}")

    vf = V[model.free_idx]
    I_dep, _ = model.source_vector(V)
    residual = model.Gff @ vf + model.Gfb @ model.fixed_V - I_dep[model.free_idx]
    residual_max_A = float(np.max(np.abs(residual))) if residual.size else 0.0
    source_scale_A = max(
        float(np.max(np.abs(I_dep[model.free_idx]))) if model.free_idx.size else 0.0,
        1e-30,
    )
    residual_rel = residual_max_A / source_scale_A
    if residual_max_A > 1e-10 and residual_rel > 1e-8:
        raise RuntimeError(
            f"stationary DFH residual too large for {layout}, {target:g}: "
            f"{residual_max_A:.3e} A ({residual_rel:.3e} relative)"
        )

    gap_fields = model.gap_effective_fields(V)
    history = pd.DataFrame([
        {
            "time_s": np.inf,
            "solver": "production Newton stationary dt->infinity with flux continuation",
            "free_residual_max_A": residual_max_A,
            "free_residual_relative": residual_rel,
            "reversed_gap_samples": int(np.sum(gap_fields < 0.0)),
            "max_gap_field_change_fraction": 0.0,
        }
    ])
    continuation = pd.DataFrame(continuation_rows)
    result = SimpleNamespace(model=model, V=V, layout=layout, history=history)
    return local, result, continuation


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = load_config(CFG_PATH)
    rho = float(cfg["electrical"]["rho_low_ohm_cm"])
    rows = []

    for rate in (0.013, 50000.0):
        results = {}
        for layout in ("aligned", "staggered"):
            _, result, continuation = stationary_constant_q_result(cfg, rho, rate, layout)
            results[layout] = result
            row, usable = _result_metrics(result, "constant_0p46pC_per_gap", rate)
            row["stationary_solver"] = "production Newton dt->infinity with flux continuation"
            row["reversed_gap_samples"] = int(result.history.iloc[-1]["reversed_gap_samples"])
            rows.append(row)
            usable.to_csv(OUT / f"08_dfh_anchor_usable_gaps_{rate:g}_{layout}.csv", index=False)
            result.history.to_csv(OUT / f"08_dfh_anchor_history_{rate:g}_{layout}.csv", index=False)
            continuation.to_csv(
                OUT / f"08_dfh_anchor_flux_continuation_{rate:g}_{layout}.csv",
                index=False,
            )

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
                f"DFH stationary charge-anchor sensitivity: {layout}, {rate:g} Hz/cm², q=0.46 pC/gap",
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
        "stationary_method": "production implicit Newton solve in dt->infinity limit with logarithmic continuation in flux; local source direction updated self-consistently from the gap-field sign",
        "interpretation": "sensitivity anchor only; not a calibrated q(E) closure for the target chamber",
        "source_reference": "Mariana Petris, CBM-TOF MRPC design change review, 23 Nov 2021; DSRPC2015 avalanche charge 4.6 pC estimated from mCBM beam time",
    }
    with (OUT / "08_dfh_anchor_provenance.json").open("w", encoding="utf-8") as handle:
        json.dump(provenance, handle, indent=2)

    print(metrics.to_string(index=False))


if __name__ == "__main__":
    main()
