# Configurable true-2D phase-space scans

## What “phase space” means here

The phase space is the set of detector designs and operating conditions that
can be supplied to the same nodal temporal x-z model. One scan point is one
combination of those inputs; its outputs are the solved time history and final
equilibrium field state. A named scan selects which inputs vary and which stay
fixed.

The former four-corner study sampled only two incident rates and two glass
resistivities:

| Input | Values in the four-corner study |
|---|---:|
| incident rate | 0.013 and 10,000 Hz/cm² |
| glass bulk resistivity | 2.1e10 and 1.3e12 ohm cm |
| layout | aligned and staggered |

The generic scan runner removes that restriction. It still uses the same
canonical full-stack temporal 2D solver and the selected deposited-charge
closure `q_dep(E_eff)`; it only constructs arbitrary, explicitly recorded
operating points. Current density is always formed as `j = flux*q_dep`.

## First-class scan coordinates

The following names may appear under either `fixed` or `axes` in
`configs/parameter_scans.json`. Every value under `axes` participates in a
Cartesian product. Values listed under `coupled_axes` move together by list
position and then combine with the independent axes. A value under `fixed`
remains constant for the whole scan.

| Scan parameter | Meaning | Reference value |
|---|---|---:|
| `rate_Hz_cm2` | uniform incident particle rate | 0.013 or 10,000 Hz/cm² |
| `baseline_rate_Hz_cm2` | separately recorded physical-event baseline; informational, included in total rate | 0.013 Hz/cm² |
| `noise_rate_Hz_cm2` | separately recorded RPC dark-count contribution; informational, included in total rate | 0.1 Hz/cm² reference |
| `rho_ohm_cm` | glass bulk resistivity | 2.1e10 or 1.3e12 ohm cm |
| `layout` | spacer alignment across gaps | `aligned`, `staggered` |
| `spacer_shape` | x-z material representation | `disk`, `fishing_line` |
| `gap_mm` | gas-gap thickness | 0.25 mm |
| `glass_thickness_mm` | thickness of every glass plate | 0.35 mm |
| `voltage_per_gap_V` | requested nominal voltage per gas gap | 3,000 V |
| `spacer_width_mm` | disk width in the x-z model | 2.0 mm |
| `fishing_line_diameter_mm` | fishing-line diameter | configured in the base file |
| `epsilon_r_gas` | relative gas permittivity | configured in the base file |
| `epsilon_r_glass` | relative glass permittivity | configured in the base file |
| `epsilon_r_spacer` | relative spacer permittivity | configured in the base file |
| `deposited_charge_model` | registered `q_dep(E_eff)` closure | `constant`, `normalized_logistic`, or another registered model |

The required coordinates are rate, resistivity, layout, spacer shape, gas-gap
thickness, glass thickness, and voltage per gap. They must be present either as
fixed values or axes. This makes every saved point self-describing and prevents
an accidental dependence on a hidden default.

Aligned and staggered layouts are deliberately present in every supplied
comparison. A custom comparison should preserve both unless the scientific
question explicitly concerns only one layout.

## Supplied named scans

| Label | Swept coordinates | Fixed coordinates | Points |
|---|---|---|---:|
| `test_physics_fast` | one aligned point | 1 gap, 1 mm gas, two 2 mm Low-R plates, 6 kV, 10 kHz/cm², 1 mm fishing line, 20 mm domain | 1 |
| `test_physics_charge_models` | 3 deposited-charge closures × 6 per-gap HV values | one 0.25 mm gap, two 0.35 mm Low-R plates, 10 kHz/cm², 0.25 mm fishing line, 20 mm domain | 18 |
| `test_physics_complete` | 2 rates × 2 resistivities | original 3-gap narrow geometry, 3 kV/gap, staggered 0.25 mm fishing lines | 4 |
| `rate_test` | 7 rates × 2 resistivities × 2 layouts | disk, 0.25 mm gap, 0.35 mm glass, 3 kV/gap | 28 |
| `width_test_fixed_hv` | 4 gap widths × 4 glass thicknesses × 2 layouts | 10 kHz/cm², Low-R glass, disk, 3 kV/gap | 32 |
| `width_test_fixed_reduced_field` | 4 coupled gap/HV pairs × 4 glass thicknesses × 2 layouts | 10 kHz/cm², Low-R glass, disk, 120 kV/cm nominal field | 32 |
| `minitrasgo_rpc` | aligned and staggered layouts | cosmic rate, float glass, two 1 mm gaps, three 2 mm electrodes, 12 kV total, 1 mm fishing line | 2 |
| `minitrasgo_hv_scan` | 5 total-HV values × 2 layouts | miniTRASGO geometry, cosmic rate, float glass, fishing line | 10 |
| `minitrasgo_noise_scan` | 11 dark-rate values × 2 layouts | miniTRASGO geometry, 12 kV total, cosmic baseline, float glass, fishing line | 22 |
| `hv_scan` | 5 voltages × 2 layouts | 10 kHz/cm², Low-R glass, disk, reference widths | 10 |

`rate_test` uses 0.013, 0.1, 1, 10, 100, 1,000, and 10,000 Hz/cm². It uses a
conservative 50,000 s endpoint because the high-resistivity, low-rate region is
the slowest to relax. This is scientifically safer than applying the 300 s
high-rate endpoint everywhere, but it makes the complete scan expensive.

Both width scans vary the gap from 0.25 to 1.0 mm and the glass from 0.35 to
1.4 mm. `width_test_fixed_hv` keeps 3,000 V per gap fixed, so the nominal field
`E0 = voltage_per_gap / gap` falls as gap thickness increases.

`width_test_fixed_reduced_field` instead couples gap width and per-gap voltage as
`(0.25 mm, 3 kV)`, `(0.50 mm, 6 kV)`, `(0.75 mm, 9 kV)`, and
`(1.00 mm, 12 kV)`. Every point therefore has the same nominal field of
120 kV/cm. Gas composition, pressure, and temperature are not changed, so the
gas number density is implicitly fixed and this also keeps the nominal reduced
field `E/N` fixed. It does not imply that the solved local field remains
spatially uniform or unchanged after resistive and spacer perturbations.

`hv_scan` varies the requested per-gap voltage from 1.5 to 3.6 kV. This changes
the nominal field and therefore the argument of the selected deposited-charge
closure `q_dep(E_eff)`. It does not silently change or recalibrate that closure.

### Physics-regression cases

`test_physics_fast` (display name **TEST PHYSICS FAST**) is intentionally one
small point rather than a scientific phase-space comparison. It uses one 1 mm
gas gap between two 2 mm Low-R glass plates, a centered 1 mm fishing line,
6 kV, 10 kHz/cm², a reduced 20 mm lateral domain, and a coarser 0.05–1 mm
lateral / 0.05–0.1 mm vertical mesh. Its endpoint is 300 s. The one-gap geometry
has no inter-gap alignment degree of freedom, so only the `aligned` label is
calculated; a `staggered` duplicate would be physically identical.

`test_physics_charge_models` (display name **TEST PHYSICS CHARGE MODELS**)
uses its own inherited base configuration rather than the 1 mm FAST geometry.
It has one 0.25 mm gas gap, two 0.35 mm Low-R glass plates, a centered 0.25 mm
fishing line, 10 kHz/cm², and the same 20 mm lateral domain. It crosses three
closures, `constant`, `normalized_logistic`, and
`alice_250um_empirical`, with per-gap voltages 2.3, 2.4, 2.5, 2.6, 2.7 and
2.8 kV. The corresponding nominal fields are 92, 96, 100, 104, 108 and
112 kV/cm, matching the intended setpoints of the digitized ALICE-TOF
250 um charge measurement.

The empirical closure is tabulated against absolute `|E_eff|` in kV/cm rather
than `E/E0`. This distinction is essential for the HV sweep: all undistorted
initial states have `E/E0 = 1`, but the measured deposited charge is not the
same at 92 and 112 kV/cm. The aggregate
`deposited_charge_models_q_vs_E.png` therefore uses an absolute-field axis and
overlays the digitized points. Relative-field closures are shown using the
configured 2.4 kV/gap reference point. A second aggregate figure,
`deposited_charge_models_nominal_vs_hv.png`, evaluates each closure at
`E=E0` for all six HV settings.

The empirical source data and the explicit `Q_total/10` per-gap mapping are
stored in `configs/test_physics_charge_models.json`. Values outside the
92-112 kV/cm measurement interval are clamped to the nearest endpoint.

`test_physics_complete` (display name **TEST PHYSICS COMPLETE**) returns to the
reference narrow chamber: three 0.25 mm gas gaps, four 0.35 mm glass plates,
3 kV per gap, 80 mm domain, and 0.25 mm fishing lines. It deliberately fixes the
staggered layout and crosses cosmic/high rate with Low-R/float-glass
resistivity, giving four points. The conservative 50,000 s endpoint is applied
to all four so the slow float-glass cosmic corner is not shortened.

Both presets use the normal seven-figure point suite, emphasizing the complete
time evolution, final full-stack/local fields, glass currents, and per-gap
profiles. They are regression workflows for detecting unintended changes in
the existing physics—not independent validation that the physics is correct.

### miniTRASGO geometry case

`minitrasgo_rpc` uses a dedicated inherited base configuration rather than
changing the reference three-gap MRPC. It has two 1 mm gas gaps and therefore
three 2 mm float-glass electrodes. The stated 12 kV is interpreted as the total
stack voltage: the model receives 6 kV per gap, giving 60 kV/cm nominally in
each gap. The fishing-line diameter is 1 mm, matching the gap. Because no rate
was specified, this supplied case uses the reference cosmic rate of
0.013 Hz/cm² and the conservative 50,000 s float-glass endpoint.

Both aligned and staggered variants are retained. The staggered reference puts
the two line centers symmetrically at -17.5 and +17.5 mm relative to the domain
center; these offsets and the retained 80 mm lateral domain are explicit
modeling choices, not claimed miniTRASGO construction dimensions.

`minitrasgo_hv_scan` uses the same physical case at total stack voltages of
6, 9, 12, 13.2, and 14.4 kV, corresponding to nominal per-gap fields of
30, 45, 60, 66, and 72 kV/cm. Each voltage is calculated for aligned and
staggered fishing lines. Its aggregate `field_distribution_vs_nominal.png`
answers two distinct questions:

- Far-field response uses gas elements at least 5.5 mm from every fishing-line
  center and plots median `|E|` with a P05–P95 band against nominal field.
- Near-spacer response uses gas elements within 1.5 mm of the relevant line
  center. It plots the median with nested P05–P95 and P01–P99 bands, then plots
  RMS deviation and the P95 absolute deviation from nominal.

The near-spacer statistics operate on field magnitude and absolute deviations,
not signed changes. Consequently, large positive and negative perturbations
cannot cancel each other as they would in a signed mean.

### miniTRASGO noise-rate case

`minitrasgo_noise_scan` records the cosmic and dark-count contributions
separately. The cosmic baseline stays at 0.013 Hz/cm². The noise coordinate is
0, 0.1, 0.2, ..., 1.0 Hz/cm²: zero through ten times the supplied
0.1 Hz/cm² reference. The solver's effective source rate is explicitly coupled
to their sum:

```text
rate_Hz_cm2 = baseline_rate_Hz_cm2 + noise_rate_Hz_cm2
```

This produces 11 rate levels for both aligned and staggered layouts, or 22
points. The catalog rejects a point if the stored total does not equal the two
components.

The current macroscopic model has only one avalanche-current source channel.
It therefore assumes each dark count has the same modeled deposited avalanche
charge as an incident event and that dark counts are uniform over the chamber.
This scan can quantify the consequences of that hypothesis, but it does not yet
model a distinct dark-pulse charge spectrum, localized defects, afterpulsing,
streamers, or electronics noise that does not deposit charge in the RPC.

When eventually executed, `noise_rate_response.png` will show the median
effective field, modeled equilibrium avalanche-current density, and mean
electrode current versus the dark-count coordinate. Electrode current is
reported in amperes per metre of modeled chamber depth because the x-z solver
uses a unit out-of-plane depth.

## Running a scan

List the available labels and point counts:

```bash
make PYTHON=.venv/bin/python scan2d-list
```

Inspect the full point table without solving it:

```bash
.venv/bin/python scripts/run_parameter_scan_2d.py rate_test --dry-run
```

Preview both the physical phase space and the numerical workload, then require
interactive confirmation before any output is written or point is solved:

```bash
.venv/bin/python scripts/run_parameter_scan_2d.py minitrasgo_rpc --ask-for-confirm
```

The preview is deliberately split into two variable sets:

- **Physical phase space:** fixed detector/operating values, independent loop
  axes, coupled axes, number of points, nominal-field values, and total HV.
- **Runtime/numerical setup:** physical integration endpoint, configured mesh
  targets, actual x/z node ranges, nodal unknowns, Newton tolerances, adaptive
  timestep controls, and output directory.

Pressing Enter or entering `Y` starts the scan; `n` aborts before scan files are
written. The same confirmation is available through Make:

```bash
make PYTHON=.venv/bin/python scan2d SCAN=minitrasgo_rpc SCAN_FLAGS=--ask-for-confirm
```

Node and unknown counts describe spatial cost, but they are not presented as a
false wall-time prediction: accepted timestep count and nonlinear Newton work
also depend on the physical point.

Run by label:

```bash
make PYTHON=.venv/bin/python scan2d SCAN=rate_test
make PYTHON=.venv/bin/python scan2d SCAN=width_test_fixed_hv
make PYTHON=.venv/bin/python scan2d SCAN=width_test_fixed_reduced_field
make PYTHON=.venv/bin/python scan2d SCAN=hv_scan
make PYTHON=.venv/bin/python scan2d SCAN=minitrasgo_rpc
make PYTHON=.venv/bin/python scan2d SCAN=minitrasgo_hv_scan
make PYTHON=.venv/bin/python scan2d SCAN=minitrasgo_noise_scan
make PYTHON=.venv/bin/python scan2d SCAN=test_physics_fast
make PYTHON=.venv/bin/python scan2d SCAN=test_physics_charge_models
make PYTHON=.venv/bin/python scan2d SCAN=test_physics_complete
```

The scan command performs both stages: it solves/resumes every numerical point
and then generates the point suites, aligned/staggered comparisons, and the
aggregate nominal-field distribution plot. No separate plotting command is
required.

Completed points resume automatically when their saved specification exactly
matches the requested point. Use `--force` only when every selected point must
be recomputed. `--limit N` is useful for testing the first N points. The
`--end-time-s` override is intended for smoke tests, not equilibrium science.

## Outputs

Each label has an independent data and figure tree:

```text
results/scans/<label>/
├── data/
│   ├── scan_definition_snapshot.json
│   ├── scan_points.csv
│   ├── scan_summary.csv
│   └── points/p0001/
│       ├── point_spec.json
│       ├── resolved_config.json
│       ├── point_summary.json
│       ├── equilibrium_2d.npz
│       ├── equilibrium_gap_profiles_2d.csv
│       ├── time_history_2d.csv
│       └── time_snapshots_2d.npz
└── figures/
    ├── response_vs_<axis>.png
    ├── deposited_charge_models_q_vs_E.png
    ├── comparisons/p0001_p0002_full_stack_field.png
    ├── comparisons/p0001_p0002_glass_current_zoom.png
    └── points/
        ├── p0001_representative_gap_field.png
        ├── p0001_full_stack_field.png
        ├── p0001_spacer_region_full_stack_equal_aspect.png
        ├── p0001_glass_current_full_stack.png
        ├── p0001_glass_current_spacer_zoom.png
        ├── p0001_field_profiles_by_gap.png
        └── p0001_time_diagnostics.png
```

The summary contains field percentiles, effective-gap field statistics,
runtime, mesh size, final-step change, and current-conservation diagnostics.
Aggregate response plots are produced for every numeric swept coordinate.
Scans that sweep `deposited_charge_model` also receive the direct closure plot;
it is independent of the equilibrium outputs and shows precisely the charge
functions supplied to the loading-current construction.

The glass-current figures evaluate the equilibrium conductive current already
represented by the solved model, `J = sigma E`, inside glass elements only.
Their magnitude uses a logarithmic color scale; arrows in the spacer zoom show
direction with normalized length. They are not displacement-current maps or a
microscopic avalanche-current reconstruction. The full-stack field views use
the complete detector width and every gap/plate. When a scan contains otherwise
matched aligned and staggered points, the comparison maps share their color
scale so the layouts can be compared directly.

The ordinary `full_stack_field` figure intentionally uses an automatic aspect
ratio so the complete 80 mm width remains legible. The additional
`spacer_region_full_stack_equal_aspect` figure preserves a true 1:1 millimetre
aspect ratio, keeps the complete vertical stack, and crops x only enough to
contain every spacer center plus a 2 mm margin beyond the spacer radius. The
original full-domain figure remains available.

## Adding or changing a scan

Edit `configs/parameter_scans.json` and add another object under `scans`:

```json
"example": {
  "description": "Short description of the scientific question.",
  "base_config": "default.json",
  "end_time_s": 300,
  "fixed": {
    "rate_Hz_cm2": 10000,
    "rho_ohm_cm": 21000000000,
    "spacer_shape": "disk",
    "gap_mm": 0.25,
    "glass_thickness_mm": 0.35,
    "voltage_per_gap_V": 3000
  },
  "axes": {
    "layout": ["aligned", "staggered"],
    "spacer_width_mm": [1.0, 2.0, 3.0]
  }
}
```

The runner snapshots both the named definition and each fully resolved base
configuration next to the results, so later edits to the catalog do not erase
the provenance of existing calculations.

For quantities that must change together, use equal-length `coupled_axes`
lists. For example, this maintains 120 kV/cm while changing gap width:

```json
"coupled_axes": {
  "gap_mm": [0.25, 0.5, 0.75, 1.0],
  "voltage_per_gap_V": [3000, 6000, 9000, 12000]
}
```

Coupled lists with different lengths, duplicate parameters across `fixed`,
`axes`, and `coupled_axes`, or missing required coordinates are rejected.

## Coordinates not currently scanned

Several potentially important degrees of freedom remain outside the current
first-class scan schema:

- gas mixture, pressure, temperature, and Magboltz/Garfield++ transport data;
- field-current-law and avalanche-model parameters;
- number of gaps and independently varying plate/gap dimensions;
- spacer conductivity, finite contact radius, and true 3D disk geometry;
- irradiation nonuniformity in x or z;
- mechanical properties, stress, and strain.

Some are ordinary future configuration mappings; others require a new physical
model. In particular, the current solver is a macroscopic 2D x-z
electroquasistatic/conduction model, not microscopic gas transport, full 3D
electrostatics, or mechanics. Adding a JSON axis does not create missing
physics. Any change to the field-current or avalanche laws must be explicit and
documented rather than silently introduced through a scan.
