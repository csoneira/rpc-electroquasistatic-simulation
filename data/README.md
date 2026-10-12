# Scientific data

The directory name describes a dataset's computational role, not simply the
paper or collaboration from which it originated.

```text
physics_inputs -> mrpc_sim -> persisted simulation results -> mrpc_analysis
                                                       ^          ^
                                                       |          |
                                      experimental data+          |
                                          reference data----------+
```

- `experimental/` contains measured external evidence. It is loaded only by
  analysis/validation code through `mrpc_analysis.external_data`.
- `reference/` contains external analytical, theoretical, benchmark, or
  published-model evidence. It is also analysis-only.
- `physics_inputs/` contains external tables explicitly adopted as model
  inputs and evaluated during a production solve. Only this category may be a
  data dependency of `mrpc_sim`.

Every source directory has a `metadata.json` file declaring classification,
provenance, datasets, columns, quantities, units, and known caveats. Unknown
digitization details remain explicitly unknown. See
`docs/SCIENTIFIC_DATA_BOUNDARIES.md` for the complete policy and inventory.
