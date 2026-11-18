# Simulation / analysis architecture

## Fundamental execution model

The scientific execution unit is **one selected physical phase-space point plus a
separate numerical policy**. The physical point fixes geometry/WORLD, materials,
environment, irradiation, deposition physics and operating conditions. Mesh,
time-integration and nonlinear-solver choices are numerical policy, not physical
coordinates.

The repository keeps this distinction explicitly through
`mrpc_sim.phase_space.PhysicalPhaseSpacePoint` and `NumericalPolicy`. The current
`WorldRPCSpec` / `DirectRPC2DSpec` / `LayeredGlassRPC2DSpec` classes are
**execution/build specifications** used by the production model-construction
API; their embedded `cfg` may still contain both physical and numerical blocks
for backwards compatibility. They must not be interpreted as redefining physical
phase space.

```text
physical PhaseSpaceRegion       NumericalPolicy
    |                                 |
    +-- physical point P1             |
    +-- physical point P2             |
    +-- physical point P3             |
    +-- ...                            |
            \                         /
             \                       /
              ---- execution plan ----
                       |
                       v
                 execute each point
                       |
                       v
                 repeated supersteps
                 Step 1 -> Step 2 -> Step 3
                       |
                       v
                   StopPolicy
                       |
                       v
                   PointResult
                       |
                       v
                   mrpc_analysis
                       |
                       v
          region comparisons / validation /
                    plots / tables
```

Step 3 is currently idle/diagnostic-only and never feeds back into WORLD or the
electrical state. The point result records that state explicitly.

Analysis never advances a timestep, calls Newton, or silently reruns a point. It
only consumes completed point results.

## Hard dependency boundary

```text
physical point + numerical policy
                    |
                    v
             mrpc_sim.simulation
                    |
                    +-- WORLD / mesh construction
                    +-- Step 1 deposition physics
                    +-- Step 2 EQS numerics
                    +-- optional Step 3 diagnostics
                    |
                    v
                 PointResult
                    |
                    v
                mrpc_analysis
                    +-- reductions / metrics
                    +-- comparisons
                    +-- validation statistics
                    +-- plotting / publication formatting
```

`mrpc_analysis` may import `mrpc_sim`. Production simulation modules must not
import analysis or plotting code. `runner2d_nodal_adaptive.py` is compatibility
only and must not acquire independent simulation mechanics again.

## Phase-space points, scan regions and execution specs

The existing scan catalog in `configs/parameter_scans.json` is the preferred
high-level region description. Its `fixed`, `axes` and `coupled_axes` blocks are
expanded by `scan2d.py`; `scan_region.py` converts those coordinates into an
executable `PhaseSpaceRegion` while separately exposing the `NumericalPolicy`.
The catalog's `analysis` block is deliberately not interpreted by the simulation
planner.

For each catalog point, `physical_coordinates_by_point` records the selected
physical/operating coordinates. Numerical settings such as mesh policy,
adaptive timestep and Newton tolerances live separately in `NumericalPolicy`.
The execution/build spec passed to the current solver is an implementation bridge
only.

A region is intentionally only an enumeration/planning object. Points do not
share mutable physical state. This makes future parallel execution, caching and
resume semantics possible without changing the scientific contract.

Preferred execution is

```python
result = execute_point(
    point,
    FixedTimeStop(300.0),
    recording_policy=RecordingPolicy.final_only(),
)
```

or

```python
region_result = execute_region(region, stop_policy, recording_policy=policy)
```

`execute_region` is sequential today. Parallelism is an implementation
optimization to add later; it must not change point semantics.

## Supersteps and stopping

One accepted slow-solver superstep is conceptually

```text
Step 1: deposition -> I_dep
Step 2: EQS        -> V_{n+1}
Step 3: mechanics  -> currently idle / diagnostic-only
record requested primitive outputs
check StopPolicy
```

The current stop policies are:

- `FixedTimeStop`: finish at a requested physical time;
- `EquilibriumStop`: advance the physical transient until the canonical
  stationary Step-2 residual `||G V - I_dep(V)||_inf` remains below tolerance,
  with an explicit maximum-time safety horizon.

Direct `solve_stationary()` remains available for validations that require the
stationary nonlinear solution without resolving the relaxation history. Its
Newton implementation lives in `mrpc_sim.eqs_solver`; any `dI_dep/dV` treatment
is therefore strictly a Step-2 numerical detail.

## Time-dependent operations

Scan definitions may provide an `operations` schedule with an initial HV/flux
scale and ordered piecewise-constant events. The campaign layer passes this
dimension-independent schedule to the simulation facade. The active backend
applies the setpoints without rebuilding the WORLD. An ideal Dirichlet voltage
step also produces the instantaneous capacitive potential jump that preserves
free-node charge; the solver then continues the ordinary transient from that
post-step state. Histories retain both pre-event and post-event states at the
event time (duplicate time coordinates, with zero accepted timestep for the
event record). Snapshots requested exactly at an event store the post-event
state.

The optional `equilibrium_hv_off` and `equilibrium_stop_after_hv_off` entries
are runtime policies in that same dimension-independent schedule. The first
changes the boundary operation when full-potential evolution stays below its
configured tolerance. The second ends the transient after HV and flux are off
when the full potential again meets the configured tolerance; `end_time_s`
remains its maximum-time fallback. Both operate in the simulation facade,
require saved potential history, and can be selected or tuned in any 2D/3D
scan configuration whose backend supports time-dependent operations. No
proposal-specific analysis code is involved.

## Recording policy: pay only for outputs that analysis needs

Final potential and cheap accepted-step diagnostics are always retained. Large
histories are opt-in through `RecordingPolicy`:

- full `V(x,t)` history;
- effective-gap-field history;
- deposition-current-density history;
- stationary-residual history;
- selected full-potential snapshots.

Examples:

```python
# Broad equilibrium/rate scan: no large histories.
RecordingPolicy.final_only()

# Historical time-dependent field/current summaries.
RecordingPolicy.temporal_analysis()

# Study the complete voltage relaxation V(t).
RecordingPolicy.full_state_history()
```

The scan definition declares the primitive outputs before launch. The
simulation-side `mrpc_sim.recording` module translates this request into a
`RecordingPolicy`; the simulation launcher does not import analysis code.
Legacy analysis callers may still use `mrpc_analysis.requirements` while their
scan definitions are migrated.

```python
policy = RecordingPolicy.full_state_history()
region_result = execute_region(region, stop_policy, recording_policy=policy)
```

Analysis may consume requested outputs; it does **not** enter the solver loop.
If an analysis later asks for a history that was not recorded, it must fail
clearly or require an explicit new simulation launch. It must never reconstruct
a hidden alternative simulation path.

## Result ABI

A finished `PointResult` contains only primitive simulation information:

- the exact execution specification/model needed to interpret the point;
- completion status and stop reason;
- final physical time and number of accepted supersteps;
- final potential;
- cheap timestep/adaptive diagnostics;
- optional requested potential snapshots;
- optional requested primitive histories;
- explicit Step-3 status.

The physical point coordinates and numerical policy used to build a catalog run
remain available from the region plan/provenance rather than being collapsed
into one ambiguous parameter vector.

It deliberately does **not** store study choices such as mean field, RMS
comparison, paper residuals, fitted efficiency, plot ranges or colour maps.

A `RegionResult` is only the collection of completed point results for an
executed region. Region-level scientific interpretation belongs to analysis.

## Analysis layer

`mrpc_analysis.metrics` owns reductions such as means/extrema and temporal
DataFrame formatting. `mrpc_analysis.comparisons` owns A/B comparisons.
`mrpc_analysis.validation` owns reusable numerical comparison primitives.
New scans declare pre-launch primitive output requirements in the scan
definition; the simulation-side `mrpc_sim.recording` module resolves them.
`mrpc_analysis.requirements` remains as a compatibility mapping for older study
callers. Plotting and paper-specific transformations remain outside the
simulation core.

A practical rule is:

> If two studies can reasonably choose different definitions or presentation of
> a quantity, it belongs in analysis.

Derived quantities such as `E = -grad(V)` or effective gap field can be
reconstructed by post-run analysis from saved potential, mesh, and geometry;
do not retain duplicate histories when the primary state is sufficient.

## Production validations versus independent references

There are two deliberately different validation classes.

### Production-solver scientific validation

A validation that claims to test the simulated RPC response must use the same
canonical mechanics as every ordinary study:

```text
published physical point + numerical policy
        -> canonical execution spec
        -> SlowRPCSimulation / execute_point
        -> PointResult
        -> paper-specific analysis/comparison
```

It must not instantiate `RPC2DNodalTemporal` directly, call `implicit_step`,
import `spsolve`, or carry a private Newton/fixed-point loop.

### Independent reference checks

An analytical formula, hand-derived limiting solution, digitized-paper check,
or deliberately independent numerical reference may use different mechanics.
Its purpose is precisely to avoid sharing the implementation under test. Such a
calculation must be labelled as an independent/reference validation and must
never be used as an alternative production simulation path.

This distinction prevents "all tests use the same mechanics" from destroying
independent verification: all tests of the production simulation use the same
mechanics; independent references remain independent by design.

## Tests

Tests are separated by intent:

1. **unit tests** may directly exercise low-level contracts;
2. **integration tests** execute through the canonical simulation facade;
3. **scientific production validations/regressions** execute points through the
   canonical simulator and apply assertions in analysis;
4. **independent reference tests** may use a separate derivation/solver when
   independence is the purpose, and must be clearly classified.

Architecture tests enforce the dependency direction and prevent ordinary study
or production-validation scripts from introducing private simulation mechanics.

## Legacy compatibility

Older scripts may still use `runner2d_nodal_adaptive.run_case`. That module now
requests the historical richer recording payload explicitly, delegates all model
construction/time integration to `SlowRPCSimulation`, and converts the finished
point result into the old pandas/history ABI. New scans should use point/region
execution directly so they do not pay for histories they do not need.
