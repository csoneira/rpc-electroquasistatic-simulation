# Codex / AI-agent working notes

Read `README.md`, `docs/MODEL.md`, `docs/RATE_LOADING_CLOSURE.md`,
`docs/TRANSIENT_2D.md`, and `docs/DEVELOPMENT_NOTES.md` before modifying the
physical model.

## Branch lifecycle and development discipline

`main` is the canonical integrated branch.

The following historical branches are **closed** because their work is already
contained in `main`:

- `feature/alice-250um-charge-model`
- `feature/case-environment-metadata`
- `feature/finite-gas-spacer-conductivity`
- `integration/alice-on-main`
- `refactor/deposited-charge-closure`
- `validation/riegler-3pc-anchor`

Do not make new commits on any closed branch. Do not reopen one of these branch
names for follow-up work. If the current checkout is one of them, stop before
editing, update from the current remote `main`, and create a fresh branch from
that `main` head.

Every new piece of development, validation, refactoring, documentation work, or
scientific study must therefore begin on a **new branch created from the latest
`main`**, unless the user explicitly instructs otherwise. After that branch is
integrated into `main`, treat it as closed and start subsequent work on another
new branch.

## Non-negotiable conventions

1. The canonical comparative solver is the **full-stack nodal temporal 2D x-z
   electroquasistatic model** in `model2d_nodal.py`, driven by
   `runner2d_nodal_adaptive.py`. The original 1D distributed-RC solver is a
   fast regression/reference model, not the primary detector model.
2. Do not describe the canonical solver as FEM. It is a nodal
   finite-volume/distributed-network discretization on a nonuniform Cartesian
   mesh.
3. Preserve both aligned and staggered spacer configurations in comparisons.
4. Default geometry: 3 gaps, 0.25 mm gas gap, 0.35 mm glass, one spacer group in
   an 80 mm lateral domain. Default staggered offsets relative to the group
   center are `[0, -17.5, +17.5]` mm; aligned spacers are all centered.
5. The temporal 2D mesh must retain explicit glass/gas interface node rows.
   Spatial resolution may change, but the physical model must not switch between
   local/global or 1D/2D regions during a canonical run.
6. High-rate cases are routinely integrated to 300 s. Cosmic cases use the
   validated long-time checks (10,000 s Low-R; 50,000 s float glass unless a
   later validated policy supersedes them).
7. Scientific plots should have gridlines. Preserve the established field-map
   conventions unless a figure has a specific reason to differ.
8. Raw pointwise field maxima at the ideal tangent fishing-line/glass contact
   are mesh/contact-model sensitive and must not be presented as physical peak
   observables without contact regularization.
9. The canonical 2D passive material model includes configurable gas and spacer
   bulk conductivities in the same EQS conductance matrix as glass conduction.
   Keep this passive leakage distinct from the event-rate interface source
   `j = flux*q_dep(E_eff)`; do not fold one into the other.

## Rate-loading convention

The rate-loading chain must remain explicit:

```text
incident flux Phi
    -> deposited charge per event q_dep(E_eff)
    -> j = Phi * q_dep
    -> equal/opposite interface current loading
    -> 2D EQS/RC field redistribution
    -> E_eff feedback into q_dep
```

The present operating-point flux is uniform and constant in time.

Within this chain, **`q_dep(E_eff)` is the strong detector-response
phenomenology/closure**. Do not introduce or document an independent empirical
`j(E)` law. The identity

```text
j = flux * q_dep
```

is rate/charge bookkeeping.

All alternative detector-response models belong in
`src/mrpc_sim/rate_loading.py`. The built-in closure choices include constant
charge, the historical normalized logistic interpreted as `q_dep(E)/q_ref`,
and tabulated empirical `q_dep(E/E0)` data.

A new empirical, analytic, Garfield++/Magboltz-informed, or measured charge
model should be added as another `q_dep(E)` closure without changing the
electroquasistatic solver.

Never silently change:

- the selected deposited-charge closure;
- its parameters or reference charge;
- the incident flux;
- glass resistivity/permittivity or other material assumptions;
- spacer source-blocking semantics;
- the exploratory efficiency model.

Document physical-model changes in the README and the relevant model documents.

## Priority improvements

- Replace or calibrate the present `q_dep(E_eff)` closure using measured charge
  data or a defensible microscopic/transport calculation.
- Use a constant-`q` baseline to separate pure electrical rate capability from
  avalanche-charge feedback.
- Implement a direct stationary nonlinear solve where useful, while retaining
  the validated temporal solver for transient studies.
- Continue formal mesh and time-step convergence checks.
- Introduce an experimentally justified finite fishing-line contact
  patch/rounding/deformation model before making quantitative contact-peak
  claims.
- Add microscopic transport, signal formation, surface conduction, or mechanics
  only as explicitly separate model layers rather than hiding them in the
  electroquasistatic core.
