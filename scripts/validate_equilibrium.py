#!/usr/bin/env python3
from __future__ import annotations
import argparse
import pandas as pd
from mrpc_sim.config import load_config
from mrpc_sim.runner import run_case

p=argparse.ArgumentParser(); p.add_argument("--config",default="configs/default.json"); p.add_argument("--out",default="results/generated/equilibrium_validation.csv"); a=p.parse_args()
cfg=load_config(a.config); checkpoints=cfg["simulation"]["equilibrium_checkpoints_s"]
rows=[]
for case in ("lowR_cos","highR_cos"):
    for layout in ("staggered","aligned"):
        r=run_case(cfg,case,layout,end_time_s=max(checkpoints),checkpoints=checkpoints)
        h=r.history.copy(); h.insert(0,"layout",layout); h.insert(0,"case",case); rows.append(h)
pd.concat(rows,ignore_index=True).to_csv(a.out,index=False)
print(a.out)
