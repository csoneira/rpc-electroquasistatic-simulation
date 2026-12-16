# v0.5.0 — DOMAIN-scoped modular microphysics architecture

Decision record, 2026-12-16. Revised following the user's explicit F/A boundary and coordinate-awareness clarification. Supersedes the previous E geometry-aware classification and any proposal to make Q the primary external interface. K_sigma is the central physical object, signed deposited surface charge density per declared incident event [C/(event m²)]. Q_rs=A_r K_rs [C/event] is derived for integration and diagnostics.

## Scope and mandatory boundaries

WORLD defines the physical detector; resolve DOMAIN first (if absent, the existing resolved full-WORLD domain). All actual source evaluation, receiver assembly, projection and diagnostics are strictly within DOMAIN. No calculation of exterior WORLD sources, fields or receiving regions. Exterior incident events excluded by construction. If a supplied profile extends outside DOMAIN, account for truncated/escaped signed charge per species without solving exterior physics or silently renormalizing it. Any boundary conditioning or explicit periodic model must be separately stated and reviewed. Preserve the existing validated deterministic behavior during migration; changing historical finite-span conditioning requires a separately reviewed physical policy.

```text
EQS accepted/trial electrical state + prescribed operations
                          |
                  TOOL F (MANDATORY)
                  HV(t), Phi(t,x,y), V(t,x,y,z)
                          |
    +------ replaceable microphysics -------------------+
    | PART 0: E, coordinate-aware (x,y,z), not geometry  |
    |         field/conditions/activity                 |
    | PART 1: D, coordinate-aware (x,y), not geometry    |
    |         q(E), LUT and other constitutive response  |
    |         C, coordinate-aware (x,y), not geometry    |
    |         generic signed deposition profiles        |
    | PART 2: B, geometry-aware DOMAIN assembly         |
    |         physical K_sigma on independent mesh     |
    +---------------------------------------------------+
                          |
                  TOOL A (MANDATORY)
                  validate and project to EQS mesh
                          |
                deposition current -> EQS
TOOL V: unified optional read-only inspection, including F and A
```

F and A are the only mandatory stage boundaries. E, D, C and B are supplied convenience tools, independently replaceable and bypassable. The user may implement everything between F and A, supply an external full K directly to A, or replace any individual intermediate operation (including only the q(E) law in D). Intermediate outputs are documented public inputs to subsequent tools. No user is required to adopt our microscopic mesh, profile family, charge closure or geometry-aware assembler B. A is never bypassed, even for an already EQS-aligned kernel: the transfer may be identity but validation, accounting and final EQS mapping remain mandatory. F remains present for a fixed/precomputed K as the common state and irradiation interface; its consumers need not use every supplied field. No mandatory invocation of V.

## Responsibilities and interfaces

**F — mandatory input interface.** Provide one clear, documented, readily accessible read-only state record (and documented coordinate access/sampling) for applied HV(t), incident Phi(t,x,y), and V(t,x,y,z) on the resolved DOMAIN. SI, explicit physical coordinates/axes, represented depth in 2D, time, electrical state identity and accepted/trial status. HV is the applied supply/terminal command, not necessarily actual gas voltage; retain realized electrical state separately. Preserve authoritative split-potential representation where needed; do not reconstruct tiny differences by subtracting rounded voltage views. F owns the solver-specific state adaptation, coordinate binding and any necessary extraction of geometry-derived numeric sampling descriptors (e.g. gap-interface z coordinates, valid source support, per-gap physical conditions). Expose geometry for B/A or custom geometry-aware providers separately from the numerical arrays; E/D/C must not depend on WORLD/DOMAIN topology or solver internals. No physical closure in F. A public state view is not a requirement to materialize an entire dense 3D array or a full history at every Newton iteration. Time sampling and HV/flux schedules should be accessible without advancing physics.

**E — optional Part 0, electrical prelude.** Coordinate-aware (x,y,z), geometry-independent. Operate on F-provided coordinate data and numeric sampling descriptors, reconstruct physical E=-grad V or effective signed gap field (V_upper - V_lower)/gap using supplied z coordinates and distances, not geometry inspection. E does not identify material boundaries or infer gap locations itself; those descriptors are prepared at the geometry/state boundary. Return spatially indexed fields, physical conditions and source activity with explicit gap/channel identity where needed. No q(E) law. This reconciles geometry-independent E with existing gap-field sampling. F or a custom provider can expose equivalent numerical inputs directly.

**D — optional Part 1, generic response.** Coordinate-aware (x,y), no detector geometry/mesh/solver imports. Evaluate q(E,p,g,...) and derivatives using existing charge closures and LUTs; return q(x,y) and optional profile parameters with gap/channel identity. Supports scalar/array evaluation, externally supplied callable, LUT, or response arrays. Physical gap length is a numeric constitutive input, not a geometry object. Preserve event normalization, validity domain and explicit interpolation/extrapolation. Do not mix field reconstruction or geometry logic with charge closure.

**C — optional Part 1, generic profiles.** Coordinate-aware (x,y) for the source association and relative receiving offsets; no detector geometry. Generate f(delta x,delta y;x,y,conditions) in signed C/(event m²) from D parameters or arbitrary user tables/callables. Support Gaussian, truncated/capped Gaussian, Lorentzian with finite support or integrable variant and explicit amplitude convention. No geometry clipping, material interception or mesh mapping here. Apply integrated-charge normalization once; support species and gap/channel association.

**B — optional Part 2, physical assembly.** Geometry-aware; place profiles on actual DOMAIN source and receiver supports, with explicit spacer/interception and boundary policies, on an independent user/physical mesh. Accept spatially varying or representative profiles. B does not pretend unobstructed profiles determine unique microscopic behavior near obstacles. A custom provider may supply complete physical K instead.

**A — mandatory output interface.** Geometry-aware conservative projection and validation of physical K onto the actual EQS mesh, with receiver assembly and explicit charge accounting. No inferred microscopic transport, arbitrary normalization or silent loss. Input K contains stable source/receiver surface identities, physical supports, coordinates, areas, sign/species, event convention, provenance and validity domain. Output documented EQS-compatible operator and consistent current/derivative coupling. Maintain separation of per-event K and incident flux; apply flux once at current integration. Validate even on identity projection.

## Numerical and activity contract

F exposes the actual trial state for implicit Newton evaluation as well as accepted states. Using only previous accepted V would change the existing nonlinear coupling and is not authorized. Prescribed voltage-independent Phi=0 eliminates source current and derivative work; never remove receiver rows solely because local irradiation is zero. At E=0 omit current work only if closure guarantees zero response; preserve common zero-field derivative or explicit nonsmooth convention and separate current/Jacobian masks. Skipped columns are unevaluated, not universal zero K. Cache/reuse exact state/geometry-dependent work without stale nonlinear derivatives; re-evaluate newly active sources. No threshold-based physics change without approval.

Receiver and source areas in SI; in 2D use explicitly declared represented depth and profile reduction/marginalization assumptions. Source bin averages and receiver patch averages, physically matched surface identifiers. For piecewise-constant kernels on identical physical support, T_r[j,i]=area(R_j intersect R_i)/area(R_j), T_s[l,k]=area(S_l intersect S_k)/area(S_l), K_EQS=T_r K_user T_s^T. Independently validate geometric coverage, component-wise area-integrated charge, source-area-integrated response, and flux-weighted current. For nonuniform flux use overlap-integrated rates or explicitly resolved common quadrature: product of separately averaged K and Phi is not generally conservative. Treat missing coverage as a diagnostic, not a rescaling. Reject incompatible geometry/ambiguous mapping. Preserve zero-area guards and -1 accounting until physical receiver assembly; no silently lost interior deposition. In 2D existing spacer-side assembly maps physical charge to EQS nodes. General 3D nonlocal coupling must not silently use local fast path. Fixed and state-dependent kernels, consistent derivatives of amplitude and profile shape; preserve implicit solver semantics.

## Visualization and computational scope

TOOL V inspects F input HV/flux/V, E field/activity, D q and LUT support, C local profiles, B physical columns/receiver surfaces, A transfer/coverage/current/charge accounting, and final nodal currents. On demand/selected states only, read-only, no extra simulation or mandatory visualization per Newton step. For replaced stages inspect supplied intermediate data if available, without requiring convenience tools to run. Sparse storage and reusable overlap operators initially; support alternative operator representations architecturally. No embedded stochastic endpoint or avalanche sampler in new production chain. External Monte Carlo tools remain free to provide expected-density profiles or K with provenance.

## Sequencing

Historical lightweight MC backend removed on develop RPC-158, immutable v0.4.0 retains code/tests/evidence. No reimplementation or runtime legacy dependency. Review resolved proposal inventory and preserve strict stored-result provenance. M1 mandatory F/A contracts and physical K support; M2 A conservative projection with unequal and nonmatching mesh benchmarks; M3 F state adapter and E/D extraction/generic closure migration, active masks and derivative equivalence; M4 C/B generic profile and geometry assembly with existing deterministic behavior as reference; M5 unified V and independent replacement entry points, runnable examples including custom full F-to-A provider and custom q(E) only; M6 end-to-end equivalence/conservation, scope and performance checks, genuine compatible references, user-approved release gates. This is a staged specification, not evidence tools already exist. All fourteen limitations remain open. No time-delayed kernels, exterior WORLD microphysics, new avalanche transport or unsupported physical validation in this scope.
