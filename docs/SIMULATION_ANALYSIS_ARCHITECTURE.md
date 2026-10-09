# Simulation / analysis architecture

## Fundamental execution model

The scientific execution unit is **one fully specified phase-space point**. A
point fixes geometry/WORLD, materials, environment, irradiation, deposition
configuration, operating case and numerical policy before the slow solver starts.
The point is then advanced independently until an explicit stopping criterion is
satisfied.

```text
PhaseSpaceRegion
    |
    +-- SimulationPoint P1
    +-- SimulationPoint P2
    +-- SimulationPoint P3
    +-- ...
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
 region comparisons / validation / plots / tables
```

Step 3 is currently idle/diagnostic-only and never feeds back into WORLD or the
electrical state. The point result records that state explicitly.

Analysis never advances a timestep, calls Newton, or silently reruns a point. It
only consumes completed point results.

## Hard dependency boundary

```text
case / geometry / environment / numerical policy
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

## Phase-space points and regions

`WorldRPCSpec`, `DirectRPC2DSpec` and `LayeredGlassRPC2DSpec` are concrete
`SimulationPoint` types. A `PhaseSpaceRegion` is a finite collection of points
with unique `point_id` values.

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

The analysis package declares these needs before launch through
`OutputRequirements`. Multiple requested analyses are combined with
`merge_requirements(...)`, then translated once into a `RecordingPolicy`.

```python
requirements = merge_requirements(
    FINAL_STATE_ONLY,
    VOLTAGE_RELAXATION_HISTORY,
)
policy = requirements.recording_policy()
region_result = execute_region(region, stop_policy, recording_policy=policy)
```

Analysis may request outputs; it does **not** enter the solver loop. If an
analysis later asks for a history that was not recorded, it must fail clearly or
require an explicit new simulation launch. It must never reconstruct a hidden
alternative simulation path.

## Result ABI

A finished `PointResult` contains only primitive simulation information:

- the exact fixed point specification and model used to interpret it;
- completion status and stop reason;
- final physical time and number of accepted supersteps;
- final potential;
- cheap timestep/adaptive diagnostics;
- optional requested potential snapshots;
- optional requested primitive histories;
- explicit Step-3 status.

It deliberately does **not** store study choices such as mean field, RMS
comparison, paper residuals, fitted efficiency, plot ranges or colour maps.

A `RegionResult` is only the collection of completed point results for a
`PhaseSpaceRegion`. Region-level scientific interpretation belongs to analysis.

## Analysis layer

`mrpc_analysis.metrics` owns reductions such as means/extrema and temporal
DataFrame formatting. `mrpc_analysis.comparisons` owns A/B comparisons.
`mrpc_analysis.validation` owns reusable numerical comparison primitives.
`mrpc_analysis.requirements` owns pre-launch output requirements. Plotting and
paper-specific transformations remain outside the simulation core.

A practical rule is:

> If two studies can reasonably choose different definitions or presentation of
> a quantity, it belongs in analysis.

Canonical primitive reconstruction such as `E = -grad(V)` or the model-defined
effective gap field belongs to the simulation/model layer.

## Production validations versus independent references

There are two deliberately different validation classes.

### Production-solver scientific validation

A validation that claims to test the simulated RPC response must use the same
canonical mechanics as every ordinary study:

```text
published geometry/configuration
        -> SimulationPoint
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
