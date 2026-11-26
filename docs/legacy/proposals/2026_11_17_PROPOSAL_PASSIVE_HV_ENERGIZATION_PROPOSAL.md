# Passive HV energization and EQS equilibration proposal

**Status:** the first canonical scan plan contains both direct-bias and
finite-feed setups. Fixed-time HV/flux scheduling, potential-history recording,
and the initial 2D feed geometry are wired into the normal scan path. Physical
simulation results have not yet been produced or validated.

Both setups use the same WORLD bounds, fill material, mesh spacing, and RPC
origin; the direct-bias RPC occupies the same location within that WORLD but
has no external feed. The initial feed route, two spacer positions, and 0.5 mm
side-closure width are implementation defaults, not authoritative dimensions.
Replace them when the final setup references are selected.

## Purpose

Study how the detector potential and electric field approach their passive
electroquasistatic equilibrium after high voltage is applied, with avalanche
deposition disabled. This is both a scientific result for the article and a
validation of the transient EQS implementation.

The detector gas gap remains part of the geometry, with its configured
permittivity and passive conductivity. “No avalanches” means that the impressed
deposition current is identically zero; it does not mean that the gas region is
removed from the detector model. Use the explicit `zero` deposited-charge
closure, for example through `configs/core/no_avalanche_limit.json`.

## Staged cases

### Step 1: directly biased detector

Apply an ideal voltage step directly at the detector electrode boundaries at
`t = 10 s`. Start from the zero-voltage state, keep flux and avalanche
deposition off, turn HV off at `t = 10,000 s`, and record the post-switch
discharge. The current run continues to `20,000 s`; this provisional horizon
will be reviewed after inspecting the recorded relaxation. This isolates the
detector stack response from source-feed charging.

The boundary voltage changes instantaneously in this ideal-source case. The
interior capacitive state can therefore change at the switching instant; the
recorded history should distinguish the state immediately before the step from
the first state after it.

### Step 2: detector connected to a geometric HV feed

Use a physical source terminal connected to the detector electrodes through
finite-material leads and electrode coatings. Apply the source voltage as a
step while retaining the zero-avalanche condition. Lead conductivity, lead
geometry, electrode geometry, and their surrounding permittivity contribute to
the existing EQS conductance and capacitance matrices. The source itself stays
an ideal prescribed-voltage terminal in this first version.

With the source energized but the circuit open, its output terminals may be at
the finite set voltage while the detector remains disconnected and carries no
source-driven charging current. Closing the circuit connects the finite
conductive feed to the RPC and starts the charging transient. The source
terminal voltage and detector electrode voltages must therefore be treated as
separate observables. This proposal's ideal terminal does not include supply
output impedance, current limiting, a protection resistor, switch dynamics, or
parasitic cable capacitance; include those as explicit circuit elements only
when they are needed for the hardware question.

This case includes both charging of the routed electrodes and relaxation of
the detector stack. These responses are coupled through the same EQS system;
they should be interpreted from saved terminal, electrode, and internal
potential histories rather than assumed to be independent exponentials.

## Existing implementation and required capability

The passive charge closure is registered as `zero` and is documented in
`RATE_LOADING_CLOSURE.md`. The geometric feed is implemented in
`scripts/studies/compare_external_hv_feed.py` and described in
[`DONE/completed_studies/TRAPEZOID_EXTERNAL_HV_FEED_STUDY.md`](../studies/2026_10_13_STUDY_TRAPEZOID_EXTERNAL_HV_FEED_STUDY.md). It represents finite-conductivity leads,
electrode coatings, and point-only Dirichlet source terminals. Its zero-rate
study checks fast feed relaxation.

The feed study previously fixed terminal voltages for the whole run. The
canonical configuration now exposes finite leads, connector insulation, a
source housing, and side closures around the gas gap; timed HV/flux events update terminal values without rebuilding
the WORLD or resetting internal state. The first campaign uses `t = 10 s`
HV-on and `t = 10,000 s` HV-off for both setups, keeps flux at zero, and stores
the full potential history plus selected snapshots. Terminal reactions and
effective gas-gap fields can be derived during post-run analysis.

Both cases must use the canonical `mrpc_sim.simulation` execution and result
recording/persistence layers. Do not add a separate solver or evolve the
historical feed study into another production execution path.

## Validation criteria

For each final source condition, calculate the passive equilibrium independently
from the stationary linear EQS equations with zero deposition current. The
transient must approach this state within a stated tolerance. Also check that:

- the prescribed terminal voltages are obeyed before and after the switch;
- the deposited-current vector is identically zero throughout the run;
- passive displacement and conduction currents satisfy the assembled EQS
  equations and current balance;
- the response is stable under timestep refinement;
- the direct-bias and feed-connected cases differ only by their source/feed
  geometry and associated boundary conditions.

Where practical, compare the passive transient against the generalized
conductance-capacitance modes for the same geometry and final boundary
conditions. Report numerical validation separately from any comparison with
external measurements; this proposal does not claim an experimental reference
dataset for the turn-on transient.

## Article observables

For both steps, report time histories and representative spatial profiles of:

- detector voltage and effective gas-gap field;
- electrode and, for Step 2, source-terminal voltage;
- terminal reaction current and passive leakage current;
- distance from the independently computed final equilibrium.

State the source step time, voltage, material parameters, geometry, mesh,
time-stepping policy, equilibrium criterion, and recording interval. Show the
two stages separately so the ideal direct-bias result remains interpretable
when the geometric feed is introduced.

## Scope boundary

This is passive HV turn-on. It is distinct from the proposed
`HV_SHUTDOWN_RELAXATION_PROPOSAL.md`, which begins from an energized operating
state and studies source turn-off, with separate irradiation protocols. Keep
the two proposals, protocols, and result labels distinct.
