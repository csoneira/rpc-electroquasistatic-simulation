# Slow-timescale RPC WORLD architecture

## Purpose

This document defines the target architecture of the repository.

The solver is a **slow-timescale multiphysics RPC framework**. Microscopic avalanche development and ion transport are too fast to be time-resolved by the slow solver. Their effect enters the slow problem only through charge deposited on surfaces per unit time.

The architecture is therefore organized around one physical state and three modular steps.

## 1. WORLD is the simulation domain

Every simulation happens inside a 2D `WORLD` in the x-z plane.

`WORLD` is the complete physical and computational domain:

- the whole WORLD is meshed;
- the EQS matrices are assembled on that mesh;
- every detector, spacer, enclosure, gas volume, support and external atmosphere represented by the model lives inside WORLD;
- the outer WORLD boundary is the boundary of the mathematical problem;
- detector boundaries inside WORLD are internal material interfaces unless their physics explicitly makes them electrodes or prescribed-potential surfaces.

The detector is therefore **not** synonymous with the computational domain.

A WORLD has a mandatory fill material. Embedded regions override that fill. This guarantees that no point of the computational domain is physically undefined.

### 1.1 Zoomed Riegler example

A stationary plane-parallel validation can intentionally choose a WORLD that is only the simulated detector slice. There is no requirement to add external air merely because a real detector exists in air.

In that case the WORLD may coincide with the zoomed detector model.

### 1.2 Sealed-chamber example

A mechanical study may instead define WORLD larger than the detector and fill the surrounding part of WORLD with air.

The detector enclosure and internal gas then live as embedded regions. External atmospheric pressure is a property of the surrounding WORLD material, not a manually attached mechanical boundary load.

The pressure force on an enclosure can therefore emerge from the pressure difference between the material regions on its two sides.

## 2. Physical state and numerical state

The fundamental slow physical state is

\[
(t,\; \mathcal W(t),\; V(\mathbf x,t)),
\]

where

- `t` is global time;
- `WORLD` contains the current geometry and material assignment;
- `V` is the electric potential field.

The mesh is numerical state, not a physical phase-space coordinate. It is nevertheless carried with the discretized solution because the nodal representation of `V` depends on it.

If mechanics changes geometry and causes remeshing, projection of the old potential onto the new mesh must be explicit and tested.

## 3. Step 0: choose the physical phase-space point

Before time advancement starts, the simulation selects a physical phase-space point.

Conceptually it contains

\[
\mathcal P =
\{\mathcal W_0,\; \mathcal E_{env},\; \Phi,\; \mathcal C_{dep},\; \ldots\}.
\]

The point contains at least:

- WORLD geometry and materials;
- environmental conditions;
- irradiation distribution and rate;
- microscopic/deposition closure;
- any other physical conditions required by the selected model.

Numerical policy is separate:

- mesh construction/adaptation;
- timestep policy;
- nonlinear solver tolerances;
- coupling policy between deposition, EQS and mechanics.

Changing mesh resolution must not silently create a different physical phase-space point.

## 4. Superstep

A slow-timescale superstep advances the state through three modular stages:

1. surface deposition;
2. electroquasistatic field evolution;
3. mechanics, optionally disabled.

The high-level flow is

```text
physical phase-space point
        |
        v
WORLD + t + V
        |
        v
mesh policy
        |
        v
STEP 1: deposition
        |
        | I_dep
        v
STEP 2: EQS
        |
        | V_new
        v
STEP 3: mechanics [optional]
        |
        | WORLD_new
        v
next superstep
```

The ordering and internal iteration policy may later be configurable, but the module boundaries should remain stable.

# 5. Step 1: deposition

## 5.1 Contract

Step 1 owns all microscopic decisions relevant to slow surface charging.

Its contract is

\[
(t,\; WORLD,\; V,\; irradiation,\; microscopic\ model)
\longrightarrow
I_{dep}.
\]

The output is the current vector that enters the slow EQS formulation.

The EQS solver must not need to know whether `I_dep` came from:

- a literature q(E) lookup table;
- a toy Townsend model;
- an empirical detector-response table;
- a small Monte Carlo;
- Garfield++;
- another external microscopic calculation.

Avalanche development and ion transport end at this interface.

## 5.2 Controlled q(E) closure registry

The existing local approximation is

\[
j = \Phi q(E).
\]

The repository now separates the **physical identity and provenance** of a closure from its numerical implementation.

Controlled metadata lives in

`configs/registry/charge_closures.json`.

For every built-in closure the registry records, where applicable:

- model id;
- category;
- status;
- provenance;
- represented physical quantity;
- field coordinate;
- supported gap information;
- reference environment;
- documentation/source;
- limitations and repository-level assumptions.

The historical normalized logistic closure is retained only for backward compatibility and is explicitly marked as a legacy toy parametrization.

The Riegler-Lippmann LUT and the ALICE-derived empirical closure are not treated as interchangeable black-box functions; their different origins and scopes remain visible.

## 5.3 K formalism

The general deposition formalism is a discrete operator `K`.

For source bin `s` and receiving surface element `r`, define

\[
K_{rs}
\]

as the signed surface charge density deposited on receiver `r` by one event in source bin `s`.

The units used by the current discrete API are

\[
[K_{rs}] = C\,m^{-2}\,event^{-1}.
\]

If the source-bin event rate is

\[
\dot N_s = \Phi_s A_s,
\]

then receiver current density is

\[
j_r = \sum_s K_{rs}\dot N_s.
\]

After integration over receiving areas and nodal assembly this produces

\[
\mathbf I_{dep}.
\]

This is the only quantity Step 2 requires.

## 5.4 First K backend: local q(E), zero spread

The first implementation is deliberately a compatibility backend.

Each source bin corresponds to one modeled `(gap, x)` gas column. The selected q(E) closure determines the total event charge, and the K column deposits that charge locally on the two gas-facing surfaces with no lateral spread.

This recovers the existing equation exactly:

\[
j(x) = \Phi(x) q(E(x)).
\]

Therefore the previous validated planar/local model is not discarded. It becomes the simplest K backend.

This backend is identified as

`local_gap_column_qE_zero_spread`.

It is not intended to be the final heterogeneous track-level microscopic model.

## 5.5 Future K generators

The K interface is intentionally independent of how K is produced. Planned generators can include:

### Local q(E), zero spread

Recovers the current production approximation.

### q(E) plus approximate transport spread

A small transport/Monte-Carlo model can distribute electronic and ionic deposition among nearby surfaces while retaining a q(E) closure for total charge.

### External microscopic transport

Garfield++ or another external simulation can provide event-level electronic and ionic endpoint deposition directly.

### Species-resolved K

Future microscopic generators should preferably retain separate electron and ion contributions before final assembly. This provides an explicit charge-conservation diagnostic and avoids hiding asymmetric transport assumptions inside the EQS model.

## 5.6 Charge conservation

For a closed microscopic model, K should permit event-level charge accounting.

The local compatibility backend is constructed with equal-and-opposite receiving contributions, so the assembled deposition source satisfies

\[
\sum_i I_{dep,i}=0
\]

up to floating-point error.

If a future microscopic model allows charge to leave the modeled WORLD, that loss must be represented explicitly as a physical reservoir/boundary process rather than silently deleting one species from the EQS source.

# 6. Step 2: EQS

Step 2 is intentionally agnostic to microscopic detector physics.

Its equation remains

\[
C(WORLD)\dot V + G(WORLD)V = I_{dep}.
\]

Input:

- current WORLD geometry/material state;
- previous potential;
- Step-1 `I_dep`;
- numerical timestep/coupling policy.

Output:

- updated nodal potential field.

The EQS layer should not contain avalanche, Townsend, Garfield++, ion-drift or charge-closure logic.

The present production solver still uses a fully implicit Newton coupling in which Step 1 is reevaluated at trial potentials. The architectural separation does not require abandoning this scheme. Step 1 additionally exposes the derivative needed by that coupling.

A future operator-split mode may instead evaluate Step 1 once from `V_n`, then advance EQS with fixed `I_dep` over the slow timestep.

# 7. Step 3: mechanics

Mechanics is optional and must remain unplugable.

With mechanics disabled,

\[
WORLD_{n+1}=WORLD_n
\]

for the mechanical part of the superstep.

When enabled, Step 3 will use the updated electromagnetic state and WORLD materials to construct forces, including at least:

- electrostatic pressure / Maxwell stress;
- internal gas pressure;
- external WORLD-medium pressure;
- support/contact forces as they are introduced.

It will solve for displacement and return an updated WORLD geometry.

A later mesh policy then decides whether to deform, locally adapt or rebuild the mesh. Any potential transfer to a new mesh must be explicit.

# 8. Current implementation status

The first architectural slice implements:

- `mrpc_sim.world.World2D` and related WORLD/object/region/state definitions;
- `mrpc_sim.phase_space.PhysicalPhaseSpacePoint`;
- a separate `NumericalPolicy`;
- controlled built-in charge-closure metadata;
- `mrpc_sim.deposition.SurfaceDepositionKernel`;
- the `local_gap_column_qE_zero_spread` K backend;
- Step-1 `DepositionResult` including assembled `I_dep`;
- charge-conserving kernel integration;
- the source derivative needed by the existing implicit Newton solver;
- production `RPC2DNodalTemporal.source_vector()` routed through Step 1 as a backward-compatible wrapper.

Not yet implemented in this slice:

- a generic WORLD-to-mesh compiler;
- track-level source bins crossing multiple gaps/objects;
- nonlocal electron/ion K generation;
- Garfield++ import;
- configurable Step-1/Step-2 operator splitting;
- mechanical WORLD deformation/remeshing.

These omissions are deliberate. The purpose of this first slice is to establish stable module boundaries without changing validated production physics.
