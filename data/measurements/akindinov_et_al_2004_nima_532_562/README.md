# ALICE 250 µm digitized source data

`charge_curve.csv` preserves the raw digitized voltage/total-charge coordinates
and the field/per-gap values used to prepare
`configs/shared/charge_closures/alice_250um_empirical.csv`. The prepared table
uses the common `gap_mm,pressure_mbar,field_kV_cm,q_pC_per_gap` schema. Each row
is assigned `gap_mm=0.25`, matching the reported gap width. The source
digitization does not record pressure in this repository, so the prepared table
uses 1013 mbar as an explicit reference-pressure assumption. The simulator
reads the prepared table, not this source-data copy.

Run `python3 data/measurements/akindinov_et_al_2004_nima_532_562/prepare_charge_closure_table.py`
from the repository root to regenerate that CSV and
`charge_closure_preparation.png`. The figure overlays the original digitized
coordinates after the documented field/per-gap conversion, the prepared CSV
points, and a curve sampled from the same charge-closure evaluator used by the
simulator.

The per-gap charge is the repository assumption `Q_total_10gaps / 10`; it is
not a directly measured per-gap observable. The field column uses the intended
five-gap HV setpoints documented in `metadata.json`, not the slightly displaced
raw digitized x coordinates. Runtime interpolation is piecewise linear in
field, pressure and gap; it returns zero below the first field point, clamps
above the last field point, and clamps singleton pressure and gap coordinates.

This source dataset remains here for provenance and user-directed preparation;
it is not a direct runtime dependency of `mrpc_sim`.
