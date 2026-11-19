# Numerical performance baseline

Baseline collected on 2026-11-19 in branch `perf/krylov-storage`, before
changing production solver or persistence code. `/docs` is intentionally left
untouched. Timings are diagnostic observations, not publication claims; host
load, SciPy/SuperLU versions, and BLAS threading affect wall time.

## Active sparse solve paths

| Location | Matrix / operation | Current implementation |
| --- | --- | --- |
| `software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/spatial_model_2d_linear_solver.py` | `C_ff` for HV redistribution; `C_ff/dt + G_ff` for passive transient | Cached SuperLU factorization; passive solve reuses factors by `dt` |
| same | Nonlinear transient Newton Jacobian | `spsolve(J, -F)` each Newton iteration |
| `.../eqs_solver.py` | Stationary initial estimate `G_ff`; stationary Newton Jacobian | `spsolve` |
| `.../spatial_model_3d_linear_solver.py` | `C_ff`; implicit transient matrix | Cached SuperLU; optional diagonal-preconditioned CG for capacitance with direct fallback |
| `.../spatial_model_3d.py` | Nonlinear transient Newton Jacobian | Direct SuperLU by default; existing base-matrix-preconditioned GMRES option with direct fallback |

Matrix assembly is in the 2D/3D `spatial_model_*_network.py` modules. The
deposition Jacobian is assembled by Step 1 deposition code and added to the
Step 2 Newton Jacobian. `result_store.py` writes compressed NPZ payloads;
`mrpc_analysis.shared.store` eagerly materializes all arrays in each NPZ.
No sparse matrices are persisted, and point-level checkpointing is separate
from the final result files.

## Matrix properties and direct reference

The following are real 2D production proposal points after the requested
computational mesh relaxation. `dt=0.01 s`; right-hand sides are deterministic
standard-normal vectors (seed 123). The model constructor and matrix values
come from the active proposal plan and backend. Factorization uses SuperLU
with `MMD_AT_PLUS_A`.

| Proposal point | Free nodes | `C_ff` nnz | `G_ff` nnz | `A` nnz | Model build (s) | LU build (s) | Solve (s) | Relative residual | LU nnz (L+U) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Lippmann–Riegler finite spacers | 982 | 4,668 | 1,474 | 4,668 | 0.074 | 0.0021 | 0.00016 | 2.95e-15 | 19,744 |
| Carboni closed RPC | 8,110 | 40,048 | 13,199 | 40,048 | 0.417 | 0.0218 | 0.00071 | 7.63e-11 | 257,494 |
| DFH staggered | 9,926 | 49,194 | 33,565 | 49,194 | 0.593 | 0.0261 | 0.00105 | 1.37e-11 | 362,334 |

`A=C_ff/dt+G_ff` was exactly symmetric in these checks; its diagonal was
positive. `G_ff` contains zero-diagonal rows and can be singular, so a bare
stationary solve with `G_ff` is not generally safe to classify as SPD. Zero
or very small conductivity is part of current material configs; the largest
material conductivity contrast in inspected cases is approximately
`5.8e24`. Sparse condition estimates can be unreliable for these systems;
the cited evidence is symmetry, residual, and direct-vs-iterative comparison,
not a claim of a rigorous global condition number.

The Newton matrix is `A + dI_dep/dV`. A nonlocal Gaussian-spread deposition
fixture gave relative asymmetry `||J-J.T||/||J|| = 0.474` and an indefinite
symmetric part. Therefore CG must never be applied to a general deposition
Newton Jacobian. The test/benchmark fixture is synthetic and is not an active
publication proposal.

### Initial iterative comparison

Same matrices and right-hand sides as above, requested relative tolerance
`1e-8`. GMRES used restart 40 and a 300-iteration outer limit; ILU used
`drop_tol=1e-4`, `fill_factor=10`. CG used Jacobi and a 3,000 iteration cap.

| Point | Method | Preconditioner setup (s) | Solve (s) | Iterations | Status | Relative residual | Relative difference to direct |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: |
| Lippmann–Riegler | GMRES | Jacobi: none | 0.070 | 246 | converged | 3.33e-9 | 2.60e-8 |
| Lippmann–Riegler | GMRES | ILU: 0.0026 | 0.0012 | 3 | converged | 8.37e-10 | 2.40e-10 |
| Lippmann–Riegler | CG | Jacobi: none | 0.0083 | 211 | converged | 9.31e-9 | 3.16e-11 |
| Carboni | GMRES | Jacobi: none | 6.59 | 12,000 | limit | 9.76e-2 | 6.28e-13* |
| Carboni | GMRES | ILU: 0.026 | 0.034 | 23 | converged | 1.15e-9 | 1.31e-13 |
| Carboni | CG | Jacobi: none | 0.293 | 3,000 | limit | 1.69e-1 | 3.30e-10* |
| DFH staggered | GMRES | Jacobi: none | 7.58 | 12,000 | limit | 6.15e-2 | 2.76e-13* |
| DFH staggered | GMRES | ILU: 0.037 | 0.027 | 13 | converged | 1.23e-10 | 2.22e-13 |
| DFH staggered | CG | Jacobi: none | 0.342 | 3,000 | limit | 1.34e-7 | 2.40e-13* |

`*` A returned vector can be close to the direct vector while failing the
requested residual tolerance because very ill-conditioned systems magnify
residual/solution comparisons differently. Nonconvergence must trigger an
explicit fallback or an error; matching the direct solution alone is not a
convergence test. When preconditioner setup is included, ILU-GMRES was slower
than direct factorization plus solve on all three 2D matrices (roughly 1.5–2.7
times in these measurements). It converges reliably, but the present data do
not justify it as a 2D speed optimization. The 3D measurements below show a
different crossover for repeated solves, but direct remains the default and
reference.

## 3D solver and scaling measurements

The active 3D plan contains 151 fixed experiments, with mesh sizes from about
1,440 to 2,460,717 nodes. Representative examples are the active passive
turn-on case (2,601 nodes), Lippmann–Riegler `planar_3d__p0007` (20,163), and
Minitrasgo (96,064). The largest DFH and microgap meshes are above 600,000 and
2.3 million nodes respectively. Those large meshes were not assembled or
factorized in this benchmark because the prior runs on this host showed that
large 3D workloads can exhaust interactive resources.

For the Lippmann–Riegler 3D point, `C_ff` and `G_ff` each have 126,477 nonzeros
and 19,097 free unknowns. The transient matrix `A=C_ff/dt+G_ff` is exactly
symmetric in this observation; the conductivity range includes zero and has
an `1e18` positive-value contrast. The model builds in about `0.075 s`
(material rasterization `0.023 s`, network assembly `0.025 s`, and fixed-node
reduction `0.010 s`). Isolated-process peak RSS and linear timings were:

| Method | Setup/factor (s) | Solve (s) | Iterations | Relative residual | Peak RSS |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct SuperLU | 0.616 | 0.0081 | — | 4.0e-15 | 214 MiB |
| Jacobi-CG | — | 0.091 | 248 | 7.7e-9 | 106 MiB |
| ILU-GMRES | 0.534 | 0.362 | 57 | 9.5e-9 | 120 MiB |

Jacobi-CG is about 6.8 times faster than a one-off direct factor-and-solve
here and uses roughly half the process memory. A direct factor can be reused
for many right-hand sides: comparing measured costs, direct becomes cheaper
after roughly eight solves with this same matrix. GMRES with ILU does not beat
direct for this passive matrix. These numbers are one matrix and one host;
they do not establish a universal solver crossover.

An active-rate 3D transient was run through the proposal executor on the
2,601-node `active_rate_hv_turn_on/direct_electrodes__p0001` fixed experiment.
The resolved mesh axes were identical between solver modes. To make a short
three-step comparison exercise the nonlinear deposition solve, the profiling
run held nominal HV and flux on from `t=0`; it retained the proposal's physical
setup, rate, closure, and mesh, but did not reproduce the full delayed top-hat
operation schedule. The saved per-step logs are in
`results/active_rate_hv_turn_on/same_mesh_solver_comparison_3_steps/metadata/`.

| Run | Step 1 | Step 2 | Step 3 | Three solver steps | Initialization |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct | 55.3 ms | 38.9 ms | 38.7 ms | 132.9 ms | 16.1 ms |
| Base-preconditioned GMRES + Jacobi-CG capacitance | 37.9 ms | 15.4 ms | 15.7 ms | 69.0 ms | 11.0 ms |

The profiled active transient steps therefore ran about **1.93 times faster**
with the iterative configuration. Both runs took two Newton iterations per
step; GMRES used two Krylov iterations per Newton step, and reported no direct
fallback. The first GMRES step includes a 22.1 ms preconditioner build; the
preconditioner is reused on steps 2 and 3. The final potential differed by at
most `1.41e-6 V` (relative norm `1.69e-10`) and the saved mesh axes matched
exactly. This supports the iterative configuration for this active workload;
it does not justify switching every 3D proposal. Because model build and
persistence timings vary between launches, the solver-step totals are the
cleaner speed comparison than whole-process wall time.

The same matched comparison was extended to 30 accepted steps and persisted
under `results/active_rate_hv_turn_on/same_mesh_solver_comparison_profiled_30_steps_v4/`.
Each mode ran in its own process. The timing log now includes total and free
unknown counts, per-event seconds per 1,000 free unknowns, median and p95
accepted-step times (also normalized by free unknowns), accepted/rejected
counts, Newton/Krylov iteration totals, fallback count, iterative residual,
and run-start/peak/incremental RSS. Linux RSS comes from that process's
`/proc/self/status` `VmHWM`; this avoids inheriting a parent runner's
`ru_maxrss` high-water value.

| Metric | Direct | Base-preconditioned GMRES + Jacobi-CG |
| --- | ---: | ---: |
| Accepted steps | 30 | 30 |
| Median step | 97.6 ms | 31.4 ms |
| P95 step | 134.4 ms | 55.6 ms |
| Median ms / 1,000 free unknowns | 41.2 | 13.3 |
| Peak RSS | 74.3 MiB | 69.0 MiB |
| Peak RSS above run-start baseline | 18.7 MiB | 13.3 MiB |
| Rejected attempts / direct fallbacks | 0 / 0 | 0 / 0 |
| Newton iterations / Krylov iterations | 72 / 0 | 74 / 111 |

The median step timing favors the iterative configuration by about **3.1x**;
the p95 favors it by about **2.4x**. The final potential maximum difference
was `1.40e-6 V`, with relative norm difference `1.55e-10`; mesh axes matched
exactly. This supports the iterative configuration for this fixed experiment
and mesh, under the active-from-start profiling protocol described above.
Step times varied between launches, so median and p95 are more informative
than total wall time for this short benchmark.

On the same 20,163-node model, a Jacobi-CG capacitance initialization with
`rtol=1e-12` took `0.137 s` and 282 iterations versus `0.627 s` for direct
factor-and-solve, with relative solution norm difference `1.4e-11` and maximum
effective-field difference `1.7e-5 V/m`. This is a measured 4.6 times faster
initial capacitance solve on that point. The proposal setting remains
configurable; this does not change the general direct reference default.

The 3D assembly is already vectorized COO edge assembly. For the medium point
it takes about `0.025 s`, so the dominant cost is factorization or repeated
nonlinear Jacobian solves, not passive matrix assembly. Storage-format
changes are dimension-independent; the 3D 64-step synthetic history check is
reported by the benchmark harness but is not treated as a solver optimization
or as simulation output.

An actual nonzero-flux 2D Lippmann–Riegler transient step
(`planar_2d__p0012`, `dt=0.002 s`) also exercises the Newton Jacobian path:

| Method | Newton iterations | Linear iterations | Jacobian factor or ILU setup (total) | Linear solve time (total) | Final linear relative residual |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct | 2 | — | 0.00378 s | 0.00017 s | 8.64e-16 |
| GMRES + ILU | 3 | 11 | 0.00670 s | 0.00401 s | 6.99e-10 |

GMRES+ILU did not speed up this small nonlinear 2D example. The integration
test confirms potential, effective field, and deposition current agree with
the direct result within its explicit numerical tolerances.

## 2D matrix assembly optimization

I saved the original assembled matrices and a nonzero-flux physical-step
result before replacing scalar LIL insertion with vectorized edge-triplet COO
assembly. COO is converted to CSC as before. Timings were collected after
adding per-stage timing around the existing model constructor.

| Point | Old matrix assembly (s) | New COO assembly (s) | Speedup | C/G nnz unchanged? | Relative matrix difference C / G |
| --- | ---: | ---: | ---: | --- | ---: |
| Lippmann–Riegler, 982 free nodes | 0.04885 | 0.00094 | 52x | yes | 9.1e-17 / 1.7e-17 |
| Carboni, 8,110 free nodes | 0.38628 | 0.00471 | 82x | yes | 1.1e-16 / 5.0e-18 |
| DFH staggered, 9,926 free nodes | 0.54612 | 0.00544 | 100x | yes | 1.7e-16 / 2.8e-17 |

On the DFH point, total 2D model build fell from about `0.60 s` to `0.09 s`;
matrix assembly was previously the dominant part. For the nonzero-flux
Lippmann–Riegler step, the before/after maximum potential difference was
`9.71e-11 V` (relative norm `1.74e-14`), field difference `1.63e-8 V/m`
(relative norm `2.03e-15`), and the resulting deposition-current array was
identical. Differences in matrix entries are roundoff from summation order.
This is numerical-equivalence evidence for these points, not a mesh
convergence result.

The benchmark process records maximum resident set size as well as elapsed
times. One post-assembly DFH benchmark process peaked at about `116 MiB`, but
this is whole-process RSS (including Python, NumPy, and SciPy) rather than
solver-only allocation, and is not a 3D memory estimate.

## Mesh sizing

The proposal plans were expanded and their actual production WORLD and mesh
builders called; no solver was run. Before relaxation, the largest inspected
2D cases were DFH staggered (`915 x 195 = 178,425`), microgap (`41,040`), and
Minitrasgo (`35,136`). After changing only computational mesh settings, the
largest are DFH staggered (`146 x 68 = 9,928`), MARQ TOF (`82 x 101 = 8,282`),
and Carboni (`8,110`). Microgap is `71 x 43 = 3,053`; Minitrasgo is
`95 x 69 = 6,555`; passive external-feed fishing-lines are `99 x 50 = 4,950`.
Across the expanded proposals, the 145 2D fixed experiments have a maximum
of 9,928 mesh nodes. These settings are for fast configuration and solver
benchmarks and need a later resolution-convergence study before scientific use.

## Persistence baseline

History-format comparisons use synthetic smooth 512-step histories with real
proposal mesh node counts. The history arrays are not simulation outputs.
Compressed NPZ and uncompressed NPZ hold the same two arrays; HDF5 uses LZF
with `(16, up to 1024)` chunks. All files were written to temporary storage.

| Free nodes | Raw history | Compressed NPZ size / write / full read | Uncompressed NPZ size / write / full read | HDF5 LZF size / write / full read / sampled read |
| ---: | ---: | --- | --- | --- |
| 1,036 | 4.06 MiB | 3.70 MiB / 0.286 s / 0.034 s | 4.05 MiB / 0.011 s / 0.009 s | 4.03 MiB / 0.046 s / 0.017 s / 0.010 s |
| 8,112 | 31.72 MiB | 24.93 MiB / 3.265 s / 0.188 s | 31.70 MiB / 0.054 s / 0.040 s | 28.30 MiB / 0.182 s / 0.063 s / 0.042 s |
| 9,928 | 38.78 MiB | 31.40 MiB / 4.022 s / 0.246 s | 38.79 MiB / 0.069 s / 0.063 s | 35.57 MiB / 0.226 s / 0.113 s / 0.056 s |

Compression is the main observed storage bottleneck. Uncompressed NPZ is
roughly 58–61 times faster to write on the two larger examples, at a 27%
larger file size; it keeps the same filenames and NumPy-compatible format.
The production writer now has a computational setting
`storage.history_compressed` (default `true`) to permit this tradeoff. The
reader and resume path remain compatible with both ZIP storage modes.

HDF5 writes faster than compressed NPZ and supports chunked sampled reads,
but adds a dependency and a new consumer/storage contract, and was about 13%
larger than compressed NPZ in these examples. It is not added to production
yet. `h5py 3.12.1` was available for this diagnostic, but is not a declared
project dependency. `pyamg` is not installed.

The production store's current eager reader copies every requested array into
RAM. The analysis API now supports selecting point IDs and arrays and an
iterator that yields one point at a time, while retaining full-load defaults.
The present writer still constructs the result history in memory before
persistence; incremental output would require a broader simulation-recording
contract change, so it remains a separately measured future improvement.

## Reproducibility and limitations

Measurements were made on the current development host using the active
proposal configs in this branch. The original versions of the four mesh
configs listed by `git status` are the comparison source for the pre-relax
node estimates. Iterative RHS and storage-history data are synthetic. No
full proposal simulation was launched for this baseline. The benchmark
harness added alongside this report is the reusable command-line source for
future timing comparisons; record the Python, NumPy, SciPy, and platform
versions with each run.

## Changes built on this baseline

- `step_2_eqs_evolution/linear_solver.py` provides the shared direct/CG/GMRES
  interface, optional Jacobi/ILU/AMG preconditioners, explicit SPD contract,
  residual checks, timing/iteration reports, and direct fallback. Direct
  remains the default.
- The 2D nonlinear transient solver and stationary solver use the interface;
  2D capacitance solves can opt into Jacobi-CG. The 3D nonlinear GMRES and
  capacitance-CG paths now use the same interface while retaining the existing
  cached passive-matrix preconditioner and direct fallback.
- 2D model-build timing now separates material/geometry setup, deposition
  geometry, passive matrix assembly, and boundary reduction/capacitance setup.
  Per-step timing records deposition evaluation, Jacobian assembly, linear
  work, and line search to the execution timing log.
- Tests compare direct and GMRES results for a real nonzero-flux Lippmann–
  Riegler 2D point, including potential, effective field, and deposition
  current. They also cover CG gating, high contrast, fallback, selected result
  reads, and uncompressed history round trips.
- Solver benchmark command: `PYTHONPATH=software/src python3
  software/benchmarks/performance.py --proposal <id> --point <point_id>`.
  Storage comparison: append `--storage-steps 512`; append `--storage-only`
  to skip linear methods. Synthetic storage arrays are labeled in the JSON.
- The 2D mesh relaxations are computational-only and need a later
  mesh-convergence study before scientific interpretation.
- The append-only execution timing CSV now records free-unknown normalized
  timings, per-point step statistics, iteration/fallback/residual counts, and
  process peak RSS summaries; legacy CSVs are upgraded when next opened.
