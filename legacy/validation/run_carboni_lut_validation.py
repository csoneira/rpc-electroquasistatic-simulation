#!/usr/bin/env python3
from __future__ import annotations

"""Compatibility entry point for the canonical Carboni production-EQS validation.

Historically this file carried a second stationary validation driver around the
production model. That duplicate path is intentionally retired: production
Carboni points are generated only by the literature validation workflow, which
uses the canonical ``SlowRPCSimulation`` stationary solver and keeps
paper-specific analysis outside the simulator.

Use ``software/src/mrpc_analysis/specific/carboni_high_rate/run_carboni_production_eqs.py`` for new work.
"""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(
    0,
    str(
        ROOT
        / "software"
        / "src"
        / "mrpc_analysis"
        / "specific"
        / "carboni_high_rate"
    ),
)

from run_carboni_production_eqs import main


if __name__ == "__main__":
    main()
