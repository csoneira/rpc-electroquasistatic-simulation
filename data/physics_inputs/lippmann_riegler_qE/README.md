# Lippmann–Riegler production q(E, gap) input

`source_curves.csv` contains the unchanged digitized Fig. 11a charge curves
that the production `lippmann_riegler_qEg_lut` closure evaluates. Its role in
the computation—not merely its publication source—makes it a physics input.

The table contains the native 0.1, 0.2, and 0.3 mm curves. Interpolation,
pressure mapping, provisional gap extrapolation, and low-field turn-off are
implemented in `src/mrpc_sim/lippmann_riegler_lut.py`; they are not baked into
this source table. See `metadata.json` and
`docs/RATE_LOADING_CLOSURE.md` for provenance and interpretation.

Published Fig. 3b points used to test the implementation are separate under
`data/reference/riegler/`. Validation evidence is not loaded by `mrpc_sim`.
