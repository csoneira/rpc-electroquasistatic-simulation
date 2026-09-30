# Reference outputs

This directory stores compact numerical reference data from the exploratory study.

The full figures and large per-cell CSVs are reproducible from the source code with:

```bash
python3 scripts/run_corners.py --config configs/default.json --out results/generated
python3 scripts/benchmark_mesh.py --config configs/default.json --out results/generated/mesh_benchmark.csv
python3 scripts/make_plots.py --config configs/default.json --results results/generated --out results/selected_figures
```

The compact files committed here are intended as regression and sanity-check targets, not immutable physical truth.

Included:

- `equilibrium/equilibrium_summary.csv`: validated equilibrium summary for all four operating corners and both spacer layouts;
- `mesh_benchmark/summary_floatglass_highrate_uniform_vs_nonuniform.csv`: benchmark used to justify the locally refined mesh;
- `efficiency/efficiency_model_assumptions.csv`: parameters of the phenomenological efficiency model.

Large generated arrays and PNGs are deliberately not required for the repository to function. Regenerate them from the code when needed.
