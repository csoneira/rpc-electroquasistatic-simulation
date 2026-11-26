# Scientific data

`data/measurements/` and `data/simulations/` store measurements and published
simulation or reference results. Source digitizations and the scripts that prepare model
inputs remain with their respective literature source. Prepared tables that
the simulation directly evaluates live in
`configs/shared/charge_closures/`; preparing those tables from source data is a
scientific/user task, not part of the simulation pipeline.

```text
data/measurements/ ─┐
                    ├─> analysis / user-directed preparation
data/simulations/ ──┘                 |
                                      v
configs/shared/charge_closures -> mrpc_sim -> persisted results -> mrpc_analysis
```

- `measurements/` contains experimental measurements and
  digitized values extracted from measurement papers.
- `simulations/` contains published simulation results and
  reference points from theoretical or computational studies.
- Both categories are evidence for analysis or user-directed preparation.
  `mrpc_sim` reads prepared closure tables from
  `configs/shared/charge_closures/`, never these source datasets.

Source folders use a consistent bibliographic slug: first author(s), year,
journal, volume, and first page or article number.

| Folder | Article |
| --- | --- |
| `measurements/abbrescia_et_al_2024_epjc_84_300/` | Abbrescia et al., *High-rate tests on resistive plate chambers operated with eco-friendly gas mixtures*, EPJC 84, 300 (2024). |
| `measurements/akindinov_et_al_2004_nima_532_562/` | Akindinov et al., *Operation of the Multigap Resistive Plate Chamber using a gas mixture free of flammable components*, NIM A 532, 562 (2004). |
| `measurements/mondal_et_al_2022_nima_1025_166042/` | Mondal et al., NIM A 1025, 166042 (2022). |
| `simulations/lippmann_riegler_2004_nima_517_54/` | Lippmann and Riegler, *Space charge effects in Resistive Plate Chambers*, NIM A 517, 54 (2004). |
| `simulations/lippmann_riegler_kalweit_2006_npbps_158_127/` | Lippmann, Riegler, and Kalweit, *Rate effects in resistive plate chambers*, Nucl. Phys. B Proc. Suppl. 158, 127 (2006). |

Every source directory has a `metadata.json` file declaring classification,
provenance, datasets, columns, quantities, units, and known caveats. Unknown
digitization details remain explicitly unknown. See the project book's
[bibliography and provenance chapter](../docs/library/07_BIBLIOGRAPHY_AND_PROVENANCE.md)
for the maintained policy and citation ledger.
