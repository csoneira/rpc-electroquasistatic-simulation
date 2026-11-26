# Scientific data boundaries

## Rule

Validation evidence must not silently become part of the model being
validated. A dataset changes category only when it is explicitly adopted as a
production physics input and documented as such.

```text
data/physics_inputs
        |
        v
     mrpc_sim
        |
        v
 persisted simulation results
        |
        v
    mrpc_analysis  <----- data/experimental
         ^         <----- data/reference
         |
         v
 validation / comparisons / plots
```

The publication source alone does not determine classification. For example,
the Lippmann–Riegler Fig. 11a curve is a production physics input because the
solver evaluates it as `q_dep(E,gap)`, while the published Fig. 3b coordinates
are reference evidence used to test that implementation.

## Current inventory

| Source | Classification | Previous location | Current location | Consumer / reason |
|---|---|---|---|---|
| Abbrescia 2024 Fig. 12 and Fig. 14 digitizations | experimental | `data/abbrescia_2024/` | `data/experimental/abbrescia_2024/` | Abbrescia analysis and validation only |
| Mondal 2022 Fig. 8, Fig. 11, current anchor, and photon-flux settings | experimental | `data/mondal_2022/` plus Python literals | `data/experimental/mondal_2022/` | Mondal analysis and validation only |
| Lippmann–Riegler 2006 Fig. 3b published-model points | reference | `docs/documentation/publication/reference_data/lippmann_riegler_fig3b_reference_points.csv` | `data/reference/riegler/fig3b_reference_points.csv` | External benchmark for the EQS/rate-loading implementation |
| Earlier Fig. 3b digitization | reference | `docs/documentation/reference_data/lippmann_riegler_2006_fig3b_rate_effects.csv` | `data/reference/riegler/fig3b_legacy_digitization.csv` | Preserved provenance; not used by the canonical validation |
| Lippmann–Riegler 2004 Fig. 11a charge family | physics input | `docs/documentation/publication/reference_data/lippmann_riegler_2004_fig11a_digitized.csv` | `data/physics_inputs/lippmann_riegler_qE/source_curves.csv` | Evaluated by production `lippmann_riegler_qEg_lut` |
| ALICE 250 µm total-charge digitization and per-gap mapping | physics input | arrays in `configs/validation/physics/test_physics_charge_models.json` and `configs/parameter_scans.json` | `data/physics_inputs/alice_250um_empirical/charge_curve.csv` | Evaluated by production `alice_250um_empirical` |
| Abbrescia ALICE STD constant charge anchor | physics input | validation calculation output | `configs/core/charge_closures/abbrescia_2024_alice_std_anchor.json` | Production Campaign 4 closure, inferred from the ABS=10 voltage drop and total electrode resistance |

The former `docs/documentation/reference_data/lippmann_riegler_2004_fig11a_total_signal_charge.csv`
was numerically identical to the canonical Fig. 11a table after column renaming
and was removed as a duplicate. The canonical file itself was moved without
changing its bytes.

## Carboni classification decision

No Carboni numerical dataset is currently stored as external evidence. The
Carboni CSVs written under `results/` are generated simulation results, and
the rate/HV arrays in the validation scripts and registry are chosen scan
coordinates rather than digitized observations.

The archived Fig. 5 and Fig. 6 PNG crops are composite published figures that
contain both measured points and the authors' model curves. They remain
presentation/reference assets under `docs/publication/` because classifying
the entire image as either experimental or theoretical data would be
misleading. A future digitization should separate those series into distinct
`data/experimental/carboni_2003/` and `data/reference/carboni_2003/`
datasets. No empty directories are created in advance.

## Loading APIs

Analysis and validation code loads external evidence through:

```python
from mrpc_analysis.external_data import (
    load_experimental_dataset,
    load_reference_dataset,
)
```

Each call returns the numeric frame together with classification, source,
resolved path, and merged provenance metadata. The loader validates the
declared classification, path components, files, columns, and finite numeric
values. It does not import or execute simulation internals.

Production tables are loaded independently through:

```python
from mrpc_sim.physics_inputs import load_numeric_physics_input
```

That loader resolves paths only below `data/physics_inputs`, validates required
numeric columns, and rejects traversal and non-finite values. It has no access
to experimental/reference namespaces.

## Numerical identity and provenance

CSV moves preserve the original numeric text. Loader tests assert the published
coordinates and production charge values, while focused scientific gates verify
unchanged validation outputs. Every migrated source includes `metadata.json`
and a short README. Metadata record only facts supported by the repository;
unknown digitization tools or procedures are recorded as unknown.

The ALICE per-gap values remain an explicit modeling transformation rather than
a direct measurement: the digitized ten-gap total charge is divided by ten.
The Mondal point-wise pairing between the eight photon-flux settings and eight
Fig. 11 points remains explicitly labeled as an inferred monotonic association.

## Automated guards

`tests/test_scientific_data_boundaries.py` enforces that:

- `mrpc_sim` cannot import the analysis external-data loader or validation
  scripts;
- production modules cannot resolve `data/experimental` or `data/reference`;
- the analysis loader does not import `mrpc_sim`;
- substantial literals explicitly named as digitized, experimental,
  published, or reference-point data do not appear in production modules;
- every scientific source directory declares a valid classification and
  existing files;
- built-in charge tables point to `data/physics_inputs`.

The literal guard is intentionally semantic. It does not reject ordinary
`np.array()` calls, mesh coordinates, mathematical constants, small analytical
fixtures, or user-provided inline tabulated closures.
