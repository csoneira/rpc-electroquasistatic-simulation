# 3D performance review: passive HV turn-on

This review follows the active 3D implementation in `src/mrpc_sim/backends/three_d_model.py`, its timing instrumentation in `simulation.py`, and the Campaign 1B scan configuration. The implementation update below records the targeted optimization and its measured effect; the remaining direct-factorization cost is still open.

## Implementation update — 2026-11-16

### Changes made

- The 3D capacitance matrix factorization is now lazy. It is built only when a non-zero boundary-voltage change requires a capacitance solve. A zero-voltage initialization no longer factors `Cff` unnecessarily.
- A passive zero-RHS state now takes an exact zero-state shortcut in `implicit_step`; no timestep matrix factorization or solve is done until the state is driven.
- A scheduled source change, or equilibrium-triggered HV-off, restarts adaptive stepping from the configured initial timestep. The previous controller carried its grown pre-event timestep through the discontinuity, then repeatedly reduced it after field-change rejections.
- Timing output now includes constructor subphases, capacitance-event factorization/solve time, and timestep factorization/solve details in the append-only CSV.

### Campaign 1B benchmark

Both measurements ran the direct-electrode and external-feed setups for 15 accepted supersteps, ending just after the 10 s HV-on event. The external-feed setup has 107,100 mesh nodes and 107,098 free unknowns.

| External-feed result | Before timestep reset | After timestep reset |
| --- | ---: | ---: |
| Accepted supersteps | 15 | 15 |
| Rejected attempts | 11 | 0 |
| Rejected-attempt time | 268.7 s | 0 s |
| Point wall time | 312.0 s | 45.5 s |

The external-feed setup now builds in about 0.34 s; its 13 pre-HV zero-state steps take about 2 ms each. HV turn-on still costs about 21 s for the deferred capacitance factorization and update. The first useful implicit step at the configured 2 ms timestep costs about 21.7 s for its direct factorization, and the next step reuses that factor. This reduced the measured 15-step external-feed point runtime by about 85% (6.9x faster) without changing the physical timestep acceptance rule.

Benchmark outputs and per-step logs are under `results/passive_hv_turn_on_3d/benchmark_after_zero_rhs_shortcut_15_steps`, `results/passive_hv_turn_on_3d/benchmark_event_timestep_reset_15_steps`, and `results/passive_hv_turn_on_3d/metadata/execution_timing.csv`.

### Active 3D deposition hot path

The local zero-spread 3D solver no longer constructs generic surface-deposition kernels and multiplies sparse derivative operators inside each Newton residual and line-search evaluation. It evaluates the unchanged configured charge closure and assembles the equal-and-opposite interface currents and local analytic Jacobian directly from precomputed lower/upper node pairs and patch areas. The full generic `DepositionResult` path remains in place for persisted receiver accounting and analysis.

An equivalence check on both Campaign 12 geometries, with mixed local field directions, matched the generic nodal currents and Jacobian to floating-point precision. Median deposition-plus-Jacobian time decreased from 18.2 ms to 1.1 ms for direct electrodes (16.5x) and from 69.4 ms to 2.2 ms for the external-feed setup (31.9x). A single active implicit step on the smaller setup completed with finite potentials in 3.39 s: 7 Newton iterations, 0.349 s factorization, 3.002 s nonlinear sparse solves, 0.028 s deposition evaluation, and 0.0068 s Jacobian assembly. This indicates the nonlinear direct linear solves remain the dominant cost.

### Remaining performance limit

This fixes the avoidable factorization cascade at an operation discontinuity, but it does not make each new accepted timestep factorization cheap. On this machine, `MMD_AT_PLUS_A` factors the external-feed timestep matrix in roughly 22–29 s under the observed memory pressure. `COLAMD` was worse (about 53 s and 152 million factor entries versus about 23 s and 71 million for `MMD_AT_PLUS_A`). A tested ILU/GMRES setup did not converge to its requested tolerance within 600 iterations and was slower than direct LU. Keep the exact direct solver as the production path for now; a better preconditioner or validated mesh reduction remains necessary for long 3D transients.

## Main finding

The external-feed timing pattern closely matches **two large sparse LU factorizations**:

1. `PassiveRPC3DModel.__init__` always factors `Cff` with `splu` at construction (line 71). This factor is for capacitance-only field redistribution and is later used by `initial_state` and `apply_operations`.
2. `implicit_step` factors `Cff / dt + Gff` with another `splu` whenever `dt` differs from the one cached key (lines 846–855).

For the external-feed mesh, the free system has 107,098 unknowns and about 733,158 nonzeros in each full matrix. The timing log shows about 21.6 s in model construction, then about 21 s for each implicit step. These are consistent with the constructor's capacitance factorization and a new time-step factorization, respectively. The timing CSV itself does not expose subphase timing on the recorded rows, so this attribution is code-path based and should be confirmed by logging `factorization_s` separately.

The three-step sample uses `dt = 0.002, 0.004, 0.008 s`; each is a new factorization key. The current one-entry cache therefore cannot reuse a factor across those steps. Adaptive stepping starts by doubling `dt`, so a long run can continue to incur a fresh sparse LU for every accepted new step even though `C` and `G` do not change during the point.

## Ranked recommendations

### 1. Target the repeated 3D LU factorization first

In this passive scan, `rate_Hz_cm2 = 0`, `deposited_charge_model = "zero"`, and `implicit_step` takes its linear branch. It performs one `factor.solve(rhs)` after factorization; it does not enter the nonlinear deposition/Jacobian/Newton loop. Optimizing the nonlinear deposition path is therefore not relevant to the measured run.

Benchmark a preconditioned iterative solve for the symmetric positive definite system `Cff / dt + Gff`, with residual checks and output comparisons against SuperLU. Because `dt` changes, assess a preconditioner that can be reused or cheaply updated as the scalar weight on `Cff` changes. Include setup time, memory, and representative early and late transient `dt` values. The solver tolerance must preserve the passive field/current observables.

Also compare SuperLU orderings on this actual 3D matrix. `MMD_AT_PLUS_A` is hard-coded for both factorizations. Measure factor time, solve time, and peak memory; the smaller direct-electrode case is not representative of external-feed fill-in.

### 2. Measure what the existing timing hook already knows

`simulation.py` merges `model._last_step_timing` into the per-attempt details, and the 3D model records `factorization_rebuilt`, `factorization_s`, and (on the passive branch) `linear_solve_s`. The CSV rows in the current log contain only total implicit-solve time plus field-update time, not these model sub-times. Check the timing writer/schema path so those fields survive serialization. For model construction, split timing around mesh/rasterization, matrix assembly, fixed-node reduction, and the constructor's `splu(Cff)`.

This will turn the strong factorization diagnosis above into a measured profile and show whether matrix conversion/assembly contributes materially to the 21.6 s build.

### 3. Evaluate whether the capacitance factorization is needed at startup

The scan sets `initial_hv_scale = 0` and first turns HV on at 10 s. Yet model construction factors `Cff` before `run_transient` applies that initial scale. `initial_state()` is then called with zero fixed potentials, so its right-hand side is zero and the initial free potential is zero. The expensive capacitance factor is not needed for that initial state.

The factor is needed later by `apply_operations` when HV changes: it computes the instantaneous free-node adjustment for a boundary-voltage jump. Consider deferring the `Cff` factorization until a nonzero potential redistribution is requested, with a zero-RHS fast path for initialization. This can move the 20 s cost from startup to the 10 s turn-on event and may avoid it for scans that never apply a voltage change; it does **not** eliminate the factorization for this Campaign 1B run, because HV does turn on. If reducing total wall time, prioritize the per-step `C/dt + G` factorization above this one-time setup.

### 4. Reduce and validate the 3D degrees of freedom where geometry allows

The external-feed configuration produces 100 x-nodes, 21 y-nodes, and 51 z-nodes. `N` is their product, and sparse direct factorization cost is very sensitive to 3D size and fill. `y` has only 21 nodes but includes feature refinement around the feed; inspect the actual y coordinates and field/current variation to see whether `dy_mm` / `dy_feature_mm` can be coarsened away from lead, housing, spacer, and electrode edges. Compare against a refined mesh using potential, gap-field, and terminal-current observables. Retain the same physical WORLD extent and all material/interface boundaries.

Do not infer that y coarsening is safe from node counts alone: the external feed creates genuinely 3D current paths and end effects.

### 5. Profile sparse assembly before rewriting it

`_build_network` creates full `np.indices` arrays for each of the three edge directions, converts each edge set into flattened row/column/value arrays, stores many arrays in Python lists, concatenates them, and converts COO to CSC for both `C` and `G`. This has avoidable temporary allocations, but the current evidence does not show that it explains the 21.6 s model-build time; the constructor also performs the large `Cff` factorization inside that same timer.

After adding subphase timings, if assembly is material, benchmark a direct seven-point sparse stencil or axis-wise edge construction that avoids full index grids and repeated concatenate copies. Verify matrix entries and material/interface assignments exactly before using it.

## Evidence and limits

- Timing file: `results/passive_hv_turn_on_3d/metadata/execution_timing.csv`.
- External-feed timing: build 21.56–21.80 s; initialization 0.10–0.11 s; passive implicit solves 20.72–22.00 s per step; persistence 0.19–0.21 s.
- Mesh/matrix: 107,100 total nodes, 107,098 free unknowns, 733,158 nonzeros in each full `C` and `G`.
- Campaign 1B configuration: zero deposition, initial HV off, turn-on at 10 s, turn-off at 10,000 s. The supplied timing data are smoke runs with one and three steps, not a full transient, so they do not reveal the complete adaptive-`dt` sequence or late-run behavior.
