# Historical and compatibility workflows

This directory contains workflows that predate the canonical phase-space/result-store architecture or exist to reproduce archived publication, presentation, reduced-order, electromechanical or compatibility outputs.

They are preserved for scientific provenance and reproducibility, but they are **not part of the public execution API and must not be used as templates for new physics work**.

The canonical workflow uses these two command-line entry points:

```text
software/orchestration/run_proposal.py
    -> simulation and persistence through mrpc_sim
software/orchestration/analyze_proposal.py
    -> common and proposal-specific analysis
```

`make proposal-run` invokes these commands in order. Use the campaign runner alone only
when simulation/persistence should finish without analysis.

Examples retained here include:

- reduced-order 1D corner and mesh/reference studies;
- the former pandas-oriented 2D output pipeline;
- historical plotting and local-field figure generators;
- older electromechanical and flux-saturation orchestration;
- Mariana/DFH presentation-generation workflows;
- local microgap and refinement utilities tied to historical result formats.
- the former detector/case/material registry and its archived configurations;
- exploratory breakdown and stationary Townsend-feedback models, outside the
  current EQS simulator scope.

The files were moved out of the top-level `scripts/` directory on **2026-10-16** so that the repository's normal user surface exposes one unambiguous execution path.

The standalone historical scripts are grouped under [`free_scripts/`](free_scripts/README.md). Invoke them, where practical, from the repository root as `python legacy/free_scripts/<script>.py`. Some archived documents intentionally retain historical paths as provenance; `docs/README.md` explains that historical notes can mention superseded commands.

If one of these workflows becomes active research again, migrate its physical parameterization into the canonical phase-space/configuration layer and its reductions into `mrpc_analysis` or an analysis-only study script rather than extending the legacy runner.

Historical study payloads formerly stored in `legacy/PAST_ARTIFACTS/` are retained at the `v0.1.0-preproduction` tag; see [archive retrieval](../docs/audit/archive/historical_artifacts.md). The previous agent instructions are preserved as [historical notes](../docs/audit/archive/LEGACY_AGENTS.md), not active guidance.
