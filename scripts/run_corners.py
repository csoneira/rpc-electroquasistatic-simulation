#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from mrpc_sim.config import load_config
from mrpc_sim.runner import run_four_corners
from mrpc_sim.io import save_results

p=argparse.ArgumentParser()
p.add_argument("--config",default="configs/default.json")
p.add_argument("--out",default="results/generated")
p.add_argument("--mesh",choices=["nonuniform","uniform"],default="nonuniform")
a=p.parse_args()
cfg=load_config(a.config)
results=run_four_corners(cfg,mesh_kind=a.mesh)
save_results(results,cfg,Path(a.out))
print(f"Saved results to {a.out}")
