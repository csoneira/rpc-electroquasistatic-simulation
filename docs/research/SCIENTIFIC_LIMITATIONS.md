# Scientific limitations and research backlog

**Status:** living register of open scientific and numerical validation questions, established 2026-12-11. Baseline: integrated RPC-084 implementation at `9d07f5eb462bdb222eab6cacfc424b5ffd964207`, simulation input digest `5a4b6c91588bc1365a3b94d15f9a1e10bd321736c6eca2fa3bcdc8460203522e`. See [release readiness](../release/READINESS.md), [proposal register](../release/PROPOSALS.md), [scientific reference book](../library/00_BOOK_GUIDE.md), and [RPC-085 acceptance](../audit/reports/RPC-085-acceptance.md).

This is the single convenient starting register for future scientific work, not a second executable proposal catalog or an authorization to run simulations. It separates a demonstrated failure, an unverified scope, and an explicit modeling assumption. A passing software test, successful solver endpoint, and numerical equivalence do not by themselves establish experimental validation. Existing results keep their producing revision and digest. Prior priorities below are proposed by ChatGPT for sequencing; no new numerical tolerance, physics parameter, or default is approved by this document.

## Current numerical evidence (2026-12-16)

The numerical reliability campaign for proposed v0.4.0 is accepted for the specific unseeded 2D finite-feed disk-spacer configuration, using experimental grouped split storage (1 S reference threshold) and growth threshold 0.01 with unchanged acceptance controls. [Consolidated RPC-149 review](../audit/reports/RPC-149-review.md) records the producing revision, digest, all gates and retained hashes. All 6,210 returned implicit advances across three temporal levels and all four transitions per level passed exact discrete current/energy or impulse checks; all 170 adjacent-level agreement checks and nine selected convergence-order checks passed. This does not certify every proposal, a production default, independent microscopic closure, spatial convergence, equilibrium or arbitrary 3D. The historical evidence below is retained; status is scoped, not deletion of limitation IDs.

## Priority and status

| ID | Open limitation | Status | Suggested priority |
| --- | --- | --- | --- |
| SL-01 | Native finite-feed irradiation/startup | Corrected in tested native 2D cycle; broader scope open | High |
| SL-02 | Native finite-feed shutdown and complete HV cycle | Abrupt native cycle and controlled decrements verified; broader switching open | High |
| SL-03 | Independent transient conservation certification | All three retained trajectories certified; general scope open | High |
| SL-04 | Temporal convergence and adaptive field-error control | Three-level whole-cycle accuracy/order verified; general controller scope open | High |
| SL-05 | Active 3D and finite-feed 3D operation | Unverified production scope | High |
| SL-06 | Mesh, geometry rasterization and continuum field convergence | Bounded passive evidence only | High |
| SL-07 | DOMAIN, spacer pitch, line ends and 2D/3D correspondence | Unresolved physical/computational equivalence | Medium–high |
| SL-08 | Quantitative split-potential histories and snapshots | Unsupported with rounded views alone | High when requested |
| SL-09 | Charge-closure gas-gap and field-domain validity | Explicit extrapolation/clamping assumptions | High |
| SL-10 | Independent experimental validation and supply model | Calibration/held-out evidence under assumptions | High |
| SL-11 | Equilibrium claims and stopping interpretation | Fixed-horizon and bounded diagnostics | Medium–high |
| SL-12 | Controlled comparison of proposal families | Some confounded/unmatched cases | Medium |
| SL-13 | Gain, efficiency, breakdown and electromechanics | Not established by verified EQS scope | Separate research |
| SL-14 | Coverage of full scientific campaign catalog | Representative verification only | Select by objective |

## Detailed open questions and resolution criteria

### SL-01 — Native finite-feed irradiation/startup

**Current scoped evidence:** RPC119 corrected ordinary active Newton convergence; RPC137–142 verified grouped split native startup and complete cold-start cycle with experimental growth 0.01. RPC147 independently certified every baseline advance. Other native configurations and default policies are not established. See [RPC-149 review](../audit/reports/RPC-149-review.md).

**Evidence:** [RPC-036](../audit/reports/RPC-036.md) reproduced the ordinary-potential active solver failure at the irradiation event at 100 s. [RPC-037](../audit/reports/RPC-037.md) established one converged split implicit step at dt=0.002 s, not a full adaptive trajectory. [RPC-040](../audit/reports/RPC-040.md) and [RPC-041](../audit/reports/RPC-041.md) established bounded seeded split segments at constant HV, irradiation and flux-off recovery. These do not prove native initialization and complete startup for the finite-feed configuration.

**Consequence:** do not label native ordinary or split finite-feed startup production-certified. Preserve the verified direct-electrode 2D workflow as a distinct model.

**Proposed closure evidence:** reproduce the exact failing configuration and event; isolate physical versus representability/solver failure; validate both boundary treatment and deposition; demonstrate converged accepted adaptive steps with local and terminal current certificates through the previously failing interval, then a separately authorized complete startup. No tolerance relaxation to hide failure.

### SL-02 — Native finite-feed shutdown and complete cycle

**Current scoped evidence:** RPC132–135 corrected storage recovery and verified controlled decrements and relaxation; RPC140 completed the abrupt native cycle with both strict switching certificates. RPC147–149 independently certified all three levels and exact flux-only continuity. Arbitrary progressive waveforms, wider finite-feed geometry and physical supply validation remain open. See [RPC-149 review](../audit/reports/RPC-149-review.md).

**Evidence:** [RPC-046](../audit/reports/RPC-046.md): first smooth decrement and six subsequent adaptive steps accepted, second decrement (HV scale 0.998816, another 1.772 V decrease) failed ideal free-node charge conservation (3.073757e-29 C vs 1.251526e-29 C limit, node 103). [RPC-044](../audit/reports/RPC-044.md) and [RPC-045](../audit/reports/RPC-045.md) document intermediate diagnoses and bounded recovery.

**Consequence:** complete abrupt/progressive native finite-feed switching (ordinary/split) is experimental. Existing smooth-HV program is verified only for its direct-electrode reference; not a universal supply response or default.

**Proposed closure evidence:** preserve separate impulse and finite-time current accounting; demonstrate strict realized jump certificates, post-event relaxation, full ordered startup/irradiation/flux-off/shutdown/recovery with actual events and endpoints, across a documented set of relevant cases. A finite-ramp physical supply model, if desired, is a separate explicitly justified research choice.

### SL-03 — Transient conservation and independent certificates

**Current scoped evidence:** RPC147–149 verified all 6,210 returned advances (414 discarded full trials, 5,796 accepted advances over three trajectories), strict free-node/terminal gates and discrete BE energy balance, plus four operation transitions per level. Retained raw evidence is audit-specific; no independent microphysics or general product-store certification. See [RPC-149 review](../audit/reports/RPC-149-review.md).

**Evidence:** [RPC-040](../audit/reports/RPC-040.md) reports authoritative final free stationary residual 1.08e-14 A, rounded companion 2.41e-8 A; stationary residual is not a dynamic certificate. [RPC-041](../audit/reports/RPC-041.md) retained accepted-attempt timing but not individual half-step states/residual vectors. Existing terminal reaction and split tests are useful, not independent full-trajectory verification.

**Proposed closure evidence:** define accepted-step discrete balance using actual half-step trajectories, nodal/free and terminal reactions, deposition signs and source neutrality where applicable; retain enough authoritative data to independently reconstruct the residual and event charge impulse. Test applicable conservation gates in passive and active cases; preserve SI units and 2D represented depth. Avoid confusing stationary residual with time-dependent balance.

### SL-04 — Temporal convergence and adaptive field accuracy

**Current scoped evidence:** RPC143/144 compared 828/1,656/3,312 accepted advances at 17 matched states, 85 mixed agreement gates per pair and nine observed orders 0.9411–0.9979; all passed. Prescribed accepted-grid subdivision is not a universal adaptive-error guarantee. Field absolute tolerance remains unset and hard field-change enforcement disabled; growth 0.01 is experimental. See [RPC-149 review](../audit/reports/RPC-149-review.md).

**Evidence:** [RPC-050](../audit/reports/RPC-050.md): one seeded 100–101 s active segment, dt cap 0.016 s versus observed previous max 0.064 s, mean voltage/current differences 0.008755%/0.11165%; prior coarse raw output unavailable and source/step history differ. No formal order or pointwise comparison. [RPC-040](../audit/reports/RPC-040.md), [RPC-041](../audit/reports/RPC-041.md): gap-field absolute tolerance unset; recorded zero normalized gap error is not proof of field accuracy; configured field-change bound not enforced in those runs.

**Proposed closure evidence:** matched source/config/initial states, multiple justified time resolutions, common physical-time samples, pointwise and integrated observables, accepted/rejected steps and runtime; distinguish potential error from field and current error, and prove any chosen error controller meets stated goals. Predeclare tolerances and convergence criteria.

### SL-05 — Active 3D and finite-feed 3D

**Evidence:** [RPC-051](../audit/reports/RPC-051.md) verified one passive central direct-electrode line segment with 1,650 nodes, 10 s endpoint, 377 supersteps, zero flux; no finite feed. [RPC-078](../audit/reports/RPC-078-execution.md) and [RPC-084](../audit/reports/RPC-084-execution.md) compare short diagnostic trajectories, not a native full active 3D campaign.

**Proposed closure evidence:** start with compact matched passive/active cases and independently checked assembly, deposition receiver geometry, material and source mappings, local/terminal conservation, spatial/time refinement and resource profile. Expand to native active 3D and finite feed only after smaller cases pass. Do not equate 2D or planar 3D tests with certification of arbitrary 3D geometry.

### SL-06 — Mesh, rasterization, local fields and continuum convergence

**Evidence:** [RPC-026](../audit/reports/RPC-026.md), [RPC-029](../audit/reports/RPC-029.md), [RPC-030](../audit/reports/RPC-030.md), [RPC-032](../audit/reports/RPC-032.md), [RPC-033](../audit/reports/RPC-033.md): bounded passive 2D microgap studies. [RPC-051](../audit/reports/RPC-051.md): +8.461% raster volume difference for the 0.225 mm 3D line; local cell-center field maxima have no continuum convergence certificate, initial charge indicator uncertified.

**Proposed closure evidence:** matched geometry and DOMAIN across spatial resolutions; quantify actual material volumes, contact/clearance geometry, field interpolation and sampling; report convergence of integrated observables and explicitly defined local statistics. Treat singular/near-contact peaks separately; establish whether a continuum peak is well-defined before claiming convergence. No geometry tuning to force agreement.

### SL-07 — DOMAIN, pitch, line ends and 2D/3D correspondence

**Evidence:** [RPC-042](../audit/reports/RPC-042.md), [RPC-043](../audit/reports/RPC-043.md), [RPC-052](../audit/reports/RPC-052.md), [proposal register](../release/PROPOSALS.md): unresolved legacy 3D width distinction in passive/domain cases; distinct WORLD versus computational DOMAIN and cut-face boundary assumptions. [RPC-051](../audit/reports/RPC-051.md) verifies a central segment only, not finite line ends or exact 2D/3D correspondence.

**Proposed closure evidence:** controlled spacer pitch, width and clearance scans with matched detector geometry and physical operations; enlarge DOMAIN or vary cut conditions systematically, include end effects where relevant; compare appropriately depth-normalized 2D and 3D observables only for matched physical regions. Preserve distinct proposal IDs unless equivalence demonstrated.

### SL-08 — Split-potential history precision

**Current scoped evidence:** RPC142–144 retained authoritative full split pairs in external audit artifacts, and RPC147–149 verified their accepted chains. This does not implement a general persisted product split history or certify checkpoint restoration. See [RPC-149 review](../audit/reports/RPC-149-review.md).

**Evidence:** [RPC-047](../audit/reports/RPC-047.md)–[RPC-049](../audit/reports/RPC-049.md), [architecture](../release/ARCHITECTURE.md): final split reference/correction pair is authoritative; rounded historical/snapshot potential views are not reliable for quantitative spatial electrical differences or displacement-current diagnostics. Historical unsupported calculations are guarded, omitted or refused; optional/external consumers not exhaustive. Split stability correction epochs have a narrower purpose than general authoritative histories.

**Proposed closure evidence:** if scientific work requires quantitative histories, preserve sufficient authoritative reference/correction information and event/reference transitions; verify differences separately, exact reconstruction checks, restart and analysis round trip; quantify storage/memory costs. Never reconstruct lost corrections from rounded arrays. Visualization remains distinct from precision diagnostics.

### SL-09 — Charge-closure validity and extrapolation

**Evidence:** [proposal register](../release/PROPOSALS.md), [RPC-053](../audit/reports/RPC-053.md), [RPC-079](../audit/reports/RPC-079.md): both Abbrescia models extend the 0.25 mm anchor to 2 mm. Carboni (2 mm) and miniTRASGO (1 mm) use the Lippmann–Riegler LUT outside its 0.1–0.3 mm gap support with clamping. Field-domain extension warnings occur in reference cases, including a table's 200 kV/cm upper endpoint in the bounded anchor trajectory. Some detector-specific gas/footprint closures are assumed or uncalibrated.

**Proposed closure evidence:** quantify actual field/gap/pressure support in each relevant persisted trajectory; compare with independent measurements or justified model calculations within and beyond support; define uncertainty and sensitivity to closure and extrapolation; document model validity domain. No silent clamp changes, calibration to held-out data or extrapolation presented as established physics.

### SL-10 — Experimental validation and HV supply representation

**Evidence:** [RPC-053](../audit/reports/RPC-053.md), [READINESS](../release/READINESS.md): full historical direct-electrode 2D reference completed; ABS=10 is a calibration anchor, ABS=2.2 held-out modeled current 4.205% below digitized measurement. Active-area versus footprint and center metrics differ. 999 s snapshot is finite time, not an equilibrium certificate. Progressive staircase is a phenomenological assumed protocol, not measured supply response. Carboni and remaining literature proposals are not independently validated simply because declared.

**Proposed closure evidence:** retain calibration/hold-out separation, source metadata, measurement uncertainty and digitization uncertainty, geometry/material/operating support and comparable area definitions; validate actual supply/electrode boundary representation separately. Report residuals honestly, distinguish reproducing earlier model outputs from agreement with experiment, and avoid parameter tuning to force agreement.

### SL-11 — Equilibrium interpretation and stopping

**Current scoped evidence:** native 11,000 s cycle stopped at its fixed-time horizon. Final maximum rounded voltage about 2.057 V and energy 1.109 nJ do not establish equilibrium. See [RPC-149 review](../audit/reports/RPC-149-review.md).

**Evidence:** [RPC-040](../audit/reports/RPC-040.md), [RPC-053](../audit/reports/RPC-053.md), [proposal register](../release/PROPOSALS.md): finite-time endpoints and stationary residuals alone do not prove physical equilibrium. Some nominal stabilization comparisons use a fixed 2,000 s horizon; proposal names are not certificates.

**Proposed closure evidence:** define equilibrium observables, window and residual criteria, verify actual termination reason and stability under relevant physical conditions, distinguish reaching a safety horizon or wall-clock limit from reaching equilibrium. Where appropriate, corroborate with independent stationary solution and temporal behavior; no unapproved tolerance changes.

### SL-12 — Controlled comparison of proposal families

**Evidence:** [RPC-042](../audit/reports/RPC-042.md), [RPC-052](../audit/reports/RPC-052.md), [proposal register](../release/PROPOSALS.md). Some comparisons vary geometry, glass, gap count, voltage, rate, schedule, DOMAIN, closure and recording jointly. Examples: Lippmann–Riegler multigap cases differ in more than gap count; microgap adaptation and fixed benchmark share nominal geometry but not waveform/history; legacy width distinction unresolved. Available axes are not independent experimental validation.

**Proposed closure evidence:** define each research question as matched controls and a clear comparison projection, explicitly separate physical from computational factors, use actual resolved plan signatures and persisted metrics. Keep distinct scenarios where control conditions differ.

### SL-13 — Physics outside current verified EQS scope

**Evidence:** [scientific reference book](../library/00_BOOK_GUIDE.md), [RPC-033](../audit/reports/RPC-033.md), [architecture](../release/ARCHITECTURE.md): passive fields do not establish gain, efficiency or breakdown. Electromechanics stage reserved/idle; new calibrations, new solvers and electromechanics deferred. No independent proof of detector performance follows from a slow-timescale EQS field solution.

**Proposed closure evidence:** separately scope the requested physical model, inputs and measurable observables, validate against appropriate evidence, and establish coupling and numerical stability before extending production claims.

### SL-14 — Campaign-wide coverage and historical provenance

**Current scoped evidence:** the compact finite-feed numerical campaign and genuine Example01 reference regeneration passed scoped gates; full CI passed 722 tests on each supported Python version at RPC146. This is representative numerical verification, not validation of all resolved points. See [RPC-149 review](../audit/reports/RPC-149-review.md).

**Evidence:** [RPC-084 acceptance](../audit/reports/RPC-084-acceptance.md), [READINESS](../release/READINESS.md): 29 proposals/545 resolved definitions byte-identical, 12 representative trajectories/572 arrays exactly equal, 630 regression tests. Full direct-electrode and passive 3D reference runs remain historical producing-digest evidence; short equivalence trajectories do not validate every proposal.

**Proposed closure evidence:** choose risk- and research-driven representative campaigns, record exact inputs, code, environment and artifacts; distinguish planned, executed, numerically verified and experimentally validated points. Do not launch all 545 simply to claim coverage. Re-run a full native reference only under separate authorization and with correct producing provenance.

## Suggested sequencing and maintenance

The bounded SL-01/02 and SL-03/04 numerical campaign is accepted. Consolidate the proposed v0.4.0 candidate, then prioritize the public deposition K contract (v0.5.0 roadmap). Wider mesh/DOMAIN questions SL-06/07 and active 3D SL-05 remain separately scoped. Closure and measurement investigations SL-09/10 may proceed as separately scoped research; SL-08 is required when quantitative split histories are scientifically necessary. SL-11/12 constrain interpretation of all studies; SL-13/14 are objective-dependent. This ordering is a recommendation, not permission to execute all studies.

For every resolution, retain the original limitation ID, actual evidence path, producing digest, experiment configuration, predeclared acceptance criteria, numerical and measurement uncertainty, and scope of the conclusion. Change status only after independent evidence review. Keep negative results and unresolved questions; do not silently delete or rename them. Production software reliability issues are tracked separately in the [RPC-086 audit](../audit/reports/RPC-086.md).
