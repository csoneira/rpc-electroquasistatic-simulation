# Lippmann–Riegler digitized source data

`source_curves.csv` contains the original digitized Fig. 11a charge curves.
The prepared table at
`configs/shared/charge_closures/lippmann_riegler_qEg_lut.csv` uses the common
`gap_mm,pressure_mbar,field_kV_cm,q_pC_per_gap` schema. The solver reads that
prepared table, not this source-data copy.

Run `python3 data/simulations/lippmann_riegler_2004_nima_517_54/prepare_charge_closure_table.py`
from the repository root to regenerate the configured CSV. The preparation
script starts from `source_curves.csv`, applies the selected low-field smooth
turnoff and equal-reduced-field pressure mapping, and writes the resulting
values into the table. It samples field every 0.25 kV/cm from 0 to 200 and also
includes the transformed digitized field knots. The smooth turnoff is therefore
already in the CSV; the simulator does not calculate it. The preparation script
also creates `charge_closure_preparation.png`, overlaying original digitized
points, prepared table samples, and curves evaluated by the simulation API.

The prepared CSV contains the native 0.1, 0.2, and 0.3 mm curves at 970 mbar,
plus their equal-reduced-field mapping to 1013 mbar (`E` is scaled in proportion
to pressure while `q` is unchanged). Runtime only uses the common piecewise
linear interpolation in field, pressure and gap. Pressure and gap beyond the
tabulated ranges are clamped. See `metadata.json` and
`docs/model_reference/2026_10_12_MODEL_RATE_LOADING_CLOSURE.md` for provenance and interpretation.

Published Fig. 3b points used to test the implementation are separate under
`data/simulations/lippmann_riegler_kalweit_2006_npbps_158_127/`. Validation evidence is not loaded by `mrpc_sim`.
