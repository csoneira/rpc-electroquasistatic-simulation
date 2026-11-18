# Riegler published-model reference data

These tables are external theoretical/published-model evidence used by the
analysis and validation layer. They are not production simulation inputs.

- `fig3b_reference_points.csv` is the canonical current digitization and
  preserves both nominal and raw digitized flux coordinates.
- `fig3b_legacy_digitization.csv` is a distinct earlier digitization. It is
  retained because its values differ slightly and its digitization history is
  not documented; the canonical validation does not consume it.

The Fig. 11a charge family actually evaluated by the production deposition
model is intentionally separate under
`data/simulations/lippmann_riegler_2004_nima_517_54/`.
