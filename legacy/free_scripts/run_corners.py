#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path

import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_analysis.general.legacy_io import save_results
from mrpc_sim.config import load_config
from mrpc_sim.progress import ProgressBar
from mrpc_sim.runner1d import run_four_corners

p=argparse.ArgumentParser()
p.add_argument("--config",default="configs/global/defaults/default.json")
p.add_argument("--out",default="results/generated")
p.add_argument("--mesh",choices=["nonuniform","uniform"],default="nonuniform")
a=p.parse_args()
cfg=load_config(a.config)
bar = ProgressBar("Four-corner simulation")
results=run_four_corners(cfg,mesh_kind=a.mesh,progress=bar.update)
save_results(results,cfg,Path(a.out))
bar.finish("Results saved")
print(f"Saved results to {a.out}")
