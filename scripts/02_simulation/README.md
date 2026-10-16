# 02 — Simulation

This stage is executed by the phase-space campaign launcher after a physical point has been resolved.

There is intentionally no second user-facing runner here. The production implementation lives in `src/mrpc_sim/simulation.py` and the supporting WORLD/EQS/deposition modules. Keeping this directory CLI-free prevents a parallel execution path from appearing.

Execution enters this stage through `mrpc_sim.campaign.execute_scan_plan_to_store(...)`, which constructs and advances each resolved point with the canonical simulation facade.
