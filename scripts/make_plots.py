#!/usr/bin/env python3
from __future__ import annotations
import argparse
from pathlib import Path
from mrpc_sim.config import load_config
from mrpc_sim.plotting import plot_local_field_maps, plot_mean_profiles, plot_efficiency, plot_time_history

p=argparse.ArgumentParser(); p.add_argument("--config",default="configs/default.json"); p.add_argument("--results",default="results/generated"); p.add_argument("--out",default="results/generated/figures"); a=p.parse_args()
cfg=load_config(a.config); r=Path(a.results); o=Path(a.out)
plot_local_field_maps(r/"equilibrium_local_field_per_gap.csv",o,cfg)
plot_mean_profiles(r/"equilibrium_local_field_per_gap.csv",o,cfg)
plot_efficiency(r/"equilibrium_local_field_per_gap.csv",o)
plot_time_history(r/"time_history.csv",o)
print(f"Saved figures to {o}")
