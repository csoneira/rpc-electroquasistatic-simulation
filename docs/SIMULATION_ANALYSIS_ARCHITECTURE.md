# Simulation / analysis architecture

## Hard boundary

The canonical dependency direction is

```text
case/configuration
      |
      v
mrpc_sim.simulation
      |
      +-- WORLD / mesh construction
      +-- Step 1 deposition physics
      +-- Step 2 EQS numerics
      +-- optional diagnostics
      |
      v
SimulationResult / StationarySimulationResult
      |
      v
mrpc_analysis
      +-- reductions / metrics
      +-- comparisons
      +-- validation statistics
      +-- plotting / publication formatting
```

`mrpc_analysis` may import `mrpc_sim`. Production simulation modules must not
import analysis or plotting code. The historical
`runner2d_nodal_adaptive.py` module is a compatibility adapter only; new work
should not use it as the scientific API.

## Canonical simulation facade

New studies and validations should define a simulation specification and run it
through `SlowRPCSimulation`.

For ordinary detector simulations use `WorldRPCSpec` (or `spec_from_case`). For
controlled published planar geometries with an explicit interface mesh use
`DirectRPC2DSpec`. Both paths construct the same production
`RPC2DNodalTemporal` and use the same Step-2 numerical solvers.

Transient:

```python
spec = spec_from_case(cfg, "highR_hi", "aligned", "disk")
result = SlowRPCSimulation(spec).run_transient(end_time_s=300.0)
```

Stationary:

```python
result = SlowRPCSimulation(spec).solve_stationary()
```

The stationary Newton implementation lives in `mrpc_sim.eqs_solver`; any
`dI_dep/dV` treatment is therefore a Step-2 numerical detail.

## Result ABI

The core result stores only primitive simulation outputs and solver diagnostics:

- final potential;
- requested potential snapshots;
- accepted times and timesteps;
- adaptive-step field-change diagnostic;
- effective gap-field map per accepted step;
- Step-1 gap current-density map per accepted step;
- model/WORLD/numerical state needed to interpret those observables.

It deliberately does **not** store study choices such as mean field, RMS
comparison, paper residuals, fitted efficiency, plot ranges or colour maps.

## Analysis layer

`mrpc_analysis.metrics` owns reductions such as means/extrema and the historical
temporal DataFrame. `mrpc_analysis.comparisons` owns A/B field comparisons.
`mrpc_analysis.validation` owns reusable numerical comparison primitives.
Plotting and paper-specific transformations belong in analysis/scripts, never
inside the simulator.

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
        -> SlowRPCSimulation
        -> SimulationResult
        -> paper-specific analysis/comparison
```

It must not instantiate `RPC2DNodalTemporal` directly, call `implicit_step`,
import `spsolve`, or carry a private Newton/fixed-point loop. Mondal, the
workflow-driving Carboni production validation, Abbrescia independent-rate
validation, K-width sensitivity and leakage regression are guarded this way by
CI.

### Independent reference checks

An analytical formula, hand-derived limiting solution, digitized-paper check,
or deliberately independent numerical reference may use different mechanics.
Its purpose is precisely to avoid sharing the implementation under test. Such a
calculation must be labelled as an independent/reference validation and must
never be used as an alternative production simulation path.

This distinction prevents the phrase "all tests use the same mechanics" from
accidentally destroying independent verification. All tests of the *production
simulation* use the same mechanics; independent references remain independent.

## Tests

Tests are separated by intent:

1. **unit tests** may directly instantiate or exercise low-level physics and
   numerical objects;
2. **integration tests** should run through `SlowRPCSimulation`;
3. **scientific production-validation/regression tests** should run the canonical
   simulator and apply assertions through `mrpc_analysis` or paper-specific
   analysis code;
4. **independent reference tests** may use a separate derivation/solver when
   independence is the point of the test, and must be clearly classified as
   such.

Unit tests are intentionally exempt from the facade rule because their purpose
is to isolate individual contracts.

## Legacy compatibility

Older scripts can still use `runner2d_nodal_adaptive.run_case`. That runner now
delegates all model construction/time integration to `SlowRPCSimulation` and
only converts the primitive result into the historical pandas history shape.
It must not acquire independent solver mechanics again.

The intended migration direction is to replace legacy runner usage in studies
and validation scripts with the canonical facade. Architecture tests prevent
new study scripts and registered production-validation drivers from directly
constructing `RPC2DNodalTemporal`, importing sparse solvers, or calling
`implicit_step`.
