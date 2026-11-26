# Full temporal 2D MRPC model

## Canonical implementation

The production path is:

```text
PhaseSpaceRegion / WorldRPCSpec
        ↓
mrpc_sim.simulation.SlowRPCSimulation
        ↓
mrpc_sim.model2d_nodal.RPC2DNodalTemporal
        ↓
mrpc_sim.eqs_solver
        ↓
PointResult → result_store → mrpc_analysis
```

The model is configured through the `temporal2d` block. The earlier independent
cell-centered `transient2d` implementation and runner were removed once the
nodal solver became canonical; Git history retains that prototype for provenance.
`runner2d_nodal_adaptive.py` remains only as a compatibility adapter for a small
set of historical scripts and does not own simulation mechanics.

## Purpose

The temporal 2D model is one continuous x-z electroquasistatic discretization of
the complete MRPC stack. Every glass/gas/spacer interface is represented in the
same WORLD and the same physical model is advanced for the entire run. There is
no handoff between a local spacer solver and a global reduced-order solver.

The semi-discrete electrical equation is

```text
C dV/dt + G V = I_dep(V)
```

where `C` and `G` are sparse nodal finite-volume/distributed-network matrices.
Glass, gas and spacer contribute their configured dielectric and Ohmic bulk
response. Irradiation loading remains a distinct interface/receiver process:

```text
j = flux * q_dep(E_eff)
```

The incident flux is an operating-point coordinate. `q_dep(E_eff)` is the
strong detector-response closure.

## Numerical treatment

Potential is continuous across material interfaces. Backward Euler with an
implicit Newton solve advances the slow electrical state. Step-size adaptation
changes numerical resolution only; it never switches the physical model.

The default `temporal2d` policy uses:

- locally refined x spacing around spacer features;
- explicit gas/glass z interfaces;
- 0.025 mm nominal fine x spacing near spacer features;
- 0.025 mm nominal gas-gap z spacing;
- Newton tolerance `1e-7 V`;
- adaptive timesteps from `0.002 s` up to `500 s`.

These are numerical controls, not physical coordinates. Physical point identity
is handled separately from mesh/timestep policy.

## Geometry and materials

The reference stack contains four glass plates and three 0.25 mm gas gaps.
Supported spacer cross-sections include:

- `disk`: rectangular x-z profile spanning a gas gap;
- `fishing_line`: circular x-z profile.

The current model is two-dimensional with an implicit unit out-of-plane depth.
A disk cross-section is therefore not a full 3D circular button, and a fishing
line is an extruded cylinder in the suppressed direction.

Passive glass, gas and spacer conductivities are assembled into the same EQS
conductance matrix. Keep these leakage currents distinct from event-rate
loading. The default gas/spacer conductivities are effective model inputs rather
than measurements for a fully specified material/environment.

## Deposition and nonlinear feedback

The source chain is

```text
incident source
    → q_dep(E_eff)
    → physical Step-1 receiver deposition
    → I_dep
    → implicit Step-2 EQS redistribution
    → updated E_eff
```

Step 1 owns deposition/receiver mapping. Step 2 owns the nonlinear derivative,
Newton iteration and electrical update. Columns physically occupied by spacers
do not generate ordinary gas-gap avalanche loading. Nonlocal deposition backends
may intercept charge on explicit physical spacer receivers; they must not invent
compensating glass charge.

See `RATE_LOADING_CLOSURE.md` and `K_GAUSSIAN_SPECIES_SPREAD.md`.

## Execution and persistence

Use the canonical phase-space launcher:

```bash
make scan-list
make scan-plan SCAN=<scan_id>
make scan SCAN=<scan_id>
make analyze SCAN=<scan_id>
```

The launcher executes independent physical points and writes raw primitive
results. Analysis is deliberately downstream and must not advance or rerun
physics.

Recording is demand-driven. Final state and provenance are the normal baseline;
temporal fields, snapshots or full potential history are retained only when the
planned analysis requests them.

The historical pandas-oriented `scripts/run_corners_2d.py` pipeline is retained
for old publication outputs and can be invoked explicitly with
`make compatibility-2d-corners`. New studies should not use it.

## Validation status

The nodal 2D model has been exercised through:

1. the full shape × rate/resistivity × layout reference matrix;
2. late-time stationarity checks;
3. current-conservation and boundary-reaction checks;
4. timestep convergence;
5. representative mesh convergence;
6. comparison against the retained 1D reference model;
7. stationary planar validation against the Lippmann-Riegler limit;
8. Carboni qualitative high-rate mechanism checks;
9. Abbrescia independent rate/current cross-validation.

After the architecture refactor of October 2026, the three principal validation
anchors were rerun locally without retuning physics:

- Riegler: same-closure EQS/DC agreement remained within the established
  numerical tolerance;
- Carboni: stationary residual, terminal KCL and boundary-reaction consistency
  remained at numerical precision, with the qualitative saturation and
  high-rate linear I-V behavior preserved;
- Abbrescia: the accepted leave-one-condition-out current and gas-voltage
  predictions were reproduced.

Use:

```bash
make validate-riegler
make validate-carboni
make validate-abbrescia
```

when execution architecture changes.

## Mesh-sensitive local fields

Global/effective gap-field observables are substantially better converged than
raw pointwise fields at ideal sharp/tangent contacts. In the historical fishing-
line refinement, the mean/median effective fields were stable while the raw
contact maximum increased with refinement.

Therefore do not use the mathematical tangent-point maximum as a detector-design
observable without a finite contact patch, rounding radius, deformation model,
or other physically justified regularization. Prefer profiles, percentiles,
active-column fractions and finite-region extrema.

## Relationship to the 1D model

`model.py` / `runner1d.py` retain the original distributed-RC approximation as a
reference/regression model. `runner.py` is only a backwards-compatible import
facade for historical callers. Neither is part of the production 2D execution
chain.

Differences between 1D and 2D spacer cases are scientific model differences and
must not be tuned away merely to recover the old reduced-order result.

## Current physical limitations

The simulation is a macroscopic EQS detector model, not a microscopic avalanche
transport calculation. In particular:

- `q_dep(E_eff)` supplies phenomenological/microscopic closure information;
- the production source is not yet generated by a full Garfield++ track/avalanche
  backend;
- spacer surface charge is not yet an independent evolved PDE/state variable;
- material conductivities are effective inputs unless explicitly calibrated;
- the WORLD is fixed during the electrical solve;
- mechanics is currently one-way diagnostic/post-processing;
- the x-z representation omits genuine 3D current paths around finite disks.

These limitations should be extended as explicit new model layers, not hidden
inside the existing EQS core.
