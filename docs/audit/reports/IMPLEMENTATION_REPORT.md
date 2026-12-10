# EQS audit correction implementation

## Synchronization and HADES interpolation archive

The clean correction branch and its remote both resolved to
`dc9579d53197840f17cd3040a6a3294440c81099` after fetch and fast-forward pull.
The full active suite passed with 296 tests and zero failures using
`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`.

The interpolation archive is under `results/hades_reference_70_hz_cm2/`.
All 18 source manifest checksums matched the saved summary. The archived
products preserve the original interpolation output. The evidence and
limitations note records the nine peak drops and the scope of the estimate.
The historical 700 Hz/cm² PDF is unchanged.

## Opt-in split transient solver

Set `temporal2d.newton.potential_representation` or
`temporal3d.newton.potential_representation` to `split`. The default is
`absolute`. The adaptive driver evaluates the full step and both half
steps with the same reference vector. Their correction differences supply
the temporal error in voltage and gas-gap field. Accepted split states
provide edge-current and terminal charge diagnostics. An ideal HV jump
uses the existing capacitance solve, with the free-node jump added using
a compensated sum. Schema 3 final states include both arrays. Split
controller version 2 restores both arrays, while version 1 remains the
absolute-potential format. Historical plotting arrays remain rounded views.

The targeted split suite passed 19 tests. The full suite passed 298 tests
and zero failures. The new tests compare both split arrays bitwise after
an interruption and scheduled HV change in 2D and 3D.

## Production stationary continuation

`SlowRPCSimulation.solve_stationary` accepts
`continuation_dt_s` and `continuation_max_steps` together to select
bounded split continuation. The result retains the split current
certificate and the sequence of stationary attempts and transient steps.
Failure reports distinguish a locally unanchored Jacobian, stagnation,
budget exhaustion and numerical failure. The direct stationary default
is unchanged. The targeted suite passed 20 tests. The full suite passed
298 tests in the isolated implementation checkout, which excludes one
checkout-dependent local artifact test.

## Split reference for metallic leads

An optional `newton.split_reference_min_conductance_S` selects
equipotential reference coordinates on high-conductance components.
The original initial voltage is retained exactly in the split pair and
the network retains every finite conductance. Unequal fixed voltages in
one reference component are an error. For the HADES rail slice,
conductances were observed below 1 S or above 100,000 S. A 10,000 S
coordinate threshold lies in that separation. A trial at 70 Hz/cm² on
the 1 MΩ/□ end-contact rail passed the physical current certificate in
three iterations, including at a 0.01 s step.

## Dedicated HADES proposal and results

The new `lip_monogap_rpc_2d_hades_70` proposal resolves nine original
geometry/closure combinations at exactly 70 Hz/cm². The ordinary
absolute start and ordinary seeded start rejected the first Newton
trajectory. Split coordinates reached equilibrium for all three bare
paint cases, then the first rail failed until the finite metallic lead
used an equipotential numerical reference. The verified run used the
same archived bracket-seed preparation and existing equilibrium
policy on all nine points. All nine reached the cut after 5.36–7.69 s
wall time per point. Peak drops, field reductions, signed terminal
currents, residuals, elapsed time and point manifests are archived
under `results/hades_reference_70_hz_cm2/direct/`. No original rate
scan was changed.

The proposal and archive checks passed 3 targeted tests. The full suite
passed 301 tests with zero failures after adding the dedicated proposal.

## Physical fishing-line diameter

New proposal parameters default to `geometry.fishing_line_diameter_mm`.
WORLD, 2D meshing, solver geometry and spacer pitch validation use the
same resolver. Legacy temporal2d definitions remain accepted and
conflicting values are rejected. The geometry tests passed 85 targeted
checks, and the isolated full suite passed 301 tests.

## Execution environment provenance

Point manifests now retain the producing Python, NumPy, SciPy, platform
and Git revision, together with the resolved adaptive controller and
solver policy. Proposal manifests also retain the launch environment.
The targeted storage and execution suite passed 10 tests. The full
suite passed 303 tests with zero failures.

## Terminal identifiers

WORLD Dirichlet points and surfaces may declare a `terminal_id` in
their boundary condition. The 2D and 3D assembly retains it per fixed
node. Current and charge histories preserve separately named circuits
even at identical voltages. Unlabeled terminals retain the historical
nominal-voltage grouping. The analytical two-branch check produces
+10 A and +20 A at equal voltage with a −30 A return, and verifies
checkpoint label matching. The isolated suite passed 303 tests.

## Installed scientific resources

A wheel bundles the canonical configuration tree from the checkout.
Defaults, material catalogs and charge tables resolve through a shared
resource locator. Simulation fingerprints work with bundled inputs.
From outside the checkout, the installed wheel resolved the catalogs
and initialized a 924-node planar proposal point. Resource and digest
tests passed, and the isolated full suite passed 304 tests.

## Disk-backed potential histories

Set `storage.potential_history_buffer` to `disk` to append accepted
potential rows into a temporary memory map. Publication keeps the
existing checksummed NPZ schema. Restart streams the compressed history
member into a temporary mapped file and copies it into the growing
buffer a row at a time. Temporary disk capacity must cover both maps
while restoring a checkpoint. The default remains `memory`.
Targeted tests passed for growth, compression and bitwise-identical
3D resume. The isolated full regression suite passed 306 tests.

## Combined verification and commit index

The split step-doubling error uses the correction difference directly
because all three advances share the same reference. The field error
uses the difference of those correction differences at the two gas
interfaces. The capacitive event solves
`C_ff ΔV_f = −C_fb ΔV_b`, then updates the split pair with a compensated
reference sum. The analytical passive planar jump tests recover the
series-capacitor gas voltage and balance the integrated terminal impulse
in 2D and 3D. The targeted split suite passed 23 tests.

All nine direct HADES results passed the configured operational cut at
21.75–40.95 s of simulated time. The largest saved 10 s voltage excursion
was 0.08441 V. The largest stationary free-node current residual was
3.49e-12 A, and the maximum absolute net terminal current was
1.12e-15 A. The 100 MΩ/□ effective gas-field reductions were 7.488% for
bare paint, 3.663% for the end-contact rail, and 1.876% for the rail
with end and center contacts.

| Commit | Scope | Full suite passing |
|---|---|---:|
| `dc9579d` | Synchronized baseline | 296 |
| `44a0482` | Archived the verified interpolation | 296 |
| `f2a66e7` | Split transient opt-in and restart | 298 |
| `6faf260` | Production stationary continuation | 299 |
| `256afe2` | Metallic-lead reference coordinates | 300 |
| `2dbd37c` | Direct HADES comparison | 301 |
| `70fe075` | Physical fishing-line diameter | 302 |
| `beae4a0` | Producing environment and solver policy | 303 |
| `279dca9` | Terminal IDs and history | 305 |
| `56eb531` | Standalone scientific resources | 306 |
| `f20f655` | Disk-backed potential histories | 308 |

The split solver remains opt-in. The direct HADES results apply to the
2D slice and the stated effective-gap closure. Stored plotting
histories use rounded potentials, while the checksummed final state
and restart arrays preserve the voltage split. The disk history option
streams potential rows and retains snapshots separately in memory.

Final combined verification passed **310 tests with zero failures**.
The archived interpolation hashes, all 18 source manifests, the direct
comparison hash and all nine direct point payload checksums were
rechecked against the preserved local results.


## Follow-up independent audit corrections

Final-state common analysis reconstructs stored split potentials and evaluates
edge currents, deposition, effective gap fields and element field components
without rounding the pair. Closure coverage uses the split final state;
older historical rows are explicitly precision-limited and warn when derived.
Exact final-state seeds retain both arrays, and log-rate interpolation preserves
split corrections with extended-precision reference interpolation. The driver
requires split representation when supplied a split seed. The legacy two-level
reaction API sums independently identified terminals at each nominal voltage and
also returns individual group reactions. Explicit `newton.split_newton` controls
(current_atol_A, current_rtol, voltage_atol_V, max_iter, max_line_search) retain
the prior defaults and are persisted. Exact historical split arrays remain a separate development task.


The follow-up additionally exposes direct or GMRES linear solve policy under
`newton.split_newton.linear_solver`. CG is rejected for the general nonlinear
Jacobian. The stationary continuation facade uses the same resolved split
controls and configured equipotential reference threshold. The common
backward-Euler reaction API accepts both split states, and existing derived
products for split runs that used rounded potentials are invalidated for
re-derivation. Derived schema 5 retains the existing numerical payload layout.
