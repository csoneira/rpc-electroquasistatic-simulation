#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
import sys

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_sim.config import load_config
from mrpc_sim.operating_points import case_end_time
from mrpc_sim.progress import ProgressBar
from mrpc_sim.runner1d import run_case

p=argparse.ArgumentParser(); p.add_argument("--config",default="configs/global/defaults/default.json"); p.add_argument("--out",default="results/generated/equilibrium_validation.csv"); a=p.parse_args()
cfg=load_config(a.config); checkpoints=cfg["simulation"]["equilibrium_checkpoints_s"]
rows=[]
bar = ProgressBar("Equilibrium validation")
total_runs = 4
completed = 0
for case in ("lowR_cos","highR_cos"):
    for layout in ("staggered","aligned"):
        label = f"{case}/{layout}"
        end_time = case_end_time(cfg, case)
        case_checkpoints = [time for time in checkpoints if time <= end_time]
        r=run_case(
            cfg,
            case,
            layout,
            end_time_s=end_time,
            checkpoints=case_checkpoints,
            progress=lambda fraction, base=completed, text=label: bar.update(
                (base + fraction) / total_runs, text
            ),
        )
        h=r.history.copy(); h.insert(0,"layout",layout); h.insert(0,"case",case); rows.append(h)
        completed += 1
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
pd.concat(rows,ignore_index=True).to_csv(a.out,index=False)
bar.finish("Validation saved")
print(a.out)
