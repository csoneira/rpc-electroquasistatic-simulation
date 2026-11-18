# 2D execution and analysis workflow

## Canonical workflow

New calculations use the persisted phase-space architecture:

```bash
make scan-list
make scan-plan SCAN=<scan_id>
make scan SCAN=<scan_id>
make analyze SCAN=<scan_id>
```

Execution and analysis are separate by design. The script hierarchy mirrors the execution order directly under `scripts/`:

```text
scripts/
  01_phase_space/
  02_simulation/
  03_persistence/
  04_analysis/
```

`01_phase_space/run_phase_space_region.py`:

1. expands the physical phase-space points;
2. resolves numerical and stopping policy;
3. derives the recording policy from planned analyses;
4. executes each point independently through `SlowRPCSimulation`;
5. persists raw primitive results and provenance.

Stages `02_simulation` and `03_persistence` are internal production stages called by the launcher rather than separate CLIs.

`04_analysis/analyze_phase_space_region.py` loads only completed persisted points and writes
analysis outputs. It never advances the electrical state or silently reruns a
point.

Canonical campaign data live under:

```text
results/<proposal>/<run>/
```

unless an explicit output directory is supplied.

## Planning without computation

Use:

```bash
make scan-plan SCAN=<scan_id>
```

or:

```bash
python scripts/01_phase_space/run_phase_space_region.py --scan <scan_id> --plan-only
```

This resolves the point count, stop policy, planned analyses, recording policy
and output path without solving or writing a campaign.

## Resume

Use:

```bash
make scan-resume SCAN=<scan_id>
```

Resume reuses only compatible completed point stores. Campaign revision,
physical point plan, numerical policy and stop policy are checked before reuse.

## Validation after architecture changes

The accepted regression anchors are:

```bash
make architecture
make validate-riegler
make validate-carboni
make validate-abbrescia
```

or collectively:

```bash
make validate-core
```

Do not tune physical inputs or loosen numerical tolerances merely to recover an
old result. If a validation changes materially, determine whether the cause is
an API/interface break, a numerical change, or a physical-model change.

## Historical publication figure pipeline

The repository still contains scripts that generated the older dense 2D figure
suite, current maps, GIFs and fishing-line local refinements from the historical
pandas-oriented result tree under `results/temporal2d/`.

That output format is **not the canonical campaign store**. The old runner now
exists only as `runner2d_nodal_adaptive.py`, a compatibility adapter around the
same canonical simulator.

If reproduction of those archived outputs is specifically required, first
create the compatibility result tree:

```bash
make compatibility-2d-corners
```

Then invoke the relevant historical plotting script explicitly, for example:

```bash
python legacy/make_final_2d_figure_suite.py \
  --config configs/core/default.json \
  --results results/temporal2d \
  --out results/temporal2d/final_figures

python legacy/make_2d_current_maps.py \
  --config configs/core/default.json \
  --results results/temporal2d \
  --out results/temporal2d/current_maps

python legacy/make_2d_spacer_gifs.py \
  --config configs/core/default.json \
  --results results/temporal2d \
  --out results/temporal2d/gifs
```

These commands are retained for reproducibility, not as templates for new
studies. New analysis should consume the canonical `result_store` format through
`mrpc_analysis`.

## Fishing-line border refinement

The existing local border refinement is a post-processing electrostatic
reconstruction of a previously solved equilibrium state. It is not a second
transient model and does not replace the full detector solve.

The historical command remains available under `legacy/`:

```bash
python legacy/refine_fishing_line_border.py \
  --config configs/core/default.json \
  --settings configs/core/mesh_profiles/fishing_line_border_refinement.json \
  --results results/temporal2d \
  --out results/fishing_line_border_refinement
```

Its dense local patch inherits boundary potentials from the solved detector and
reconstructs the curved-interface field at much finer spatial density. It still
does not regularize the ideal tangent contact, so raw pointwise maxima remain
mesh/contact-model sensitive.

## Rule for new work

Do not add new physics or new studies to the historical publication pipeline.
Use:

```text
01 phase-space -> 02 simulation -> 03 persistence -> 04 analysis
```

and extend the canonical recording/analysis contracts when a new observable is
required.
