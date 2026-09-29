#!/usr/bin/env python3
from __future__ import annotations
import argparse, time
import pandas as pd
from mrpc_sim.config import load_config
from mrpc_sim.runner import run_case

p=argparse.ArgumentParser(); p.add_argument("--config",default="configs/default.json"); p.add_argument("--out",default="results/generated/mesh_benchmark.csv"); a=p.parse_args(); cfg=load_config(a.config)
rows=[]
for mesh in ("uniform","nonuniform"):
    for layout in ("staggered","aligned"):
        t0=time.perf_counter(); r=run_case(cfg,"highR_hi",layout,end_time_s=cfg["simulation"]["high_rate_end_s"],mesh_kind=mesh); elapsed=time.perf_counter()-t0
        E=abs(r.model.all_gap_fields(r.V))/1e5; active=~r.model.spacer_mask
        rows.append({"mesh":mesh,"layout":layout,"nx":r.model.nx,"nodes":r.model.N,"runtime_s":elapsed,"mean_active_E_kVcm":float(E[active].mean()),"min_active_E_kVcm":float(E[active].min()),"max_active_E_kVcm":float(E[active].max())})
pd.DataFrame(rows).to_csv(a.out,index=False); print(a.out)
