#!/usr/bin/env python3
from __future__ import annotations
import argparse, time
from pathlib import Path
import sys

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_sim.config import load_config, with_overrides
from mrpc_sim.progress import ProgressBar
from mrpc_sim.runner1d import run_case

p=argparse.ArgumentParser(); p.add_argument("--config",default="configs/global/defaults/default.json"); p.add_argument("--out",default="results/generated/mesh_benchmark.csv"); p.add_argument("--uniform-dx-mm",type=float,default=0.1); a=p.parse_args(); cfg=load_config(a.config)
rows=[]
profile_rows=[]
bar = ProgressBar("Mesh benchmark")
total_runs = 4
completed = 0
for mesh in ("uniform","nonuniform"):
    for layout in ("staggered","aligned"):
        label = f"{mesh}/{layout}"
        run_cfg = (
            with_overrides(cfg, **{"mesh.fine_dx_mm": a.uniform_dx_mm})
            if mesh == "uniform"
            else cfg
        )
        t0=time.perf_counter(); r=run_case(
            run_cfg,
            "highR_hi",
            layout,
            end_time_s=run_cfg["simulation"]["high_rate_end_s"],
            mesh_kind=mesh,
            progress=lambda fraction, base=completed, text=label: bar.update(
                (base + fraction) / total_runs, text
            ),
        ); elapsed=time.perf_counter()-t0
        E=abs(r.model.all_gap_fields(r.V))/1e5; active=~r.model.spacer_mask
        rows.append({"mesh":mesh,"layout":layout,"nx":r.model.nx,"nodes":r.model.N,"runtime_s":elapsed,"uniform_reference_dx_mm":a.uniform_dx_mm,"mean_active_E_kVcm":float(E[active].mean()),"min_active_E_kVcm":float(E[active].min()),"max_active_E_kVcm":float(E[active].max())})
        mean_field = E.mean(axis=0)
        for x_mm, dx_mm, field in zip(
            r.model.x * 1e3, r.model.dx * 1e3, mean_field
        ):
            profile_rows.append(
                {
                    "mesh": mesh,
                    "layout": layout,
                    "x_mm": x_mm,
                    "dx_mm": dx_mm,
                    "mean_E_kVcm": field,
                }
            )
        completed += 1
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_csv(a.out,index=False)
pd.DataFrame(profile_rows).to_csv(
    Path(a.out).with_name("mesh_benchmark_profiles.csv"), index=False
)
bar.finish("Benchmark saved")
print(a.out)
