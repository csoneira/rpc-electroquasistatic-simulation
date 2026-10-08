# Slow-timescale RPC WORLD architecture

## Purpose

This document defines the controlling architecture of the repository.

The solver is a **slow-timescale RPC multiphysics framework**. Microscopic avalanche development and ion transport are too fast to be time-resolved by the slow solver. Their effect enters the slow problem through charge deposited on surfaces per unit time.

The architecture is organized around:

1. a physical phase-space definition;
2. Step 1: deposited-current generation;
3. Step 2: electroquasistatic evolution;
4. Step 3: optional mechanical diagnostics and post-processing.

In the current project scope, only Steps 1 and 2 evolve the simulation state. Step 3 never changes geometry or feeds back into the electrical solution.

## 1. WORLD is the simulation domain

Every simulation happens inside a 2D `WORLD` in the x-z plane.

`WORLD` is the complete physical and computational domain:

- the whole WORLD is meshed;
- the EQS matrices are assembled on that mesh;
- every detector, spacer, enclosure, gas volume, support and external atmosphere represented by the model lives inside WORLD;
- the outer WORLD boundary is the boundary of the mathematical problem;
- detector boundaries inside WORLD are internal material interfaces unless their physics explicitly makes them electrodes or prescribed-potential surfaces.

The detector is therefore **not** synonymous with the computational domain.

A WORLD has a mandatory fill material. Embedded regions override that fill. No point of the computational domain is physically undefined.

### 1.1 Zoomed Riegler example

A stationary plane-parallel validation may intentionally choose a WORLD that is only the simulated detector slice. There is no requirement to add external air merely because a real detector exists in air.

### 1.2 Sealed-chamber example

A mechanical diagnostic study may instead define WORLD larger than the detector and fill the surrounding part with air.

The detector enclosure and internal gas then live as embedded regions. External atmospheric pressure is a property of the surrounding WORLD environment, not a manually attached pressure boundary condition.

This lets pressure loads be derived from the media actually present on the two sides of a detector surface.

## 2. Physical state and numerical state

The fundamental slow electrical state is

\[
(t,\; \mathcal W,\; V(\mathbf x,t)),
\]

where

- `t` is global time;
- `WORLD` contains the geometry, material assignment and environment;
- `V` is the electric potential field.

For the current project scope,

\[
\mathcal W(t)=\mathcal W_0
\]

throughout one simulation. Mechanics does not modify WORLD.

The mesh is numerical state, not a physical phase-space coordinate. It is carried with the discretized solution because the nodal representation of `V` depends on it.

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
- Step-1/Step-2 coupling policy;
- when optional mechanical diagnostics are sampled.

Changing mesh resolution must not silently create a different physical phase-space point.

## 4. Slow electrical superstep

The state-evolving slow loop is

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
next electrical superstep
```

At any selected state, an optional diagnostic branch may be evaluated:

```text
WORLD + V + environment
        |
        v
STEP 3: mechanical diagnostics [optional]
        |
        +--> stress/traction maps
        +--> plate load profiles
```

The diagnostic branch does not alter the main electrical state.

After the electrical run has ended, stored Step-3 loads may optionally be passed to a beam post-processor to estimate deflection. That estimate remains one-way and does not update WORLD.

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

The local approximation is

\[
j = \Phi q(E).
\]

The repository separates the physical identity/provenance of a closure from its numerical implementation.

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

The Riegler-Lippmann LUT and ALICE-derived empirical closure are not treated as interchangeable black-box functions; their different origins and scopes remain visible.

## 5.3 K formalism

The general deposition formalism is a discrete operator `K`.

For source bin `s` and receiving surface element `r`, define

\[
K_{rs}
\]

as the signed surface charge density deposited on receiver `r` by one event in source bin `s`.

The current discrete API uses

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

The first implementation is a compatibility backend.

Each source bin corresponds to one modeled `(gap, x)` gas column. The selected q(E) closure determines total event charge, and the K column deposits that charge locally on the two gas-facing surfaces with no lateral spread.

This recovers

\[
j(x)=\Phi(x)q(E(x)).
\]

The backend is identified as

`local_gap_column_qE_zero_spread`.

## 5.5 Future K generators

The K interface is intentionally independent of how K is produced. Planned generators may include:

- local q(E), zero spread;
- q(E) plus approximate electron/ion transport spread;
- small Monte Carlo transport;
- external Garfield++ or equivalent microscopic transport;
- species-resolved electron/ion K contributions.

Future microscopic generators should preserve charge accounting explicitly. Charge leaving modeled WORLD must be represented as a physical reservoir/boundary process rather than silently deleting one species.

## 5.6 Charge conservation

For a closed microscopic model, K should permit event-level charge accounting.

The local compatibility backend is constructed with equal-and-opposite receiving contributions, so the assembled deposition source satisfies

\[
\sum_i I_{dep,i}=0
\]

up to floating-point error.

# 6. Step 2: EQS

Step 2 is intentionally agnostic to microscopic detector physics.

Its equation remains

\[
C(WORLD)\dot V + G(WORLD)V = I_{dep}.
\]

Input:

- fixed current WORLD geometry/material state;
- previous potential;
- Step-1 `I_dep`;
- numerical timestep/coupling policy.

Output:

- updated nodal potential field.

The EQS layer should not contain avalanche, Townsend, Garfield++, ion-drift or charge-closure logic.

The production solver currently uses a fully implicit Newton coupling in which Step 1 is reevaluated at trial potentials. Step 1 exposes the derivative needed by that coupling.

A future operator-split mode may instead evaluate Step 1 once from `V_n`, then advance EQS with fixed `I_dep` over the slow timestep.

# 7. Step 3: optional mechanical diagnostics

Mechanics is optional and strictly one-way.

When disabled, nothing is evaluated.

When enabled and explicitly triggered at a selected electrical state, Step 3 uses WORLD, the EQS field and environmental pressure to calculate diagnostic mechanical quantities including:

- Maxwell normal stress;
- internal gas pressure contribution;
- external WORLD-medium pressure contribution;
- simplified applied normal-stress/traction maps;
- two-sided plate line-load profiles.

The current diagnostic convention is

\[
\sigma_{zz}=T_{zz}-p.
\]

This is an applied normal-stress diagnostic, not a full solved internal solid stress tensor.

Step 3 does **not**:

- solve a displacement during the electrical run;
- update WORLD geometry;
- move or regenerate the mesh;
- change gap thickness;
- rebuild `C` or `G` because of deformation;
- transfer `V` between geometries;
- feed mechanics back into Step 1 or Step 2.

## 7.1 Optional beam post-processing

After the electrical run has ended, a stored mechanical diagnostic result may optionally be passed to the existing Euler-Bernoulli/Timoshenko beam machinery.

The beam estimate produces a deflection profile

\[
w(x)
\]

for engineering interpretation only.

The estimated deflection is never applied to WORLD and therefore never modifies subsequent electrical calculations.

See `docs/STEP3_WORLD_MECHANICS.md` for the detailed mechanics contract and sign conventions.

# 8. Current implementation status

The current architecture implements:

- `mrpc_sim.world.World2D` and related WORLD/object/region/state definitions;
- complete meshing of operational WORLD, including optional external air;
- internal detector electrode surfaces independent of outer WORLD boundaries;
- spatial WORLD environment state with pressure, temperature and gas identity;
- `mrpc_sim.phase_space.PhysicalPhaseSpacePoint` and separate numerical policy;
- controlled built-in charge-closure metadata;
- `mrpc_sim.deposition.SurfaceDepositionKernel`;
- the `local_gap_column_qE_zero_spread` K backend;
- Step-1 `DepositionResult` including assembled `I_dep`;
- charge-conserving kernel integration;
- the source derivative needed by the existing implicit Newton solver;
- production `RPC2DNodalTemporal.source_vector()` routed through Step 1;
- optional mechanical stress/traction and plate-load diagnostics;
- optional post-run Euler-Bernoulli/Timoshenko beam bending estimates.

Important items not yet implemented include:

- track-level source bins crossing multiple gaps/objects;
- nonlocal electron/ion K generation;
- Garfield++ import;
- configurable Step-1/Step-2 operator splitting;
- a full structural stress/contact solver.

Mechanical feedback into WORLD geometry is intentionally out of scope for the present solver architecture.
