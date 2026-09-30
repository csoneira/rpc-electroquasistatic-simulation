# Codex / AI-agent working notes

Read `README.md`, `docs/MODEL.md`, and `docs/DEVELOPMENT_NOTES.md` before modifying the model.

## Non-negotiable conventions

1. Treat this as a proof-of-concept distributed-RC model, not a full FEM or Garfield++ calculation.
2. Preserve both aligned and staggered spacer configurations in every comparison.
3. Default geometry: 3 gaps, 0.25 mm gas gap, 0.35 mm glass, one spacer group in an 80 mm lateral domain.
4. Default staggered offsets, relative to the group center, are `[0, -17.5, +17.5]` mm for gaps 1, 2, 3. Aligned spacers are all at the center.
5. Use the static nonuniform mesh by default: 0.1 mm close to spacers, 0.25 mm intermediate, 0.5 mm far away. Keep a uniform 0.1 mm mode for convergence checks.
6. High-rate cases are routinely integrated to 300 s. Cosmic cases require a longer equilibrium check: the current reference uses 10,000 s for Low-R glass and 50,000 s for float glass. Equilibrium plotting rejects data when the last two solved snapshots differ by more than 0.001 kV/cm in any active cell.
7. Plots should have gridlines.
8. Ordinary result plots show only the equilibrium state. Time-overlaid curves are reserved for explicit time-evolution / short-vs-long comparisons.
9. Local-field maps use a diverging `seismic` palette centered at the nominal field. The relative scale is `100*(E/E0 - 1)` in percent. The default presentation is `equal_aspect=false` (zoomed z-axis); keep the flag easy to change.
10. Never silently change the field-current law, avalanche charge model, primary-cluster model, or efficiency threshold. Document any change in the README and `docs/DEVELOPMENT_NOTES.md`.

## Priority improvements

- Replace the phenomenological alpha(E) / current law with Magboltz/Garfield++-derived transport for an explicitly specified gas mixture.
- Implement a direct stationary nonlinear solve to avoid long physical-time integration in ultra-low-current cosmic cases.
- Validate the nonuniform mesh against progressively finer uniform meshes and quantify local errors around spacer edges.
- Move from the present 1D lateral network to a proper 2D electrostatic / conduction finite-element model if quantitative spacer-edge fields are required.
- Add a mechanical stress model only after the electrostatic field representation is upgraded; the present 1D electrical model is not sufficient for fracture claims.
