# Simulation configuration

The configuration tree distinguishes reusable models and defaults from the
particular studies that use them:

```text
configs/
  shared/                    reusable simulator inputs
    physical/                 reusable materials and physical defaults
    computational/            reusable mesh and solver defaults
    charge_closures/           prepared closure tables and their catalog
  specific/
    proposals/                user-authored runnable studies
      <proposal-id>/
        proposal.json
        setups/
          physical/
          computational/
```

## `shared/`: reusable inputs

`shared/` contains shared defaults and definitions that can be selected by
multiple proposals. It is not read-only: users may add a reusable charge
closure there, but changes to this area can affect more than one study.

Prepared charge-closure tables are kept in `shared/charge_closures/`. This is
the simulation-ready input area: the solver reads the prepared table and does
not digitize or transform the original source data in `data/`. The closure
catalog in that same directory records each model's implementation, provenance,
validity range, and associated input file. Original digitizations and their
scientific records remain under `data/`.

Prepared empirical closures share one CSV schema for `q(E,P,g)`: `gap_mm`,
`pressure_mbar`, `field_kV_cm`, and `q_pC_per_gap`. They also share one
piecewise-linear evaluator. The field coordinate is zero below the first
tabulated field and clamped above the last; gap and pressure are interpolated
between tabulated values and clamped outside them. A single tabulated gap or
pressure therefore gives a constant extension along that coordinate. Source
digitization and preparation assumptions are recorded in the corresponding
subdirectory under `data/`.

To add a reusable tabulated q(E,P,g) closure, prepare a CSV in this directory
with the columns `gap_mm`, `pressure_mbar`, `field_kV_cm`, and
`q_pC_per_gap`, then add a catalog entry whose `implementation_model` is
`tabulated_qEg_lut` and whose `table_file` names that CSV. In the proposal
setup, select the catalog ID with `rate_loading.deposited_charge_model`.
The evaluator uses `environment.internal_pressure_mbar` when present, falling
back to `rate_loading.tabulated_qEg_lut.pressure_mbar`. It is linear in field,
pressure and gap, returns zero below the first field point, and clamps above
the last field point and outside the tabulated pressure and gap ranges. The
catalog entry records the table's provenance and physical validity range.
The generic `tabulated_absolute_field` closure accepts `E_abs_V_m` (V/m) and
`q_pC` under `rate_loading.tabulated_absolute_field`. Normalized-field charge
laws are not supported. No nominal voltage is required for charge evaluation.

`shared/physical/` contains reusable physical defaults, including passive
materials used by reusable WORLD regions, such as exterior air and HV-feed
insulation. Detector-specific gas and glass properties are resolved from each
physical setup. `shared/computational/` contains reusable mesh, time
integration, solver, and stopping defaults.
Historical detector registries, including exploratory breakdown and
Townsend-feedback configurations,
are retained under `legacy/configs/registry/` and are not loaded by proposal
execution. Compact JSON inputs used only by automated tests live under
`software/tests/fixtures/configs/validation/`. Scientific validation proposals
belong in `specific/proposals/`.

## `specific/proposals/`: define runnable proposals

Create a folder under `specific/proposals/` and add its `proposal.json`. A
proposal is the runnable scientific study. It defines abstract experiments,
fixed values or sweep axes, requested outputs, and proposal-specific analysis
entry points. Each abstract experiment pairs one physical setup with one
computational setup. Physical setup files describe geometry, materials,
charge closure, and operation programs. Computational setup files describe
dimension, mesh, solver, and computational stopping. Proposals select
prepared charge closures by ID from `shared/charge_closures/`.

A 2D experiment may use a physical setup that defines `world3d` and
`geometry3d`. Pair it with a computational setup containing `temporal2d` and
`geometry_slice_2d`; the slice defaults to the x-z plane at `y=0`:

```json
"geometry_slice_2d": { "plane": "xz", "coordinate_mm": 0.0 }
```

Use `"plane": "yz"` to take a y-z section at `x=coordinate_mm`. The slice
plane is part of the computational setup, so it can be changed without
duplicating the physical 3D geometry.

For 2D studies, `temporal2d.material_averaging` can optionally use per-cell
subcell averages of permittivity and conductivity in the EQS operator, rather
than assigning each cell only its center-sampled material. This affects the
passive electrical coefficients; geometry roles used by deposition remain
geometry-derived. `temporal2d.mesh_adaptation` can optionally adapt the configured
middle mesh before the EQS model is assembled. It estimates each cell's average
permittivity and conductivity by subcell sampling, compares those averages with
the current center-sampled properties, and refines or thickens subdivisions
while retaining exact WORLD geometry edges. This is a fast material-map
indicator, not a field-error estimator; compare the resulting solution against
a finer reference mesh. The controls are `enabled`, `refine`, `thicken`,
`relative_property_tolerance`, `subcell_samples` (2–8, compared against up to
four times as many subcells), and per-axis limits in
millimetres under `spacing_mm` (`x_min`, `x_max`, `z_min`, `z_max`). Refinement
requires positive minimum spacings. The example proposal
`microgap_mesh_adaptation` compares thin, middle, thick, and adapted meshes and
writes runtime and solution-comparison outputs under its run's
`analysis/mesh_adaptation/` directory. That comparison enables 4×4 cell-property
averaging on every mesh and compares it with an 8×8 subcell estimate.

The runner discovers `proposal.json` files automatically; no central
registration file is needed. `proposal_id` identifies the study and is passed
to the runner:

```bash
make proposal-list
make proposal-plan PROPOSAL=<proposal-id>
make proposal-run PROPOSAL=<proposal-id>
```

Geometry/mesh preflight figures are created by `make geometry-plots` and stored
in `results/<proposal>/geometry_mesh/`. Simulation runs are stored in
`results/<proposal>/<run>/`.

One resolved combination of abstract-experiment variables is a **fixed
experiment**. The proposal's fixed values and axes define its **phase-space
region**. A **run** executes some or all fixed experiments and stores each as
an internal point. A **scan** means expanding values or axes; it is not a
separate config object. Earlier campaign- and scan-oriented commands remain
compatibility aliases.

### Setup inheritance provenance

New proposal region manifests record `abstract_experiments[...].setup_inheritance` for the physical and computational setups. Each contains the base-to-leaf `sources` (resolved absolute path, SHA-256 of the exact JSON file bytes, and whether that file declares `_variables`) and resolved `variable_targets` before fixed-experiment expansion. The corresponding fixed-experiment parameters and resolved point configuration remain authoritative for applied values. This is setup-source provenance, not a per-property origin map or a snapshot of external data. Existing manifests are not rewritten.
