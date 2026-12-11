# Production architecture and code map

Current map reviewed at 07b58f52afaebd3fd9f367067cb5b2296f5a0518; retain the existing responsibilities. The scientific book explains equations; this map explains where to inspect and change code. No new framework or directory hierarchy is required.

| Responsibility | Existing entry point or modules | Contract |
| --- | --- | --- |
| Proposal planning | software/src/mrpc_sim/proposal/expansion.py, plan.py | Resolve declared axes and setup inheritance into WorldRPCSpec, independent numerical policy, physical schedule, stop and recording. No time evolution. |
| WORLD | mrpc_sim/stage0_setup/world.py, rpc_world.py | Physical regions, materials, terminals, detector/ambient geometry. WORLD is not a mesh. |
| DOMAIN and slice | stage0_setup/simulation_domain.py, world_slice.py | Computational selection and cut faces, preserve source geometry and dimension. A 2D slice is not the full finite 3D detector. |
| Spatial mesh | stage0_setup/world_mesh.py, rpc_world.py; dimension backends and spatial_model_*_geometry.py | Discretization, interfaces, material maps, boundary indices. Separate from implicit solve. |
| Model assembly | stage1_run/step_2_eqs_evolution/spatial_model_2d.py, spatial_model_3d.py and their helpers | Build C, G, prescribed/free indices, geometry and source coupling. Inspect actual operator assembly before moving helpers. |
| Avalanche deposition | stage1_run/step_1_deposition/deposition_models.py, deposition_geometry.py, deposition_contracts.py, charge_closures.py | Phi -> q(E,P,g) -> j -> interface/nodal source, signs and support. No advancement. |
| EQS algebra | step_2_eqs_evolution/eqs_solver.py, spatial_model_2d_linear_solver.py, split_eqs.py | Solve stationary/implicit discrete balance for given model, state and dt; no proposal expansion or analysis. |
| Physical operations | shared/operations.py, step_2_eqs_evolution/capacitive_jump.py | Ordered prescribed HV/flux changes; ideal voltage jump is a charge impulse, not finite-time current. |
| Adaptive evolution | step_2_eqs_evolution/simulation.py | Initialize, apply operation schedule, step doubling, accept/reject, stop and record. No geometry study or figure generation. |
| Terminal accounting | step_2_eqs_evolution/terminal_reactions.py | Reactions on actual accepted half-step trajectory and event impulses. |
| Backend interface | mrpc_sim/backends/backend_2d.py, backend_3d.py, api.py | Dimension-specific model/mesh selection and primitive data contracts. |
| Persistence | mrpc_sim/storage/result_store.py, fingerprint.py, timing_log.py; shared/results.py | Primitive state, explicit operating provenance, checksums, resume controls. No scientific analysis. |
| Analysis | mrpc_analysis/shared/derived_point.py and specific/ | Rebuild static model only for compatible derived calculations, verify provenance, never advance physics or overwrite raw output. |
| Orchestration | software/orchestration/run_proposal.py, analyze_proposal.py, plot_proposal_geometry_mesh.py, Makefile | Plan/run/store then analyze separately; setup preflight does not evolve. |
| Electromechanics | stage1_run/step_3_electromechanics/ | Reserved, idle in current production runs. |

Paths after the first row are relative to software/src/mrpc_sim unless prefixed mrpc_analysis; consult actual module headers for exact local imports. This is a navigation map, not a claim that every responsibility is already perfectly separated.

## Mathematical invariants to make visible

Use SI internally. E = -grad(V), J_cond = sigma E, J_disp = d(epsilon E)/dt. C dV/dt + G V = I_dep with terminal reactions; fixed and free partitions and time-dependent prescribed boundary terms must be explicit. I_dep uses actual flux and field, not planned future operations. Explain resistivity conversion ohm cm -> ohm m, flux Hz/cm² -> Hz/m², 2D represented depth and gas-active patch area. Distinguish scalar field convention from vector E. Preserve source neutrality where appropriate, edge reciprocity and free-node conservation.

Absolute float64 voltages can lose electrical drops in highly conductive feed regions. SplitVoltageState stores V_ref and correction separately; compute spatial drops separately and temporal increments before spatial differencing. Rounded companion is lossy, not a precision-current or restart state. Explain which controls and certificates apply to ordinary and split solve and what is not verified. Do not use blanket tolerances to disguise representability failure. Ideal HV jump C delta V has zero free-node impulse; flux-only event leaves voltage continuous.

## Targeted consolidation order

- First audit consumer safety of split final/snapshot/history formats. Actual final split pair is stored; snapshots presently ordinary. Reject unsupported precision-dependent computations rather than invent a new persistence architecture without a demonstrated requirement.
- Review simulation.py (~69 kB, largest simulation file), especially run_transient: separate pure temporal-error/acceptance, operation/event logic and recording helpers only if dependency/test review shows a useful seam. Keep a readable high-level driver; no new abstraction for its own sake.
- Review spatial_model_3d_geometry.py (~47 kB), world_slice.py (~39 kB), spatial_model_3d.py (~34 kB), rpc_world.py (~29 kB): map interfaces between physical regions, mesh, material/operator assembly and solve. Extract geometry-only code only when it removes actual coupling/duplication; preserve primitives and numerical output. File size is a prioritization clue, not proof of defect.
- Review result_store.py, proposal expansion/plan and the largest specific analyzers for duplication and mixed responsibilities. Preserve user-facing commands and proposal IDs. Prefer explicit contracts over hidden state or undocumented inherited defaults.
- Add module and function documentation for non-obvious physics, numerical choices, shapes, units, pre/postconditions and limitations. Avoid commenting obvious statements. Keep reference formulas close to implementation and tests. Each behavior-preserving change requires exact or appropriately tolerance-bounded equivalence and CI; intentional numerical changes separately justified.

No mass renaming, directory moves, global formatting churn or automatic removal of old studies. Architecture review and test evidence determine the smallest meaningful refactors.

## Conductive reference continuity at switching (RPC-046)

The existing opt-in split_reference_min_conductance_S policy now applies both when selecting initial coordinates and when applying a real HV event. The capacitive jump remains in capacitive_jump.py; grouping and state transfer remain in split_eqs.py. The model backends supply their own existing setting. The corrected operation returns a certified state and does not change any G or C edge, enforce equipotential physical voltages, or perform a time advance. The next implicit step still uses the original solver and a fixed reference within the timestep. Flux-only operations are exact no-ops on voltage coordinates. Re-expressing a split pair has finite correction precision; rounded-companion equality and the original realized impulse certificate are required, not assumed. See RPC-045 evidence for the actual post-event failure mechanism and one-step recovery. Full-cycle and 3D performance remain to be established.


## Common analysis precision contract (RPC-047)

The authoritative final split pair is required for electrical diagnostics; rounded temporal views remain primitive visualization data only. Common derived schema 6 omits requested split historical electrical quantities, records omitted names, and reports charge-closure field coverage only for the final pair. The stored-point reader invalidates older split derived products even on partial array loads. The in-memory temporal current summary rejects split rounded histories. No raw format changes, no reconstruction of missing split states, no solver advances by analysis. Other proposal-specific consumers still require review.

## Specific analysis boundaries (RPC-048)

Passive HV field/voltage histories and Abbrescia snapshot comparison require ordinary saved potentials. The shared store predicate detects declared or archived split states (including incomplete pairs); the guards refuse quantitative rounded histories. Shared single-state metrics accept the authoritative pair, not a configured split model's rounded array. HADES archived interpolation preserves split coordinates; coating drop is computed from separately averaged components, and missing authoritative historical excursion is explicit. Mesh-scaling workers benchmark an ordinary assembled passive matrix, not a stored split trajectory. Plotting scalar potential views remains permitted. No raw schema expansion.

## Local scientific-data and metric contracts (RPC-049)

Analysis literature data live under data/measurements and data/simulations, not in the solver. Sparse audit worktrees must include the exact tracked data used by selected tests and resolve imported modules inside the tested worktree. No dummy data or measurement substitution. The 3D deposition geometry uses flattened x-y patches internally; public field_state_metrics returns (n_gaps, ny, nx) for both ordinary and split representations, and (n_gaps, nx) in 2D. Comparison requires matching shapes and masks; numerical physical parameters are unchanged.


## Final consolidation boundaries (RPC-052)

The 3D middle-mesh result verifies the existing WORLD → DOMAIN → mesh → model → adaptive evolution → primitive store → common analysis path. The current model already delegates geometry to RPC3DGeometryMixin (axis construction, material rasterization, source patches, feed connectivity), network assembly and linear solve to separate mixins. WORLD slice code has separate axis-aligned and oblique geometry intersections; no time driver dependency. The large run_transient driver has existing pure temporal helpers (AdaptiveTimeControl, _step_doubling_timing, _normalized_gap_field_error, _split_gap_field_excursions), uses capacitive_jump for event certification and TerminalReactionRecorder for accepted-trajectory accounting. Its length alone is not evidence that moving functions will improve numerical correctness. Retain current source through representative release validation; document any concrete dependency problem before changing it.

A single completed selected point may be valid even when a campaign hook needs unselected controls. The analysis launcher now accepts --common-only (Makefile COMMON_ONLY=1), which runs the same common derived/store/summary/closure/map path and deliberately skips hook resolution/launch. The default still invokes configured hooks; neither completion nor provenance checks are bypassed. Do not build a parallel orchestration path or edit stored manifest metadata to disable a hook. ExecutionTimingLog is independent of primitive storage: proposal/run.py writes run.parent/metadata/execution_timing.csv, tagged by run.name and point_id. Analysis must use the sibling file, if available.


## Scoped architecture disposition (RPC-053)

RPC-052 confirmed the existing dependency boundaries and verified common-only with a real copied run plus 36 focused tests. No concrete dependency defect requiring moving validated solver code was established. R6 is complete for this release preparation; the remaining long functions are not a claim of ideal modularity. The next verification uses the ordinary public run and analysis commands without the common-only option, exercising the normal configured campaign hook. Keep all provenance gates. A new source correction would require a separately reviewed practical defect, not routine restructuring.

## Scoped transparency disposition (RPC-058–079)

See [final acceptance and limitations](../audit/reports/RPC-079.md). The existing responsibility hierarchy is retained; no directory framework introduced. Stage0 `mesh_policy.py` resolves selected mesh keys and 2D shape spacing overrides. Proposal planning resolves actual fixed-point inputs before policy validation, and persists same-read setup inheritance paths, hashes and variable targets. Effective transient policies live in `adaptive_time.py`, `numerical_policy.py`, `ordinary_linear_policy.py`, `capacitance_policy.py` and `configuration_keys.py`. Recognized dormant settings remain permitted. These are resolved policies, not proof of actual work. Backend API declares spatial geometry/operators, nominal boundary setpoints, flux, nodal deposition and evaluated-deposition Jacobian; initialization, boundary operations and implicit steps have call-local reports; capacitance refinement history preserves completed solve diagnostics. Configuration signatures protect against persistent changes after assembly/during execution/before persistence. Shared analysis guards recurse through nested specific analyzers, with a narrow static matrix benchmark exception. No claim of total immutability, complete schema, dynamic architecture enforcement, complete failed-operation telemetry or continuum convergence. The remaining large functions are not themselves a defect. Integrated verification compares actual C/G, primitive arrays, trajectories, terminal reactions and common derived products in 12 bounded cases exactly against main. Stop speculative refactoring; any new defect requires a separate scoped task. Local development uses the single reusable detached worktree outside REPOSITORIES; preserve evidence externally and do not create checkpoint-specific checkouts.
