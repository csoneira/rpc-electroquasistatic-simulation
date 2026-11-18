# Step 1 source phase space

## Purpose

The physical deposition operator is

\[
 j_r = \sum_s K_{rs}\,\dot N_s,
\]

where each column `s` represents one incident/source state and each row `r`
represents one physical receiver-surface patch.

The source index is **not fundamentally a `(gap, x)` index**. The present
production q(E) implementation uses `(gap, x)` because it is the compatibility
model currently coupled to the slow RPC solver, but a future microscopic
provider may use a source state such as

\[
 s=(x,z,\theta,E_{\rm particle},{\rm species},\ldots).
\]

The EQS solver must not know which coordinates were used to define `s`.
Step 2 consumes only the assembled deposition-current vector `I_dep`.

## New source-space abstraction

`mrpc_sim.source_space.DepositionSourceSpace` describes the columns of K with:

- a numerical `source_shape`;
- stable `source_ids`;
- `source_kinds`;
- arbitrary immutable per-source metadata;
- optional source areas for the legacy areal-flux convention.

Physical meaning belongs in IDs/metadata, not in the dimensionality of the
array shape.

For the historical local-gap provider,
`local_gap_column_source_space(geometry)` exposes each source column as
`local_gap_column` with metadata including:

- `gap_index`;
- `x_index`;
- optional `x_m`;
- blocked/unblocked state;
- source patch area.

This preserves the existing source basis exactly while making its assumptions
explicit.

## Fundamental integration variable

The phase-space-generic source input is the event-rate field

\[
\dot N_s\quad [{\rm event/s}].
\]

`integrate_source_event_rate_Hz(...)` applies K directly to this event-rate
vector and returns the physical receiver currents and the nodal `I_dep`.
No source-area, angle, energy, or particle-species assumption enters this
integration.

The historical areal flux density remains available only as an adapter:

\[
\dot N_s = \Phi_s A_s.
\]

`integrate_source_flux_Hz_m2(...)` performs this conversion when
`source_area_m2` is defined.

This separation matters for future differential source distributions. An
angle/energy/species-resolved provider can compute the integrated event rate of
each phase-space cell directly instead of pretending that every source axis is
an area coordinate.

## Compatibility and scope

This slice does **not** add new microscopic transport physics.

It does not change:

- the current q(E) charge closures;
- the local `(gap,x)` production source basis;
- Gaussian or lightweight-MC transport parameters;
- the Step-1/Step-2 electrical coupling;
- WORLD geometry;
- Step 2 EQS matrices or boundary conditions;
- mechanical diagnostics.

The existing local-gap flux path is regression-tested against the generalized
source-space adapter and must remain numerically identical.

## Intended future providers

A future microscopic provider can construct a K whose columns correspond to,
for example,

```text
incident_track:
    x_m
    z_m
    theta_rad
    particle_energy_MeV
    particle_species
```

or any smaller/larger state needed by the transport model. The provider is
responsible for constructing both:

1. the source-state basis and event-rate field;
2. the deposition K mapping those states to physical receiver surfaces.

The slow EQS solver remains unchanged.

## Deliberate transitional detail

`SurfaceDepositionKernel` still carries the legacy `source_shape` and
`source_area_m2` fields because existing production providers use them. The new
source-space layer treats direct event rate as the canonical generalized input
and keeps source area optional there. A later ABI-cleanup slice may move source
metadata directly into the kernel once multiple non-local source providers
exist; doing that now would create unnecessary churn without adding physics.
