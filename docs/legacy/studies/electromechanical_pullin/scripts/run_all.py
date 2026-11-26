"""Run every calculation/figure in the order used in the conversation.

Run from the repository package root:
    python scripts/run_all.py
"""

import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"

scripts = [
    "01_linear_deflection_original_range.py",
    "02_linear_deflection_expanded.py",
    "03_feedback_pullin_250um_300um.py",
    "04_compare_two_geometries.py",
    "05_combine_figures_vertical.py",
]

# Scripts use paths relative to the package root.
import os
os.chdir(ROOT)

for script in scripts:
    print(f"\n=== Running {script} ===")
    runpy.run_path(str(SCRIPTS / script), run_name="__main__")
