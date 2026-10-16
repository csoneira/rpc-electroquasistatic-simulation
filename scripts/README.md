# Scripts

The script tree mirrors the project architecture and its execution order.

```text
scripts/
  01_phase_space/
  02_simulation/
  03_persistence/
  04_analysis/
  studies/
  validation/
```

The numeric prefixes are intentional: reading `scripts/` from top to bottom gives the canonical execution sequence.

## Ordered execution stages

```text
01_phase_space
    resolve the selected phase space into physical points
        ↓
02_simulation
    construct/advance each WORLD through mrpc_sim.simulation
        ↓
03_persistence
    write primitive PointResult data through mrpc_sim.result_store
        ↓
04_analysis
    consume completed stores through mrpc_analysis
```

Normal use:

```bash
python scripts/01_phase_space/run_phase_space_region.py --list
python scripts/01_phase_space/run_phase_space_region.py --scan <id> --plan-only
python scripts/01_phase_space/run_phase_space_region.py --scan <id>
python scripts/04_analysis/analyze_phase_space_region.py results/phase_space/<id>
```

The phase-space launcher orchestrates stages 01–03. Stages 02 and 03 therefore contain architecture notes rather than duplicate CLIs. Analysis remains a separate downstream command by design.

The Makefile exposes the same sequence as `scan-list`, `scan-plan`, `scan`, `scan-resume`, and `analyze`.

## `studies/`

Focused detector-design investigations live here. They are consumers/extensions of the canonical core, not alternate execution architectures.

A focused study may use specialized WORLD construction or study-specific reduction, but when it advances detector physics it must still execute through `mrpc_sim.simulation` or the canonical campaign layer. Analysis-only study scripts should consume stored results.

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

Maintenance/regression/registry-inspection utilities are under `tools/`.

Historical reduced-order, publication, presentation and compatibility workflows are under `legacy/`. They are retained for provenance and reproducibility, not as templates for new physics.

## Rule of thumb

If code advances a physical phase-space point, it belongs in the numbered execution hierarchy. If it only consumes persisted results, it belongs in `mrpc_analysis` or downstream analysis/postprocessing. If it reproduces an old output pipeline, it belongs in `legacy/`.
