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
canonical full-stack temporal 2D solver and the same avalanche/current law; it
only constructs arbitrary, explicitly recorded operating points.

## First-class scan coordinates

The following names may appear under either `fixed` or `axes` in
`configs/parameter_scans.json`. Every value under `axes` participates in a
Cartesian product. A value under `fixed` remains constant for the whole scan.

| Scan parameter | Meaning | Reference value |
|---|---|---:|
| `rate_Hz_cm2` | uniform incident particle rate | 0.013 or 10,000 Hz/cm² |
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
| `rate_test` | 7 rates × 2 resistivities × 2 layouts | disk, 0.25 mm gap, 0.35 mm glass, 3 kV/gap | 28 |
| `width_test` | 4 gap widths × 4 glass thicknesses × 2 layouts | 10 kHz/cm², Low-R glass, disk, 3 kV/gap | 32 |
| `hv_scan` | 5 voltages × 2 layouts | 10 kHz/cm², Low-R glass, disk, reference widths | 10 |

`rate_test` uses 0.013, 0.1, 1, 10, 100, 1,000, and 10,000 Hz/cm². It uses a
conservative 50,000 s endpoint because the high-resistivity, low-rate region is
the slowest to relax. This is scientifically safer than applying the 300 s
high-rate endpoint everywhere, but it makes the complete scan expensive.

`width_test` independently varies the gap from 0.25 to 1.0 mm and the glass
from 0.35 to 1.4 mm. It keeps 3,000 V per gap fixed. Therefore the nominal field
`E0 = voltage_per_gap / gap` changes when gap thickness changes. A constant-field
width study should instead pair each gap width with a corresponding voltage;
the present Cartesian schema does not encode coupled/zip axes, so such points
should be written as separate named scans or added as a future schema feature.

`hv_scan` varies the requested per-gap voltage from 1.5 to 3.6 kV. This changes
the nominal field and the response of the existing field-dependent avalanche
law. It does not change that law or recalibrate its parameters.

## Running a scan

List the available labels and point counts:

```bash
make PYTHON=.venv/bin/python scan2d-list
```

Inspect the full point table without solving it:

```bash
.venv/bin/python scripts/run_parameter_scan_2d.py rate_test --dry-run
```

Run by label:

```bash
make PYTHON=.venv/bin/python scan2d SCAN=rate_test
make PYTHON=.venv/bin/python scan2d SCAN=width_test
make PYTHON=.venv/bin/python scan2d SCAN=hv_scan
```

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
    └── points/p0001_middle_gap_field.png
```

The summary contains field percentiles, effective-gap field statistics,
runtime, mesh size, final-step change, and current-conservation diagnostics.
Aggregate response plots are produced for every numeric swept coordinate.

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
