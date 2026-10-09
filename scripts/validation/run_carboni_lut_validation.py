#!/usr/bin/env python3
from __future__ import annotations

"""Compatibility entry point for the canonical Carboni production-EQS validation.

Historically this file carried a second private stationary solver around
``RPC2DNodalTemporal``. That duplicate path is intentionally retired: production
Carboni points are now generated only by ``run_carboni_production_eqs.py``, which
uses ``SlowRPCSimulation.solve_stationary()`` and keeps paper-specific analysis
outside the simulator.

Use ``run_carboni_production_eqs.py`` directly for new work.
"""

from run_carboni_production_eqs import main


if __name__ == "__main__":
    main()
