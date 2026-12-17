# Step 1 · Deposition: three equivalent zero-spread execution paths

**Approved development architecture | RPC Electroquasistatic Simulation | 16 December 2026**

Baseline: [`0143b2b`](https://github.com/csoneira/rpc-electroquasistatic-simulation/commit/0143b2ba9fd2293af5c2b7c0fb0014b44d406540), `develop`. User approved the double-bypass objective after RPC-195 acceptance. Implementation proceeds in bounded verified increments.

## 1. Architectural objective

Maintain the complete F → E → D → C → B → A deposition chain as the general reference and retain two exact zero-spread shortcuts. All three calculate the same physical deposition operator in the domain where the local Dirac specialization applies. Only the realization changes. The optimized paths are permanent supported specializations, not separate physical models.

```mermaid
flowchart TD
    P[End of previous EQS iteration / actual trial state]
    subgraph FULL[1 · Full reference]
      direction TB
      F1["F · Mandatory input"] --> E["E · Electrical preprocessing"]
      E --> D["D · Charge response"]
      D --> C["C · Exact Dirac profile"]
      C --> B["B · Physical kernel assembly"]
      B --> A1["A · Mandatory output"]
    end
    subgraph BYPASS[2 · Optional-stage bypass]
      direction TB
      F2["F · Mandatory input"] --> K["Exact local K specialization<br/>Fused E / D / C / B"]
      K --> A2["A · Mandatory output"]
    end
    subgraph DIRECT[3 · Full runtime bypass]
      direction TB
      X["Fused native Dirac action<br/>Implicit F / E / D / C / B / A<br/>No explicit K or snapshots"]
    end
    P --> F1
    P --> F2
    P --> X
    A1 --> Q["Same nodal deposition current and selected Jacobian"]
    A2 --> Q
    X --> Q
    Q --> N[Beginning of next EQS iteration / residual evaluation]
    classDef mandatory fill:#dbeafe,stroke:#1d4ed8,color:#172554
    classDef optional fill:#f1f5f9,stroke:#64748b,color:#0f172a
    classDef bypass fill:#dcfce7,stroke:#15803d,color:#14532d
    classDef boundary fill:#e2e8f0,stroke:#334155,color:#0f172a
    class F1,F2,A1,A2 mandatory
    class E,D,C,B optional
    class K,X bypass
    class P,Q,N boundary
```

Plain-text fallback for Markdown viewers without Mermaid:

```text
                  END OF PREVIOUS EQS ITERATION
                                |
               +----------------+----------------+
               |                |                |
          1. FULL          2. BYPASS        3. DIRECT
               |                |                |
          +----v----+      +----v----+           |
          | F input |      | F input |           |
          +----+----+      +----+----+           |
               |                |                |
          +----v----+           |                |
          | E field |           |                |
          +----+----+           |                |
               |                |                |
          +----v----+      +----v----+      +----v----+
          | D charge|      | Exact   |      | Fused   |
          +----+----+      | delta K |      | native  |
               |           | E/D/C/B |      | delta   |
          +----v----+      | fused   |      | action  |
          | C delta |      +----+----+      |         |
          +----+----+           |           | F/E/D/  |
               |                |           | C/B/A   |
          +----v----+           |           | implicit|
          | B kernel|           |           +----+----+
          +----+----+           |                |
               |                |                |
          +----v----+      +----v----+           |
          | A output|      | A output|           |
          +----+----+      +----+----+           |
               |                |                |
               +----------------+----------------+
                                |
                      SAME I_dep AND J_dep
                                |
                  BEGINNING OF NEXT EQS ITERATION
```

The diagram denotes a deposition evaluation at a particular electrical state, including a Newton iterate or line-search trial. It does not imply explicit time lag: the implicit solver must evaluate at its current trial state, not reuse the previous accepted time step's current.

## 2. One physical formalism

Use SI throughout. For each active gap/source patch `s`, define:

- `A_s`: actual represented gas-facing source area [m²].
- `Phi_s`: incident flux [events/(s m²)], on the declared event basis.
- `d_s`: physical effective gap-field denominator [m].
- `e_s = (V_upper - V_lower)/d_s`: signed effective gap gradient [V/m], not the vector electric field itself.
- `q_s = Q(abs(e_s), ...)`: nonnegative, unconditional mean charge magnitude per incident event [C/event]. Blocked sources have zero response; physical support is independent of instantaneous flux.
- `p_s = sign(e_s)`: orientation. For positive `p_s`, ions reach the lower plate and electrons the upper plate. Negative `p_s` reverses the roles. At zero signed field the deposited signed current is zero.

The exact intrinsic local profile is the two-dimensional Dirac distribution `delta(x-x_s) delta(y-y_s)`, not a narrow Gaussian. Its transport action is the identity on the lateral physical support. **The dimensional physical deposition kernel is not an identity matrix**: charge, sign, receiver area and receiving surface identity still matter.

For matched positive-area source and receiver patches:

$$
K_\sigma^{(0)} = \begin{bmatrix}D\\-D\end{bmatrix},\qquad
D=\operatorname{diag}\left(\frac{p_s q_s}{A_s}\right).
$$

Rows are lower then upper receiver patches. Blocked/zero-area native placeholders have zero kernel entries and no division by zero. Species components separately assign positive ions and negative electrons according to orientation. The physical density kernel has units C/(event m²). The identity is only the dimensionless lateral transport operator on matching support.

For nonmatching physical source and receiver patches on the appropriate planar surfaces, with constant charge on each source patch and exact Dirac transport:

$$
K_{rs}^{(0)}=q_{rs}^{\mathrm{signed}}\frac{|R_r\cap S_s|}{A_r A_s}.
$$

Here the overlap is taken in common lateral coordinates for the correct receiving role; the two plate surfaces themselves are at different z. A diagonal matrix is not generally appropriate when meshes differ. Retain the analytic delta descriptor and integrate on the common refinement if flux and charge vary on different partitions. Do not recover a delta by projecting a coarse, cell-pair-constant matrix.

The common output formalism is

$$
\dot{\mathbf N}=\mathbf A_s\boldsymbol\Phi,\qquad
\mathbf I_{\mathrm{dep}}=\mathbf P\mathbf A_r\mathbf K_\sigma\mathbf A_s\boldsymbol\Phi.
$$

`A_s` and `A_r` in bold denote diagonal area matrices; `P` maps physical receivers to native EQS nodes. For matching zero-spread support define `B` with +1 at each source's lower receiving node and -1 at its upper receiving node. Then all three paths reduce to

$$
\boxed{\mathbf I_{\mathrm{dep}}=\mathbf B\,[\boldsymbol\Phi\odot\mathbf a\odot\mathbf p\odot\mathbf q]}
$$

where `a` is the vector of actual source areas. Both currents include prescribed nodes; restriction to free rows belongs to the solver. No efficiency or flux factor is applied twice. Equal and opposite pair deposition implies zero net deposited charge for this local specialization, not for arbitrary external kernels.

For fixed geometry and flux, the Step 1 contribution to the residual Jacobian `d(base V - I_dep)/dV` is

$$
\boxed{\mathbf J_{\mathrm{dep}}=\mathbf B_f\operatorname{diag}\left(\frac{\Phi_s A_s}{d_s}q'_{\mathrm{selected},s}\right)\mathbf B_f^T.}
$$

`q'_selected` is the derivative with respect to the absolute physical field, using the established Newton convention: at zero signed field and nonzero charge magnitude, select zero slope (the signed law is discontinuous); at zero field with zero charge magnitude retain the established common slope where defined. Preserve negative derivatives, repeated node contributions and cancellation. The derivative is a Step 2 numerical coupling requirement, not a mandatory field in every external physical K.

For split-potential states, every path must compute `(V_ref_upper - V_ref_lower) + (V_corr_upper - V_corr_lower)` before rounding the gap field. A shortcut must never reconstruct the rounded absolute potential first.

## 3. The three realizations

| Property | 1 · Full | 2 · Optional bypass | 3 · Direct |
|---|---|---|---|
| F actual electrical input | Explicit owned snapshot | Explicit F interface; lightweight representation allowed | Prevalidated native state binding, no public snapshot |
| E and D | Separate public stages | Shared numerical cores | Same shared numerical cores |
| C | Explicit analytic Dirac profile | Implicit exact Dirac | Implicit exact Dirac |
| B | Independent physical assembly | Closed-form local K | No K materialization |
| A | Explicit conservative output | Explicit local structured operator / assembly | Fused native nodal accumulation |
| Current-only call | Available | Available | Available |
| Jacobian | Same selected linearization, independently checked | Same | Same |
| Diagnostics | Full intermediate inspection | K reconstructible on request | Reconstruct through full/structured path on request |
| Applicability | General supported F–A physics, including nonlocal profiles | Exact local specialization on certified support | Exact local specialization on certified native support |

### Path 1 — `full`

Execute all tools independently. F provides actual potential, flux, geometry, event basis and state identity. E produces signed gap fields and physical support; D evaluates the configured charge response; C constructs analytic Dirac profiles; B independently integrates these profiles onto physically authenticated receivers; A integrates flux and assembles the actual EQS nodes. Compare the result against the direct path without using the direct action as the reference current. Where B's continuous planar support is not yet implemented (e.g. obstacles, 2D represented strips, fractional patches), do not claim independent full-path verification: develop a faithful native discrete support adapter or extend B with explicit physical support and prove equivalence before enabling it. Full general transport need not use the same local sparsity.

### Path 2 — `delta_structured`

Keep explicit F and A boundaries. Replace separate E/D/C/B orchestration with a local kernel provider that evaluates the **same** field and charge law and returns the signed diagonal/overlap representation. An explicit structured K may represent the two diagonal blocks without allocating a general sparse matrix, with on-demand materialization for inspection. Use A's physical integration/assembly rather than a separate current law. This path is the preferred portable fast mode for external or modular callers. It bypasses optional stages as public objects, not their required physical computations. It should also support an owned snapshot for diagnostics when explicitly requested.

### Path 3 — `delta_direct`

Keep the optimized native shortcut. At model setup, certify and bind actual geometry/mesh, active source areas, lower/upper node indices, prescribed and free degrees of freedom, physical units, event convention and charge closure. Cache immutable structural mappings and the Jacobian stencil. At each iteration borrow actual voltage (or split pair) and operation flux synchronously, evaluate the same E and D numerical routines, accumulate signed pair currents, and optionally assemble the Jacobian. No public F snapshot, C descriptors, B matrix or A generic transfer is required per call. This is a computational specialization of the F/A contract, not permission to skip it.

On every evaluation enforce the valid binding and current operation, finite native state and flux, prescribed voltages, physical support and charge law. A model change invalidates/rebuilds the binding; nonlocal transport is rejected rather than silently replaced by zero spread. Retain structural connectivity for both polarities independently of instantaneous numerical q or flux, when required by the stationary solver. Do not skip a physical source's response solely because flux is zero; preserve existing invalid-response behavior. No derivative construction on current-only trials. No mutation of model/operation or retained caller buffers.

## 4. Existing code and proposed changes

| Existing implementation | Relationship to design |
|---|---|
| `LocalEQSOutputBinding.evaluate()` | Materializes diagnostic F snapshot, local profiles and signed native K; currently shares its current/Jacobian action with the lightweight path and cross-checks the K current. Useful diagnostic, **not** an independent full E→D→C→B→A reference. |
| `LocalEQSOutputBinding.evaluate_action()` | Already approaches Path 3: borrows native state, uses shared field/charge helpers, caches active support and COO stencil, skips explicit snapshots/K. It still performs F/A validation and returns detached numerical arrays. |
| Native ordinary 3D `_local_deposition_terms`, `_local_deposition_current`, `_local_source_jacobian` | Existing particularly fast local specialization; retain as baseline while unifying its underlying contract. Do not replace it until demonstrated beneficial. |
| `PlanarEQSOutputBinding` (RPC-195) | First explicit independent finite-cell provider-to-native nodal output; verified by RPC-195 (90/90 focused tests). Not yet an implicit provider, analytic delta reconstruction or general obstacle adapter. |
| Standalone E/D/C/B/A modules | Building blocks for independent Path 1. Existing planar support is limited; the complete reference needs actual native descriptor-aware integration. |

Proposed public execution-mode names above are illustrative, not implemented configuration keys. First develop an explicit in-memory switch and same-state comparison harness; persistent configuration, production defaults, storage metadata and runtime provider integration require separate review. Maintain one registry/law and one geometry authority, not three divergent implementations. Path 3 should be an optimized realization of the same operator, not a third physical model.

## 5. What is known about speed

Retained local measurements from RPC-188, accepted through RPC-190, on small synthetic planar models (16 cases, 49–343 nodes; 9 batches of 20 calls per method and case). Hardware: Intel Core i5-7200U; Python 3.10.12, NumPy 2.2.6, SciPy 1.14.1; single computational-library threads. These measure existing implementations, not the three proposed paths as a completed comparison.

| Existing evaluation | Median of configuration medians | Interpretation |
|---|---:|---|
| Diagnostic current + Jacobian | 3.399 ms | Closest measured explicit diagnostic; not fully independent Path 1 |
| Lightweight current + Jacobian | 0.713 ms | Closest measured Path 3-like modular implementation |
| Lightweight current only | 0.428 ms | Current-only line search, not comparable to a current-plus-Jacobian measurement |

The diagnostic pair median is about 4.76 times the lightweight pair median (ratio of aggregate medians, not median of paired speedups). In ordinary 3D, the optimized historical native path was still 2.11–2.72 times faster than the lightweight action for current only and 1.40–2.02 times faster for current + Jacobian. Conversely, in ordinary 2D and split paths the lightweight action improved upon the historical kernel-based approach. There is no measured timing for the proposed distinct Path 2 or the independent full Path 1, and no complete solver speedup claim. See [RPC-188 review](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/5b238a2d6e2f5a67367cb1e51ee77e8e816a535e/docs/audit/reports/RPC-188-review.md) and [RPC-190 retained evidence](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/5b238a2d6e2f5a67367cb1e51ee77e8e816a535e/docs/audit/reports/RPC-190-execution.md).

Expected scaling: for n active native source slots, the exact matched local action and diagonal K have O(n) storage and arithmetic, apart from sparse canonicalization and complete native state validation. Full execution adds snapshot copying, profile/layout objects, geometry and overlap integration, K assembly and projection. These costs may dominate for small meshes; general nonlocal assembly may be much more expensive and depends on physical support and integration method. Cache certified structural quantities, but not state-dependent q, sign, flux or current. Path 2 may approach Path 3 when F/A are lightweight and the structured local K is not materialized. An actual benchmark must distinguish setup, current-only, current+Jacobian, allocations and complete solver evolution. Speed ranking is a hypothesis, not a universal guarantee.

## 6. Required verification before selecting a default

1. Implement independent full-chain delta reference on certified supported geometry, then structured local path. Preserve the existing direct path. Each must evaluate the same supplied trial state and flux.
2. Compare signed species, received charge per event, receiver current, nodal current, free-node residual Jacobian (including sparse pattern and numerical values), and structural connectivity. Use contribution-scaled tolerances appropriate to floating-point summation; no automatic relaxation. Also compare independent finite differences at differentiable states.
3. Cover 2D/3D where supported, single/multiple gaps, both polarities, exact zero field (continuous/discontinuous closures), signed negative slopes, zero/nonuniform flux, blocked and fractional source patches, nonmatching support, finite feed, split sub-ULP differences, stale operation/mapping, and unsupported geometry rejection. Track which cases each path genuinely supports; unsupported cases must not be reported as passes. Compare matched zero-spread support first; retain the distinct nonmatching delta overlap tests.
4. Verify transient and stationary electrical trajectories, physical residual certificates, prescribed voltages, charge conservation, and floating-component constraints. Do not infer solver equivalence from an instantaneous current match alone.
5. Benchmark the three paths on the same supported fixtures, host/interpreter/thread settings, same outputs requested, with warm-up and rotated order. Report per-case medians, allocation peaks (tracemalloc is not RSS), one-time setup and total solver time, plus nonlinear iteration counts. Use local Codex; avoid repeat hosted CI. Retain the previously verified native 3D baseline.
6. Choose defaults only after independent numerical and performance evidence. Keep all three modes accessible. Use full as a scientific reference and diagnostic path, structured as the portable local operator, direct as the eligible optimized runtime path. General nonlocal transport continues through the full or independently validated external-provider route, not a silent local fallback.

## 7. First implementation increment (RPC-196)

The user approved this architecture and requested that this README be placed directly in Step 1. RPC-195 completed all 90 tests; no reported numerical failure needs repair.

`delta_execution.DeltaExecution` now supplies the three explicit in-memory mode names on actual unobstructed single-gap rectangular 3D support. Full executes public E/D/C/B and explicit F/A independently of the direct current. Structured uses the same numerical field/charge cores, analytically creates the signed diagonal K, and calls the same explicit F/A. Direct delegates to the existing optimized action without explicit F/A output. The first structured mode materializes sparse diagonal blocks; lazy structured K remains a later optimization. The explicit current calculation uses the physical provider-to-native overlap operator. The two explicit Jacobians use independent incidence multiplication, not the optimized COO stencil. Native nodal q is constant on its dual rectangle; profile centroids identify that rectangle and do not resample V.

First verification covers mixed fields, zero flux, selected negative/zero-field derivatives, split sub-ULP state, routing independence, independent finite differences and invalid modes/operations. Current-only calls omit Jacobian assembly. This is a comparison harness, not a production solver switch. RPC-196 verified all 61 focused cases, including all 12 independent three-path tests; nonmatching delta descriptor integration, 2D, obstacles, multi-gap, fractional support, complete trajectory and three-path benchmark evidence remain separate gates. Existing direct/default solver paths and all scientific limitations/provenance checks are unchanged.

```python
from mrpc_sim.stage1_run.step_1_deposition.delta_execution import DeltaExecution

binding = DeltaExecution(model)
for mode in ("full", "delta_structured", "delta_direct"):
    result = binding.evaluate(voltage, mode=mode, time_s=t,
                              state_id="trial-001", state_kind="trial",
                              with_jacobian=True)
    # Compare result.current_A and result.residual_jacobian_S.
```

See the [RPC-196 packet](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-196-execution-packet.md). No persistent configuration or production default is introduced here.

## 8. First comparable three-path performance baseline (RPC-197)

The original RPC-188 timing compared a diagnostic shortcut with the optimized action, not the independent full chain now verified by RPC-196. Before optimizing the structured representation further, RPC-197 measures all three actual modes and the native reference on identical 3D planar trials, two mesh spacings (2 and 1 mm), ordinary/split states and active/zero flux. Current-only and current-plus-Jacobian measurements are separate. Five rotated batches of two calls, separate traced allocation peaks, joint setup and independent native equivalence checks. The explicit paths return additional diagnostic data; their costs are included. RPC-197 completed successfully; see the measured baseline below. No change to the original diagram, numerical modes, or default solver.

```sh
python -B -m software.benchmarks.delta_execution --repeats 5 --calls 2 --output /absolute/external/benchmark.json
```

See [RPC-197 packet](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-197-execution-packet.md). Use the packet's validated local environment and fresh external output directory. No duplicate hosted CI.

## 9. Measured baseline and lazy structured optimization (RPC-197/RPC-198)

[RPC-197 results](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-197-execution.md): 8 cases, 640 timed evaluations, 80 numerical checks and 16 exact species-kernel comparisons. Median-time ranges in ms/call:

| Mode | Current | Current + Jacobian |
|---|---:|---:|
| Full | 22.864–137.824 | 23.992–137.783 |
| Structured (explicit sparse K) | 9.677–12.105 | 10.517–13.909 |
| Direct | 0.421–0.698 | 0.596–0.924 |

Matched ratios: full/structured 2.36–12.52x (current), 2.28–10.98x (pair); structured/direct 17.07–25.30x and 13.61–19.03x; full/direct 54.33–309.14x and 38.68–208.96x. Ordinary optimized native remains faster than direct. Local synthetic fixed trials only; extra explicit diagnostics are included, traced allocation peaks are not RSS.

RPC-198 keeps the three-path diagram and all physics unchanged. Structured now uses `MatchedDeltaKernel`, with owned charge/sign/area/diagonal density, no sparse K allocation until explicit diagnostic access. Tool A has an explicit matched action using certified identity overlap, actual native event rates, signed receiving current and total/species ledgers. F still captures and checks the actual electrical state, A still validates support/state and conservation; the full independent current and direct fused action remain distinct. RPC-198 verified 68/68 focused cases including all seven new tests. No new performance claim until a matched repeat against RPC-197. No default change.

## 10. Lazy structured performance comparison (RPC-199)

[RPC-198 results](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-198-execution.md) verify the lazy structured implementation (68/68 focused tests). RPC-199 repeats the exact RPC-197 benchmark workload on the new verified numerical revision. The offline comparator checks the retained baseline hash, source digests, case identities and numerical checks, matches environment and workload, and reports paired old/new timing factors, new within-case ratios and traced allocation peaks. No benchmark thresholds, no trajectory speed claim. Full and direct remain reference comparators; the measured structured speedup is reported below. No change to numerical source or defaults.

## 11. Measured lazy optimization and three-path solver coupling (RPC-199/RPC-200)

[RPC-199 results](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-199-execution.md): 8 matched cases, 640 timed calls, 80 numerical checks, 16 species comparisons, all passed. Structured median of case medians (ms) current 11.069 → 2.893, pair 12.220 → 3.322; paired median speedups 3.708 and 3.571. New median full/structured, structured/direct, full/direct ratios 24.626 / 5.510 / 116.317 current and 22.268 / 4.170 / 89.482 pair. Median traced structured allocation peaks ~69.3 → 36.7 kB, not RSS. Same host/software/thread settings, different available memory; comparison paths show timing variability. No complete solver speed claim.

RPC-200 connects all three paths experimentally to the split-potential Newton solver on the verified matched planar 3D scope. Existing default and local opt-in remain unchanged. Actual split state is passed at each trial; paired requests at Newton iterates, current-only at line search. Native structural connectivity and independent current diagnostics remain. Explicit caller-supplied physical time (end of step or stationary evaluation time) and unique trial IDs; automatic continuation not yet supported for this new opt-in. RPC-200 verified 78/78 focused tests, including all ten new trajectory tests.

```python
solver = SplitEQSSolver(model, experimental_delta_mode="delta_structured")
result = solver.step(old_split_state, dt_s, deposition_time_s=t_end_s)
stationary = solver.solve_stationary(result.state, deposition_time_s=t_end_s)
```

The same interface accepts `full` and `delta_direct`. No persistent config, driver or default change. Broader geometry and trajectory/performance acceptance remain separate gates.

## 12. Ordinary stationary three-path coupling (RPC-201)

[RPC-200 results](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-200-execution.md) accepted split transient and stationary three-mode equivalence within the tested matched planar 3D scope. RPC-201 connects the same modes to the ordinary stationary solver with explicit physical time and unique trial identities. Native structural connectivity, passive and collective constraints, residual certification and default behavior remain unchanged. Fifteen additional tests prepared; local verification pending. No new persistent configuration or ordinary transient change.

```python
result = solve_stationary_eqs(model, initial_potential_V,
    experimental_delta_mode="delta_structured", deposition_time_s=t_s)
```

## 13. Ordinary stationary verification correction (RPC-201/RPC-202)

[RPC-201 report](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-201-execution.md): 63 passed, 25 failed with the same reported trial-counter NameError; ordinary stationary three-mode acceptance remains pending. The inspected remote source initializes the counter inside the same branch that uses it, so the exact reported failure is not reproduced by source inspection alone. RPC-202 replaces the conditional nonlocal integer with an unconditionally initialized trial-ID iterator. This preserves unique per-solve trial identities and all numerical equations, tests, tolerances and defaults. Verify exact local source/import/bytecode evidence, then repeat the 88 focused cases on the corrected candidate. No broader geometry work until acceptance.

## 14. Stationary root-cause correction (RPC-202/RPC-203)

[RPC-202 report](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-202-execution.md): source preflight passed; 63 passed, 25 failed with ndarray.evaluate AttributeError. Full function inspection establishes the cause: the experimental binding variable `delta` was overwritten by the existing Newton voltage increment `delta = linear_report.solution[:vf.size]`. This explains both the RPC-201 counter error and RPC-202 ndarray error. RPC-203 separates the binding as `delta_execution` and leaves the numerical increment unchanged. Retain iterator metadata and all equations/tests/tolerances. Ordinary stationary acceptance pending the corrected 88-case suite; no geometry extension until acceptance.

## 15. Native 2D represented-strip extension (RPC-203/RPC-204)

[RPC-203 report](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-203-execution.md): 88/88 cases passed, all 25 previous failures recovered and 15 ordinary stationary cases accepted. RPC-204 extends all three paths to native unobstructed single-gap rectangular x-z 2D. Each interval represents area Δx times the actual model represented depth; chart transverse coordinate is a measure, not reconstructed 3D geometry. B accepts exact delta descriptors only under explicit represented-strip selection; A authenticates native source areas and nodes and retains matched-only local support. Actual nonuniform native flux is integrated once. Full independent overlap path, lazy structured and direct remain distinct. Existing split/ordinary stationary mode opt-ins inherit this scope. RPC-204 verified 127/127 focused tests including all twenty-two new cases. No general nonlocal 2D, oblique section, multigap or spacer support claim. Default external planar interface remains 3D. No solver or persistent config edits.

## 16. Ordinary 2D transient three-mode coupling (RPC-205)

[RPC-204 results](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-204-execution.md) verify the represented-strip extension. RPC-205 caches a selected three-mode binding per ordinary 2D model; caller supplies physical end time on each step. Existing passive linear solve, native default, legacy local opt-in and Newton criteria preserved. No deposition evaluation at zero flux. RPC-205 verified 110/110 focused tests including all thirteen new cases. No persistent settings or ordinary 3D changes in RPC-205.

```python
model.enable_experimental_delta_mode("delta_structured")
V = model.implicit_step(V, dt_s, deposition_time_s=t_end_s)
# Or use implicit_step_report with the same keyword for solver diagnostics.
model.disable_experimental_delta_mode()
```

## 17. Ordinary 3D transient three-mode coupling (RPC-206)

[RPC-205 results](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-205-execution.md) accepted all 110 tests. RPC-206 extends the same cached mode API and explicit end-time convention to ordinary 3D. Native optimized node-pair current/Jacobian remains the default; passive zero-RHS shortcut, LU cache, direct and both GMRES strategies retained. Paired Newton and current-only line search use the selected experimental route; no deposition on passive steps. Paired evaluation timing includes Jacobian in the new route, so individual timing categories differ from native. RPC-206 verified 121/121 focused tests including all twenty-two new cases. Same matched single-gap planar support, no production or persistent configuration changes in RPC-206.

```python
model_3d.enable_experimental_delta_mode("delta_structured")
V = model_3d.implicit_step(V, dt_s, deposition_time_s=t_end_s)
model_3d.disable_experimental_delta_mode()  # restore optimized native
```

## 18. Multigap exact-delta extension (RPC-207)

[RPC-206 results](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-206-execution.md) accept all four solver variants on matched single-gap planar 2D/3D. RPC-207 derives independent physical source/lower/upper charts for each unobstructed rectangular gas gap. Source columns are ordered by gap then native lateral index; receiver rows contain all lower patches then all upper patches. Full B integrates each gap's profiles independently and embeds its signed component K into the combined operator; per-gap charge ledgers retained. Structured lazy K and direct fused action use the same local operator. No cross-gap transport or incident-primary interpretation. Actual native lateral flux is applied once to each gap's source area. The existing experimental solver APIs inherit the expanded scope. RPC-207 verified 163/163 tests including all twenty-two new cases. Default external planar interface still single-gap; no blocked/fractional/spacer extension, persistent settings or production changes.

## 19. Fractional rectangular 2D spacer support (RPC-208)

[RPC-207 results](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-207-execution.md) accepted unobstructed multigap exact delta. RPC-208 uses native fractional patches with rectangular in-gap spacers: subtract the union of actual projected obstruction intervals, retain disjoint clear physical strips, and verify areas against native geometry. All pieces of one native slot inherit its field/flux and receiving nodes. Full B integrates exact delta on pieces; lazy structured A uses identity overlap, direct uses native fractional action. Repeated pieces accumulate event rates and nodal currents/J without duplicate event normalization. No nonlocal interception model or node-mask reinterpretation. RPC-208 verified 121/121 focused tests including all eleven new cases. Curved/other obstructions, 3D fractional support and binary node-mask extension were outside RPC-208. No production changes.

## 20. Circular fractional 2D spacers (RPC-209)

[RPC-208 results](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-208-execution.md) accept rectangular fractional 2D support. RPC-209 derives each circular spacer's projected shadow using the actual resolved circle and clipped bounds. Subtract the union of interval shadows and authenticate native active area as before; no circular material geometry is replaced by a box. All three paths retain original slot field, flux and receiver nodes. Fifteen new tests prepared, verification pending: clipped projections, multiple fishing lines, central/lower/upper contact, single/two-gap cases, split trajectories and rejection. Binary node masks, side closures, polygons and 3D curved footprints remain separate. No solver or production changes.

## 21. Circular initialization and grading mesh correction (RPC-209/RPC-210)

[RPC-209 report](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-209-execution.md): 133/136 tests passed, including all circular projection/current/J checks; three circular split trajectories failed during native initial capacitance solve before deposition. The two-line fixture produces a roundoff-scale grading interval (0.0034 to 0.0034000000000000002 m), reproduced by independently enumerating the existing mesh-window arithmetic. This is a plausible cause of the residual failure, not yet verified by a corrected native run. RPC-210 coalesces only roundoff-coincident grading coordinates before subdivision, preserving protected physical features and endpoints and rejecting distinct roundoff-close protected coordinates. Four tests prepared; original circular tests unchanged. No deposition/solver tolerance changes; existing checkpoint axes and provenance untouched. RPC-210 verified 174/174 focused cases, recovering all three circular trajectories with unchanged initialization tolerances.

## 22. Fractional convex polygon spacers and side closures (RPC-211)

[RPC-210 results](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-210-execution.md) accept the mesh correction and circular trajectories. RPC-211 projects actual convex spacer polygons after clipping to resolved bounds and accepts authenticated full-height rectangular side closures. The union of projected intervals is subtracted once; actual native areas remain the binding certificate. Native polygon envelope areas that disagree with clipped physical projection are rejected, not renormalized. Twenty-two tests prepared, verification pending: both vertex orientations, native trapezoids, closure-only and overlapping shadows, two gaps, nonuniform flux and split trajectories. No new mesh, solver or production changes. Binary masks, oblique sections, fractional 3D and nonlocal transport remain separate.

## 23. Native polygon material rasterization correction (RPC-211/RPC-212)

[RPC-211 report](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/develop/docs/audit/reports/RPC-211-execution.md): 152/164 passed; all analytical polygon checks and closure-only support passed, but twelve trapezoid cases failed during native WORLD rasterization before deposition. The existing scalar geometry supports convex polygons; the vectorized material mask had only implemented them for oblique slices. RPC-212 adds native convex polygon membership using resolved bounds and the same orientation-independent edge tests and scaled tolerance as scalar geometry. Material priority, mesh, actual shape, deposition and solver unchanged. Five new tests prepared; all original tests retained. Full native polygon acceptance pending local verification, no production or reference data changes.

## 24. Native polygon acceptance and common F state declaration (RPC-213/RPC-214)

[RPC-213 acceptance](../../../../../docs/audit/reports/RPC-213-review.md) records 173 combined focused passes across RPC-212 and RPC-213 (not a fresh full run). Native convex polygon rasterization accepted within scope. The user resumed Step 1 development. RPC-214 addresses a public in-memory contract inconsistency: full and structured paths validate time, state ID and accepted/trial kind when creating F; direct formerly ignored these required declarations. A shared scalar validator is now used by the explicit state and by the direct bypass without creating snapshots. Valid current/Jacobian calculations, geometry, defaults and numerical tolerances unchanged. Twenty-nine new targeted cases prepared, verification pending. No new geometry or persistent settings.

## 25. Common F acceptance and native node-mask support (RPC-214/RPC-215)

RPC-214 accepted 87 focused tests (29 new). RPC-215 extends the matched three-path exact delta to native binary 2D masks. The native raster blocks both endpoints of obstructed cells. Use whole active dual strips and omit blocked strips from physical K; no fractional reconstruction or claim of analytical gas-facing area. Native action nominal incident event rates on blocked slots remain intact (zero charge and slope). Native mask independently authenticated against raster roles and native active areas. Full B uses the same certified mesh-dependent intervals, structured and direct retain their respective actions. Twelve new tests and two formerly unsupported cases updated to assert mask distinction. Rectangular/circular single and multigap and split rectangular trajectory targeted; no production defaults, new transport law or 3D obstruction scope. Verification pending.

## 26. Native binary 2D acceptance and binary 3D disk scope (RPC-215/RPC-216)

RPC-215 accepted 67/67 focused tests, including twelve new binary 2D cases. RPC-216 extends the matched three-path exact delta to complete native 3D disk-only obstructed gas gaps using the existing node-mask rule. Validate resolved full-height cylindrical spacers, independently compute each lateral node mask using the native disk-distance criterion, authenticate nominal and active dual patch areas and gap identities. Full physical K uses active rectangles only, with explicit blocked-rectangle exclusion; native nominal incident rates remain on blocked slots (zero q and dq). Fractional 3D curved patches, clipped disk domains, mixed extruded obstructions, and nonlocal transport remain outside this increment. Default external planar assembly continues to reject obstructions. Nine new focused cases prepared, verification pending.

## 27. Binary 3D disk acceptance and fractional patch measure (RPC-217/RPC-218)

RPC-217 accepted all 73 focused cases after the RPC-216 interface correction. Native binary 3D disk support accepted within scope. RPC-218 introduces DiskExcludedPatch, nominal rectangle minus union of declared disks in a planar chart; active measure uses the existing native dimensionless projected-area quadrature. Physical layout requires one consistent exclusion measure per surface and disjoint nominal interiors. Transfer supports only matched nominal partitions with identical disk union descriptors, including reordering; no equal-area inference or nominal-rectangle transfer on curved patches. Existing profile assembly explicitly rejects this new descriptor until the native fractional binding and assembly integration are developed. No new transport model or change to native solver/configuration. Nineteen new cases prepared; verification pending.

## 28. Disk-excluded patch acceptance and matched fractional 3D integration (RPC-218/RPC-219)

RPC-218 accepted all 66 focused cases, including 19 new disk-excluded patch cases. RPC-219 extends the native matched exact-delta paths to complete 3D disk-only fractional gaps. Authenticate resolved cylinders, independently reconstruct the native active dual areas with the existing projected-area quadrature, retain DiskExcludedPatch descriptors on each physical chart, and certify matched active coverage. Full B assembles explicit signed species matrices with unit Dirac fraction and active receiving measure; structured K and direct action are unchanged. Nominal rectangle centroids label source support only and do not resample the native field or claim active-area centroid. Existing binary and default external paths remain distinct. Nonlocal transport, independent curved partitions, clipped disk domains and mixed obstructions remain out of scope. Eleven new tests and one revised former rejection test; verification pending.

## 29. Fractional 3D acceptance and independent disk-excluded overlap (RPC-220/RPC-221)

RPC-219/220 combined 106 accepted cases (105 prior passes plus one corrected guard fixture, same production digest; not a fresh 106-case run). Complete matched native fractional 3D disk support accepted within scope. RPC-221 adds explicit allow_nonmatching_disk opt-in to physical overlap and finite-cell kernel projection. For identical canonical charts and disk descriptors integrate the nominal rectangle intersection minus the common disk union. Retain the matched fast path, strict two-sided relative coverage checks, and reject incompatible measures. No renormalization. Native EQS binding, matched Dirac assembly and solver remain unchanged; this is a prerequisite for independent provider partitions, not analytical delta reconstruction or general nonlocal transport. Eight new tests prepared; verification pending.

## 30. Independent disk overlap acceptance and analytic curved Dirac assembly (RPC-221/RPC-222)

RPC-221 accepted 69 focused cases including eight independent overlap cases. RPC-222 adds explicit allow_nonmatching_disk to the single-gap fractional-disk profile assembler. Both receiving roles must completely cover the same declared active source support, using actual resolved disk descriptors and strict overlap marginals. Integrate exact Dirac fractions O_rs/A_s, not a projected finite-cell delta. Nominal rectangle centroids remain source labels; explicit species side assignment, signed charge accounting and existing matched default are retained. Offline only; no native EQS binding, multigap independent layout, partial coverage, nonlocal profile or physics change. Eight new cases prepared; verification pending.

## 31. Independent curved delta acceptance and external finite-cell EQS binding (RPC-222/RPC-223)

RPC-222 accepted 65 focused cases including eight independent curved Dirac assembly cases. RPC-223 adds explicit external_fractional_disk_kernel opt-in to PlanarEQSOutputBinding, requiring fractional_disk and single-gap complete native disk-only support. Interpret provider K as finite-cell constant density; authenticate disk descriptors, footprint bounds, canonical surface charts and full active overlap. Integrate native incident flux into provider source rates, apply K, integrate its receiving density on native active patches and scatter to native nodes. Existing matched paths and default rejection remain unchanged. This is not exact Dirac reconstruction after a receiving-mesh change; descriptor-aware local action and general nonlocal profile evaluation remain distinct tasks. No implicit callback, Jacobian or solver advance. Twelve new tests prepared; verification pending.

## 32. External disk kernel acceptance and descriptor-aware EQS output (RPC-223/RPC-224)

RPC-223 accepted 52 focused cases including twelve external finite-cell fractional-disk tests. RPC-224 introduces evaluate_disk_delta_profiles on the explicit external fractional disk binding. Require retained PlanarProfileAssembly, state identity, uniform native irradiation and complete original source/receiver coverage. Rebuild directly from the original profile amplitudes and explicit species sides onto the authenticated native receiving partition, retaining the provider source partition. The original numerical K and its ledger are not used for the rebuilt current. Reuse existing current integration without a second provider call; no finite-cell interpolation of an analytic delta, implicit advance, nonuniform flux or nonlocal profile support. Nine new cases prepared; verification pending.

## 33. Descriptor-aware disk acceptance and restricted tabulated nonlocal profiles (RPC-224/RPC-225)

RPC-224 accepted 52 focused cases including nine descriptor-aware output cases. RPC-225 adds explicit allow_tabulated_disk to single-gap offline fractional-disk assembly, requiring allow_nonmatching_disk. Exact existing table integrals apply to clear rectangles; for a curved pair require a constant tabulated density over its nominal displacement envelope, including zero outside the table. The averaged active-source mass is then density times active receiving area. Reject unresolved density transitions and continuous profiles, rather than approximate or renormalize them. In-DOMAIN nominal destination mass is computed by the same restriction; excluded or omitted receiving mass remains unassigned, not a modeled sidewall current. Retain delta and mixed species handling, full declared source/receiver coverage, and existing native/descriptor-aware runtime defaults. Ten new tests prepared; verification pending.
