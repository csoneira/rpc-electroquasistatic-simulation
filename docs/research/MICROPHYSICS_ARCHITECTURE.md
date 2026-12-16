# v0.5.0 — DOMAIN-scoped modular microphysics architecture

Decision record, 2026-12-16, following user design discussion. Supersedes the suggestion that Q be the primary external interface in RPC-157. K_sigma is the central physical object, signed deposited surface charge density per declared incident event [C/(event m²)]. Q_rs=A_r K_rs [C/event] is derived for integration and diagnostics, not the primary interface.

WORLD defines the physical detector; resolve DOMAIN first (if absent, the existing resolved full-WORLD domain). All actual source evaluation, physical receiver assembly, projection and diagnostics are strictly within DOMAIN. No calculation of exterior WORLD sources, fields or receiving regions. Exterior incident events excluded by construction. If a supplied profile extends outside DOMAIN, account for truncated/escaped signed charge per species without solving exterior physics or silently renormalizing it. Any boundary conditioning or explicit periodic model must be separately stated and reviewed. Preserve existing validated deterministic behavior during migration; changing historical finite-span conditioning requires a separately reviewed physical policy.

```text
V trial/accepted + Phi(t,x,y) + DOMAIN geometry
                  |
               TOOL E [geometry-aware]
                  | conditions + opaque source IDs + activity
               TOOL D [generic q(E,p,g,...) laws/LUT]
                  | per-source charge and profile parameters
               TOOL C [generic profiles f(delta x,delta y)]
                  | signed density profile(s)
               TOOL B [DOMAIN geometry-aware assembly]
                  | K_sigma on independent user/physical mesh
               TOOL A [DOMAIN conservative projection]
                  | K_sigma on current EQS mesh
          deposition current -> EQS -> updated V
TOOL V: read-only unified visualization of all microphysics stages
```

All intermediate contracts independently usable; user can provide D outputs, arbitrary tabulated/analytical C outputs or complete physical K before A. Full K identifies source/receiver supports in same resolved DOMAIN geometry, units, event convention, ordering, areas, sign/species, provenance and validity domain. No requirement to use EQS mesh upstream. Neither C nor D imports geometry/mesh/solver. They take vectorized physical conditions and opaque IDs, not absolute detector coordinates or geometry objects; position-indexed q(x,y) reconstructed using E/B association. D owns existing charge closures and LUTs; C owns profile generation (arbitrary tables, Gaussian, truncated/capped Gaussian, Lorentzian with finite support or integrable variant, etc.). Specify integrated charge vs density amplitude; apply normalization once and preserve event conventions. B maps relative profiles to physical surfaces with explicit geometry-dependent transport/spacer policy. A is numerical transfer only: no inferred microscopic transport.

E extracts signed effective gap field (V_upper - V_lower)/gap and/or reconstructed vector E=-grad V, pressure/gap/etc., prescribed flux and valid source IDs from trial electrical state, including implicit Newton evaluations. Flux stays separate from per-event K. Phi=0 eliminates source current and derivative work for prescribed voltage-independent flux; never remove receiver rows solely because local irradiation is zero. At E=0 omit current work only if closure guarantees zero response; preserve common zero-field derivative or explicit nonsmooth convention and separate current/Jacobian masks. Skipped columns are unevaluated, not universal zero K. Cache/reuse exact state/geometry-dependent work without stale nonlinear derivatives; re-evaluate newly active sources. No threshold-based physics change without approval.

## Numerical contract

Receiver and source areas in SI; in 2D use explicitly declared represented depth and profile reduction/marginalization assumptions. Source bin averages and receiver patch averages, physically matched surface identifiers. For piecewise-constant kernels on identical physical support, T_r[j,i]=area(R_j intersect R_i)/area(R_j), T_s[l,k]=area(S_l intersect S_k)/area(S_l), K_EQS=T_r K_user T_s^T. Independently validate geometric coverage, component-wise area-integrated charge, source-area-integrated response, and flux-weighted current. For nonuniform flux use overlap-integrated rates or explicitly resolved common quadrature: product of separately averaged K and Phi is not generally conservative. Treat missing coverage as a diagnostic, not a rescaling. Reject incompatible geometry/ambiguous mapping. Preserve zero-area guards and -1 accounting until physical receiver assembly; no silently lost interior deposition. In 2D existing spacer-side assembly maps physical charge to EQS nodes. General 3D nonlocal coupling must not silently use local fast path. Fixed and state-dependent kernels, consistent derivatives of amplitude and profile shape; preserve implicit solver semantics.

## Visualization and computational scope

TOOL V inspects E field/flux/activity, D q and LUT support, C local profiles, B physical columns/receiver surfaces, A transfer/coverage/current/charge accounting, and final nodal currents. On demand/selected states only, read-only, no extra simulation or mandatory visualization per Newton step. Sparse storage and reusable overlap operators initially; support alternative operator representations architecturally. No embedded stochastic endpoint or avalanche sampler in new production chain. External Monte Carlo tools remain free to provide expected-density profiles or K with provenance.

## Sequencing

First retire historical lightweight MC backend, keeping v0.4.0 immutable and original code/tests/evidence available by tag. No reimplementation or runtime legacy dependency. Review failed develop CI and preserve strict stored-result provenance. M1 geometry-bound K contract; M2 A conservative projection with unequal and nonmatching mesh benchmarks; M3 E/D extraction and generic closure migration, active masks and derivative equivalence; M4 C/B generic profile and geometry assembly with existing deterministic behavior as reference; M5 unified V and independent entry points, runnable examples; M6 end-to-end equivalence/conservation, scope and performance checks, genuine compatible references, user-approved release gates. This is a staged specification, not evidence tools already exist. All fourteen limitations remain open. No time-delayed kernels, exterior WORLD microphysics, new avalanche transport or unsupported physical validation in this scope.
