# Scripts

The repository contains current campaign tools plus historical publication and
reference scripts. They do not all have equal architectural status.

## Canonical entry points

Use these for new simulation work:

- `run_phase_space_region.py` — list, plan, execute, and resume catalog-defined
  physical phase-space campaigns;
- `analyze_phase_space_region.py` — analyze completed canonical campaign stores
  without rerunning physics;
- `check_physics_fast_campaign.py` — invariant checks for the small canonical
  PHYSICAL FAST campaign.

Typical use:

```bash
python scripts/run_phase_space_region.py --list
python scripts/run_phase_space_region.py --scan <id> --plan-only
python scripts/run_phase_space_region.py --scan <id>
python scripts/analyze_phase_space_region.py results/phase_space/<id>
```

The Makefile exposes these as `scan-list`, `scan-plan`, `scan`, `scan-resume`,
and `analyze`.

Before broad tests after an architecture change, run the cheap smoke gate:

```bash
make smoke
```

It checks the simulation/analysis boundary, registry plumbing, and both plotting
layers without launching a scientific campaign.

## Focused research studies

`scripts/studies/` contains explicit detector-design experiments. New studies
should:

1. define/modify a physical WORLD or resolved simulation point;
2. execute through `mrpc_sim.simulation`;
3. persist primitive raw outputs when useful;
4. perform study-specific reductions/plots outside the simulation core;
5. avoid copied Newton loops, timestep controllers, or alternate solver paths.

## Validation

`scripts/validation/` contains literature benchmarks and scientific validation
campaigns. Production-solver validation scripts must use the canonical
simulation facade. Independent analytical/reference calculations may use their
own derivation when independence is the point, but they must not become an
alternate production execution path.

The three accepted architecture-regression anchors are exposed through:

```bash
make validate-riegler
make validate-carboni
make validate-abbrescia
```

## Historical/reference workflows

Several top-level scripts predate the canonical `result_store` campaign
architecture. They remain because they reproduce archived figures, presentation
material, the reduced-order 1D reference model, electromechanical postprocessing,
or older pandas-oriented 2D outputs.

Examples include:

- `run_corners.py` and `benchmark_mesh.py` — reduced-order 1D reference work;
- `run_corners_2d.py` and older `make_*_2d*.py` scripts — historical 2D result
  tree / publication figures;
- `run_mariana_*.py`, `render_mariana_*.py` — archived presentation campaign;
- `run_parameter_scan_2d.py` — older rich scan/output orchestrator still used by
  a few specialized electromechanics/flux studies.

Do not use these as templates for new physics. Migrate a historical workflow to
the canonical campaign/result-store API when it becomes active research again.

## Rule of thumb

If a new script needs to **advance the detector state**, it should call
`mrpc_sim.simulation` or the canonical campaign layer. If it only reads stored
results, it belongs conceptually to analysis/postprocessing.
