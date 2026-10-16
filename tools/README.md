# Maintenance tools

This directory contains repository-maintenance and regression utilities. These are **not** normal detector-study entry points.

Current tools:

- `check_physics_fast_campaign.py` — verifies invariants of the small canonical PHYSICAL FAST campaign without rerunning physics;
- `run_local_regression_suite.py` — orchestrates the broader local scientific regression gates in an isolated scratch workspace;
- `registry.py` — inspects reusable detector/material/case metadata under `configs/registry/`.

For ordinary simulation work use the ordered execution hierarchy:

```bash
python scripts/01_phase_space/run_phase_space_region.py --scan <id>
python scripts/04_analysis/analyze_phase_space_region.py results/phase_space/<id>
```

or the equivalent Make targets.

A utility belongs here when it checks, inspects or maintains the repository but is not itself a physical phase-space campaign or a downstream scientific analysis.
