# Step 2: EQS evolution

This directory owns the electroquasistatic update. The production transient
driver calls one spatial model step at a time; the spatial model evaluates the
Step 1 deposition source while assembling that update.

## Production call order

```text
proposal/run.py: execute_proposal_to_store
    -> stage1_run/step_2_eqs_evolution/simulation.py: execute_point
        -> SlowRPCSimulation.run_transient
            -> backend_2d.py or backend_3d.py: build the spatial model
            -> adaptive time loop and operation schedule
                -> RPC2DSpatialModel.implicit_step
                   in spatial_model_2d_linear_solver.py
                 OR
                   RPC3DSpatialModel.implicit_step
                   in spatial_model_3d.py
                    -> Step 1: model.deposition_result(V)
                       -> stage1_run/step_1_deposition/*
                       -> I_dep(V) and its derivative
                    -> Step 2: assemble the EQS residual/Jacobian
                       -> linear_solver.py: direct / CG / GMRES
                       -> updated V(x,z) or V(x,y,z)
            -> time loop checks field change, events, stops, snapshots
```

`simulation.py` owns integration control: choosing/accepting `dt`, applying
scheduled HV and flux operations, stopping, resuming, and recording timing and
state. It calls `implicit_step` for voltage-only advancement or
`implicit_step_report` for an explicit per-advance result and diagnostics.
Both call the same numerical implementation; neither uses a mutable model
attribute to transfer step telemetry. A failed reported advance raises
`ImplicitStepFailure` with only the recorded diagnostics, not a candidate
state. The driver does not assemble the sparse EQS matrices.

Initialization and HV/flux operations expose `initial_state_report`,
`initial_split_state_report` and `apply_operations_report`. Each returns a
`BoundaryStateReport` with a state (or `None` for setpoint-only updates) and
call-local diagnostics. The state-only methods remain available. The driver
records electrostatic initialization evidence only when the model actually
initializes the state; supplied seeds and restored checkpoints are identified
separately. Realized HV-jump conservation is still independently certified by
the driver.

## Spatial model construction and sparse matrices

```text
backend_2d.py -> RPC2DSpatialModel
    -> spatial_model_2d_geometry.py: 2D mesh/material/deposition geometry
    -> spatial_model_2d_network.py: C, G, fixed/free node reduction
    -> spatial_model_2d_linear_solver.py: capacitance and transient solves

backend_3d.py -> RPC3DSpatialModel
    -> spatial_model_3d_geometry.py: 3D axes/material/deposition geometry
    -> spatial_model_3d_network.py: C, G, fixed/free node reduction
    -> spatial_model_3d_linear_solver.py: capacitance solves and timestep LU cache
    -> spatial_model_3d.py: 3D transient Newton step and local I_dep/Jacobian
```

The 2D and 3D network modules build the finite-volume capacitance and
conductance operators. The model applies fixed-node boundary conditions and
exposes `C_ff`, `G_ff`, the deposition source, and the implicit update to the
integrator.

Shared stationary and split Newton solvers, and the 2D ordinary Newton
step, obtain the source contribution through
`model.deposition_residual_jacobian(deposition)`. The input must be the
already evaluated deposition result at the same iterate, geometry and
applied flux. The returned sparse matrix is -dI_dep,f/dV_f in siemens,
ordered by free_idx. This is a residual derivative, not a second deposition
evaluation. At nonsmooth fields it preserves the established linearization
convention instead of claiming a nonexistent classical derivative.
The split solver evaluates deposition from signed split field differences,
never from rounded absolute voltages. The ordinary 3D step retains its local
optimized current/derivative assembly without building a full transport kernel.

## Resolved transient nonlinear policy

The proposal region manifest records planned representation-specific controls
in `effective_transient_newton` for each point. The point manifest records
the resolved controls under `execution.effective_solver_settings` as
`ordinary_newton` or `split_newton`, together with the selected
`potential_representation`. Ordinary controls include the common nonlinear
voltage/current criteria, roundoff allowance and line-search budget; split
controls include their resolved linear solver block. The ordinary controls
are resolved from the assembled model configuration at execution, while
the region uses the planned point configuration. Raw backend policy remains
separate. These are resolved policies, not evidence that a nonlinear solve
was performed (for example during passive intervals or zero-step runs).
Ordinary linear policies are recorded separately in region
`effective_ordinary_linear` and point `ordinary_linear`: active linear
solve arguments and preconditioner policy, passive direct factor/cache
policy, and the common residual acceptance factor. Split points do not
resolve dormant ordinary controls. These describe available branches,
not work actually performed. A null GMRES maxiter delegates to SciPy;
AMG internals delegate to the installed pyamg version.
Both representations record a separate capacitance policy in region
`effective_capacitance` and point `capacitance`: selected direct or
Jacobi-CG method, factorization strategy, caching and linear verification
tolerances. A CG direct fallback (including later cached solves) retains
the configured CG tolerance; it is not the direct-only policy. The
3D direct-only factor uses diagonal scaling, unlike CG fallback LU.
These policies do not certify the physical charge balance; independent
edge-charge checks retain their existing criteria. The legacy capacitance
solver label is supplemented by `capacitance_used_solver` when a solve
is reported. Boundary reports contain ordered `capacitance_solves` diagnostics and
`capacitance_solve_count` for completed solves within that operation.
Top-level solver labels and legacy residual keys describe the final solve;
times and CG iterations are totals, fallback is any fallback, and
`capacitance_max_relative_residual` and
`capacitance_max_backward_error_inf` describe maxima across solves.
No solver label or residual is inferred for an operation without a solve.
Construction-time factorization is not counted as operation work.
Failed operations still raise rather than return a success report.
Selected-dimension Newton and stationary blocks reject unknown keys during
proposal planning. Transient policy resolution and ordinary stationary
execution enforce the same key contracts. The selected split Newton
sub-block retains its existing stricter validation. Recognized settings
for dormant representations are allowed, not interpreted as performed
work. Stationary policy is not yet fully resolved. Older split region manifests may report
ordinary Newton settings; use the producing point's split settings where
available rather than interpreting those legacy region values as split
solver controls.

## What to edit

| Goal | Start here |
| --- | --- |
| Change the direct/Krylov algorithms, preconditioner construction, convergence checks, or fallback behavior | `linear_solver.py` |
| Change the 2D implicit Newton step or its matrix reuse | `spatial_model_2d_linear_solver.py` |
| Change the 3D implicit Newton step, local deposition Jacobian coupling, or GMRES preconditioner policy | `spatial_model_3d.py` and `spatial_model_3d_linear_solver.py` |
| Change adaptive time-step acceptance, operation timing, or resume/stop behavior | `simulation.py` |
| Change sparse C/G assembly or fixed-node reduction | `spatial_model_2d_network.py` or `spatial_model_3d_network.py` |
| Change mesh coordinates/material assignment | `spatial_model_2d_geometry.py` or `spatial_model_3d_geometry.py` |
| Change charge closures, irradiation profiles, or shared deposition models | `../step_1_deposition/` |
| Change the specialized 3D local deposited-current/Jacobian assembly | `spatial_model_3d.py` |

The main measured 3D cost in the active disk-spacer case is constructing the
base-matrix LU used to precondition GMRES. The LU is an approximation only in
its role as a preconditioner: GMRES still applies the current Newton Jacobian
and checks its residual. The experimental `preconditioner_max_dt_ratio`
setting limits reuse of a previous-time-step LU by the ratio of the old and
current `dt`; a nonconverged Krylov solve retains the configured direct
fallback. Passive transient solves continue to use an exact factor for the
requested `dt`.

`eqs_solver.py` is the separate stationary Newton solve. It shares
`linear_solver.py` but is not called by the transient time loop. The
`validation_layered_stack.py` module is a developer validation fixture, not a
production step in the proposal execution path. Electromechanical Step 3 is
not called by this Step 2 driver.
