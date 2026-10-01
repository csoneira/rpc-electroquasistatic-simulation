#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from mrpc_sim.config import load_config
from mrpc_sim.physics import (
    deposited_charge_model_name,
    deposited_charge_per_event_C,
    reference_deposited_charge_C,
)
from mrpc_sim.progress import ProgressBar
from mrpc_sim.runner import case_definitions
from mrpc_sim.runner2d_nodal_adaptive import run_case


def _conservation(model, V):
    I, jmap = model.source_vector(V)
    vf = V[model.free_idx]
    residual = (
        model.Gff @ vf
        + model.Gfb @ model.fixed_V
        - I[model.free_idx]
    )
    gap_currents = np.sum(
        jmap
        * 1e4
        * model.wx[None, :]
        * model.depth,
        axis=1,
    )
    GV = model.G @ V
    bottom = np.array(
        [model.node(0, i) for i in range(model.nx)]
    )
    top = np.array(
        [
            model.node(model.nz - 1, i)
            for i in range(model.nx)
        ]
    )
    ib = float(np.sum(GV[bottom]))
    it = float(np.sum(GV[top]))
    scale = max(
        float(np.max(np.abs(gap_currents))),
        1e-30,
    )
    return {
        "max_dc_residual_A": float(
            np.max(np.abs(residual))
        ),
        "max_dc_residual_rel_gap_current": float(
            np.max(np.abs(residual)) / scale
        ),
        "bottom_electrode_current_A": ib,
        "top_electrode_current_A": it,
        "electrode_balance_rel": float(
            abs(ib + it)
            / max(abs(ib), abs(it), 1e-30)
        ),
        "gap1_current_A": float(gap_currents[0]),
        "gap2_current_A": float(gap_currents[1]),
        "gap3_current_A": float(gap_currents[2]),
        "gap_current_spread_rel": float(
            (
                np.max(gap_currents)
                - np.min(gap_currents)
            )
            / max(
                np.mean(np.abs(gap_currents)),
                1e-30,
            )
        ),
    }


def _save_result(result, run_dir: Path):
    run_dir.mkdir(
        parents=True,
        exist_ok=True,
    )
    model = result.model
    Ex, Ez, E = model.field_elements(result.V)
    x_elem = 0.5 * (
        model.x[:-1] + model.x[1:]
    )
    z_elem = 0.5 * (
        model.z[:-1] + model.z[1:]
    )

    np.savez_compressed(
        run_dir / "equilibrium_2d.npz",
        x_nodes_m=model.x,
        z_nodes_m=model.z,
        x_elem_m=x_elem,
        z_elem_m=z_elem,
        V=result.V.reshape(
            model.nz,
            model.nx,
        ),
        Ex_elem_V_m=Ex,
        Ez_elem_V_m=Ez,
        E_elem_V_m=E,
        region_elem=model.region_elem,
        gap_index_elem=model.gap_index_elem,
        blocked_columns=model.blocked_columns,
        spacer_shape=result.spacer_shape,
        layout=result.layout,
        case=result.case,
        end_time_s=result.end_time_s,
        flux_hz_cm2=model.flux_hz_cm2,
        deposited_charge_model=deposited_charge_model_name(model.cfg),
        reference_q_C=reference_deposited_charge_C(model.cfg),
    )

    times = np.array(
        sorted(result.snapshots),
        dtype=float,
    )
    potentials = np.stack(
        [
            result.snapshots[t].reshape(
                model.nz,
                model.nx,
            )
            for t in times
        ],
        axis=0,
    )
    np.savez_compressed(
        run_dir / "time_snapshots_2d.npz",
        time_s=times,
        V=potentials,
        x_nodes_m=model.x,
        z_nodes_m=model.z,
        region_elem=model.region_elem,
        gap_index_elem=model.gap_index_elem,
    )

    result.history.to_csv(
        run_dir / "time_history_2d.csv",
        index=False,
    )

    Eeff_V_m = np.abs(
        model.gap_effective_fields(
            result.V
        )
    )
    Eeff = Eeff_V_m / 1e5
    q_dep = deposited_charge_per_event_C(
        Eeff_V_m,
        model.E0,
        model.cfg,
    )
    j_source = model.flux_hz_cm2 * q_dep
    profile_rows = []
    for gap in range(model.n_gaps):
        for ix, x in enumerate(
            model.x * 1e3
        ):
            profile_rows.append(
                {
                    "gap": gap + 1,
                    "x_mm": x,
                    "effective_gap_E_kVcm": Eeff[
                        gap, ix
                    ],
                    "deposited_charge_pC": (
                        np.nan
                        if model.blocked_columns[gap, ix]
                        else float(q_dep[gap, ix] / 1e-12)
                    ),
                    "source_current_density_nAcm2": (
                        0.0
                        if model.blocked_columns[gap, ix]
                        else float(j_source[gap, ix] / 1e-9)
                    ),
                    "is_blocked_column": bool(
                        model.blocked_columns[
                            gap, ix
                        ]
                    ),
                }
            )
    pd.DataFrame(profile_rows).to_csv(
        run_dir
        / "equilibrium_gap_profiles_2d.csv",
        index=False,
    )


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Run the validated nodal full-stack temporal "
            "2D MRPC pipeline."
        )
    )
    parser.add_argument(
        "--config",
        default=REPO_ROOT / "configs/default.json",
    )
    parser.add_argument(
        "--out",
        default=REPO_ROOT / "results/temporal2d",
    )
    parser.add_argument(
        "--shapes",
        nargs="+",
        choices=("disk", "fishing_line"),
        default=None,
    )
    parser.add_argument(
        "--cases",
        nargs="+",
        choices=tuple(case_definitions(load_config(REPO_ROOT / "configs/default.json"))),
        default=None,
    )
    parser.add_argument(
        "--layouts",
        nargs="+",
        choices=("aligned", "staggered"),
        default=("aligned", "staggered"),
    )
    args = parser.parse_args()

    cfg = load_config(args.config)
    out = Path(args.out)
    out.mkdir(
        parents=True,
        exist_ok=True,
    )

    shapes = (
        args.shapes
        or cfg["temporal2d"].get(
            "spacer_shapes",
            ["disk", "fishing_line"],
        )
    )
    cases = (
        args.cases
        or list(case_definitions(cfg))
    )
    layouts = tuple(args.layouts)

    total = (
        len(shapes)
        * len(cases)
        * len(layouts)
    )
    completed = 0
    summaries = []
    bar = ProgressBar(
        "Validated temporal 2D"
    )

    for shape in shapes:
        for case in cases:
            for layout in layouts:
                tag = f"{shape}/{case}/{layout}"
                start = time.perf_counter()

                def report(
                    fraction,
                    base=completed,
                    current=tag,
                ):
                    bar.update(
                        (base + fraction) / total,
                        current,
                    )

                result = run_case(
                    cfg,
                    case,
                    layout,
                    shape,
                    progress=report,
                )
                runtime = (
                    time.perf_counter()
                    - start
                )
                model = result.model
                Eeff = (
                    np.abs(
                        model.gap_effective_fields(
                            result.V
                        )
                    )
                    / 1e5
                )
                active = ~model.blocked_columns
                gas = (
                    model.gas_field_values(
                        result.V
                    )
                    / 1e5
                )
                conservation = _conservation(
                    model,
                    result.V,
                )
                Eeff_V_m = np.abs(
                    model.gap_effective_fields(
                        result.V
                    )
                )
                q_dep = deposited_charge_per_event_C(
                    Eeff_V_m,
                    model.E0,
                    cfg,
                )
                q_active = q_dep[active]

                summaries.append(
                    {
                        "shape": shape,
                        "case": case,
                        "layout": layout,
                        "end_time_s": result.end_time_s,
                        "flux_Hz_cm2": model.flux_hz_cm2,
                        "deposited_charge_model": deposited_charge_model_name(cfg),
                        "reference_q_pC": (
                            reference_deposited_charge_C(cfg)
                            / 1e-12
                        ),
                        "mean_final_q_dep_pC": float(
                            np.mean(q_active) / 1e-12
                        ),
                        "median_final_q_dep_pC": float(
                            np.median(q_active) / 1e-12
                        ),
                        "runtime_s": runtime,
                        "steps": max(
                            0,
                            len(result.history) - 1,
                        ),
                        "nx_nodes": model.nx,
                        "nz_nodes": model.nz,
                        "unknowns": model.N,
                        "eff_mean_kVcm": float(
                            np.mean(Eeff[active])
                        ),
                        "eff_median_kVcm": float(
                            np.median(Eeff[active])
                        ),
                        "eff_min_kVcm": float(
                            np.min(Eeff[active])
                        ),
                        "eff_max_kVcm": float(
                            np.max(Eeff[active])
                        ),
                        "gas_p50_kVcm": float(
                            np.percentile(gas, 50)
                        ),
                        "gas_p95_kVcm": float(
                            np.percentile(gas, 95)
                        ),
                        "gas_p99_kVcm": float(
                            np.percentile(gas, 99)
                        ),
                        "gas_raw_max_kVcm": float(
                            np.max(gas)
                        ),
                        "last_step_change_fraction": float(
                            result.history.iloc[-1][
                                "max_gap_field_change_fraction"
                            ]
                        ),
                        "last_dt_s": float(
                            result.history.iloc[-1][
                                "accepted_dt_s"
                            ]
                        ),
                        **conservation,
                    }
                )

                _save_result(
                    result,
                    out / shape / case / layout,
                )
                pd.DataFrame(
                    summaries
                ).to_csv(
                    out / "summary_2d.csv",
                    index=False,
                )
                completed += 1
                bar.update(
                    completed / total,
                    tag,
                )

    with (
        out / "temporal2d_config_snapshot.json"
    ).open("w", encoding="utf-8") as f:
        json.dump(
            cfg["temporal2d"],
            f,
            indent=2,
        )

    # Preserve the complete resolved configuration because q_dep(E) is an
    # explicit model closure and must be part of the result provenance.
    with (
        out / "resolved_config_snapshot.json"
    ).open("w", encoding="utf-8") as f:
        json.dump(
            cfg,
            f,
            indent=2,
        )

    bar.finish(
        "Validated 2D simulations saved"
    )
    print(
        f"Saved temporal 2D results to {out}"
    )


if __name__ == "__main__":
    main()
