#!/usr/bin/env python3
from __future__ import annotations

"""Compatibility entry point for the canonical Carboni production-EQS validation.

Historically this file carried a second stationary validation driver around the
production model. That duplicate path is intentionally retired: production
Carboni points are generated only by ``run_carboni_production_eqs.py``, which
uses the canonical ``SlowRPCSimulation`` stationary solver and keeps
paper-specific analysis outside the simulator.

Use ``run_carboni_production_eqs.py`` directly for new work.
"""

from run_carboni_production_eqs import main


if __name__ == "__main__":
    main()
