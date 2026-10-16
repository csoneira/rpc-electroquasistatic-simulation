# Scripts

This directory is intentionally small at the top level. There are only two normal user-facing entry points for the simulation framework:

- `run_phase_space_region.py` — resolve, plan, execute and resume a phase-space selection;
- `analyze_phase_space_region.py` — analyze a completed persisted campaign without advancing physics.

Typical use:

```bash
python scripts/run_phase_space_region.py --list
python scripts/run_phase_space_region.py --scan <id> --plan-only
python scripts/run_phase_space_region.py --scan <id>
python scripts/analyze_phase_space_region.py results/phase_space/<id>
```

The Makefile exposes the same workflow as `scan-list`, `scan-plan`, `scan`, `scan-resume` and `analyze`.

## The execution rule

A new detector study should normally be expressed as a physical phase-space definition:

```text
phase-space coordinates
        -> resolved SimulationPoint / WorldRPCSpec
        -> WORLD / geometry construction
        -> mrpc_sim.simulation
        -> persisted PointResult
        -> analysis
```

If a new question only changes rate, resistivity, voltage, geometry, spacer properties, source closure or another physical coordinate already supported by the point resolver, add a scan/configuration rather than writing another runner.

No study script should copy the production Newton loop, timestep controller, deposition loop or result-store implementation.

## `studies/`

Focused detector-design investigations live here. They are consumers/extensions of the canonical core, not alternate execution architectures.

A focused study may be appropriate when it needs a deliberately specialized WORLD construction, controlled comparison or reduction that does not fit the generic phase-space catalog cleanly. When it advances detector physics, it must still execute through `mrpc_sim.simulation` or the canonical campaign layer. Analysis-only study scripts should consume stored results.

## `validation/`

Literature benchmarks and independent scientific validation live here. Production-solver validation must use the canonical simulation facade. Independent analytical/reference calculations may use their own derivation when independence is the purpose, but they must not become an alternate production path.

The accepted core validation anchors are exposed through:

```bash
make validate-riegler
make validate-carboni
make validate-abbrescia
make validate-core
```

## Maintenance and historical workflows

Maintenance/regression/registry-inspection utilities are deliberately outside this directory under `tools/`.

Historical reduced-order, publication, presentation and compatibility workflows are deliberately outside this directory under `legacy/`. They are retained for provenance and reproducibility, not as templates for new physics.

## Rule of thumb

If code needs to **advance a physical phase-space point**, it belongs in the canonical simulation/campaign path. If it only consumes persisted results, it belongs in `mrpc_analysis` or analysis/postprocessing. If it reproduces an old output pipeline, it belongs in `legacy/`.
