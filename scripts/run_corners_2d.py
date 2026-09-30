#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from mrpc_sim.config import load_config
from mrpc_sim.progress import ProgressBar
from mrpc_sim.runner import case_definitions
from mrpc_sim.runner2d import run_case_2d


def _save_result(result, run_dir: Path):
    run_dir.mkdir(parents=True, exist_ok=True)
    model = result.model
    Ex, Ez, E = model.field_components(result.V)

    np.savez_compressed(
        run_dir / "equilibrium_2d.npz",
        x_edges_m=model.x_edges,
        z_edges_m=model.z_edges,
        x_m=model.x,
        z_m=model.z,
        V=result.V.reshape(model.nz, model.nx),
        Ex_V_m=Ex,
        Ez_V_m=Ez,
        E_V_m=E,
        material=model.material,
        gap_index=model.gap_index,
        epsilon_r=model.epsilon_r,
        spacer_shape=result.spacer_shape,
        layout=result.layout,
        case=result.case,
        end_time_s=result.end_time_s,
    )

    times = np.array(sorted(result.snapshots), dtype=float)
    potentials = np.stack(
        [
            result.snapshots[t].reshape(model.nz, model.nx)
            for t in times
        ],
        axis=0,
    )
    np.savez_compressed(
        run_dir / "time_snapshots_2d.npz",
        time_s=times,
        V=potentials,
        x_m=model.x,
        z_m=model.z,
        material=model.material,
        gap_index=model.gap_index,
    )

    result.history.to_csv(
        run_dir / "time_history_2d.csv",
        index=False,
    )
    pd.DataFrame(model.gap_profiles(result.V)).to_csv(
        run_dir / "equilibrium_gap_profiles_2d.csv",
        index=False,
    )


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Run the full temporal 2D MRPC pipeline on one sparse, "
            "nonuniform x-z mesh."
        )
    )
    parser.add_argument(
        "--config",
        default=REPO_ROOT / "configs/default.json",
    )
    parser.add_argument(
        "--out",
        default=REPO_ROOT / "results/transient2d",
    )
    parser.add_argument(
        "--shapes",
        nargs="+",
        choices=("disk", "fishing_line"),
        default=None,
        help=(
            "Spacer cross sections to run; defaults to "
            "transient2d.spacer_shapes."
        ),
    )
    parser.add_argument(
        "--cases",
        nargs="+",
        choices=(
            "lowR_cos",
            "lowR_hi",
            "highR_cos",
            "highR_hi",
        ),
        default=None,
    )
    args = parser.parse_args()

    cfg = load_config(args.config)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    shapes = (
        args.shapes
        or list(
            cfg["transient2d"].get(
                "spacer_shapes",
                ["disk", "fishing_line"],
            )
        )
    )
    cases = args.cases or list(case_definitions(cfg))
    layouts = ("staggered", "aligned")

    total = len(shapes) * len(cases) * len(layouts)
    bar = ProgressBar("Transient 2D pipeline")
    completed = 0
    summaries = []

    for shape in shapes:
        for case in cases:
            for layout in layouts:
                label = f"{shape}/{case}/{layout}"
                start = time.perf_counter()

                def report(
                    fraction,
                    base=completed,
                    current=label,
                ):
                    bar.update(
                        (base + fraction) / total,
                        current,
                    )

                result = run_case_2d(
                    cfg,
                    case=case,
                    layout=layout,
                    spacer_shape=shape,
                    progress=report,
                )
                runtime = time.perf_counter() - start
                run_dir = out / shape / case / layout
                _save_result(result, run_dir)

                stats = result.model.active_field_statistics(
                    result.V
                )
                summaries.append(
                    {
                        "spacer_shape": shape,
                        "case": case,
                        "layout": layout,
                        "end_time_s": result.end_time_s,
                        "runtime_s": runtime,
                        "nx": result.model.nx,
                        "nz": result.model.nz,
                        "nodes": result.model.N,
                        "accepted_steps": max(
                            0,
                            len(result.history) - 1,
                        ),
                        "max_nonlinear_iterations": int(
                            result.history[
                                "nonlinear_iterations"
                            ].max()
                        ),
                        "all_nonlinear_steps_converged": bool(
                            result.history[
                                "nonlinear_converged"
                            ].all()
                        ),
                        **stats,
                    }
                )
                completed += 1
                bar.update(completed / total, label)

    pd.DataFrame(summaries).to_csv(
        out / "summary_2d.csv",
        index=False,
    )
    bar.finish("2D simulations saved")
    print(f"Saved transient 2D results to {out}")


if __name__ == "__main__":
    main()
