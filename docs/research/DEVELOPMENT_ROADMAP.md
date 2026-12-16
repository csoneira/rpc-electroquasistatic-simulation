# RPC-EQS scientific development and release roadmap

Adopted as a development objective on 2026-12-15. Stable baseline: immutable v0.3.0, integration 85a2669ce63b2cec3d049bc326dda15b017ae2d7. User priority 1: solve known numerical deficiencies. Priority 2: make the user-facing microscopic deposition K operator interaction as clear and extensible as possible. The [scientific limitations register](SCIENTIFIC_LIMITATIONS.md) remains authoritative for evidence and status; this roadmap is sequencing, not evidence that limitations are resolved.

## Releases and milestones

| Target | Milestone | Acceptance evidence |
| --- | --- | --- |
| v0.4.0 M1 | Reproduce and isolate numerical failures on the released baseline | Exact resolved native finite-feed 2D plan and event, actual failing iterate or successful crossing, independent balance diagnostics, no physical/tolerance changes |
| v0.4.0 M2 | Correct transient numerical representation and ideal HV jumps | Small reproducer and regression for each demonstrated cause; strict realized capacitive impulse and dynamic free-node/terminal certificates, precision-safe state, no hiding failures |
| v0.4.0 M3 | Native finite-feed irradiation and complete cycle | Unseeded compact 2D startup, irradiation, flux-off, HV-off and discharge with unchanged declared boundary and deposition model; demonstrate actual endpoints and accepted steps |
| v0.4.0 M4 | Quantified temporal accuracy and conservation | Independently reconstruct accepted full/half-step balances and event impulses; matched refinement at common times, field/current observables and predeclared criteria; equilibrium only where separately demonstrated |
| v0.5.0 M1 | DOMAIN-bound physical K contract | Signed K_sigma primary; geometry, source/receiver support, units, events, components, validity and accounting |
| v0.5.0 M2 | TOOL A: conservative mesh transfer | Nonmatching mesh, species and flux-weighted independent benchmarks |
| v0.5.0 M3 | TOOL E and D: state extraction and generic response laws | Preserve q(E)/LUT and zero-field derivatives; source-only activity masks and implicit trial states |
| v0.5.0 M4 | TOOL C and B: generic profiles and DOMAIN assembly | Independent tabulated/analytical profile input, explicit geometry/transport policies, deterministic regression equivalence |
| v0.5.0 M5 | TOOL V and independent entry points | Read-only stage diagnostics and executable examples including externally supplied K |
| v0.5.0 M6 | Integrated verification and release preparation | Conservation, scope, derivative, performance, genuine reference provenance and authorized release gates |
| v0.6.0 | Experimental validation, closure validity, mesh and DOMAIN | Source traceability, calibration/hold-out separation, matched physical inputs and uncertainties; Das passive comparison candidate; independent measurements where available; matched mesh/time/DOMAIN studies and physical weighting |
| v0.7.0 | Active 3D and controlled multigap/spacer studies | Matched 2D/3D controls, active conservation and convergence, line ends and actual geometry; aligned/staggered comparisons with fixed-charge and field-dependent controls, per-gap weighted metrics |
| Later | Additional physics and design applications | Separately approved microscopic coupling extensions, tensor conductivity, patterned electrodes, transport, electromechanics, gain/efficiency or breakdown models with their own verification and validation |

Target versions are proposals for substantial milestones, not automatic publication commitments. Compatible corrections can use patch versions. Work sequentially on develop; promote coherent release candidates through test and main only with exact CI, genuine compatible example references, independent evidence, user release approval and immutable annotated tags. Do not change package metadata early simply to label a work package: it changes the simulation-input digest. Maintain stable public interfaces unless a documented migration is approved. No version changes in the first diagnostic.

## Current milestone disposition (2026-12-16)

M1–M4 for v0.4.0 are accepted for the tested finite-feed 2D configuration; [consolidated evidence](../audit/reports/RPC-149-review.md). No further integration or temporal refinement required for that bounded campaign. Final 0.4.0 metadata, genuine compatible Example 01 reference and exact-head develop CI are verified (RPC150). v0.4.0 was subsequently approved, integrated, verified, tagged and reconciled (RPC-157). v0.5.0 now follows the [approved DOMAIN-scoped microphysics architecture](MICROPHYSICS_ARCHITECTURE.md). Broader limitations remain open; no global solver-default or physical-validation claim.

## Priority 1: numerical research (original plan)

SL-01/02 are demonstrated finite-feed failures, not yet proven to share a cause. SL-03/04/11 are closely related acceptance requirements; SL-08 precision-safe history is needed wherever reconstructing split-state balances requires it. Distinguish representability, algebraic conditioning, nonlinear line search, physical source model, temporal truncation error and discrete spatial error. Do not change physical supply waveforms, geometry, material values, closure, tolerance or default policy to conceal failure. Predeclare quantitative criteria before certification, retain negative results and source/step histories. A passing compact 2D cycle does not certify arbitrary 3D.

First diagnostic: native compact disk-spacer 2D finite-feed case, exact existing proposal, cold start, bounded through the previously failing flux onset (RPC-036). Compare the historical 100 s/1044-step failure against current v0.3.0-equivalent product. Then use evidence to design minimal reproducer and correction. RPC-046 second realized split HV decrement is a separate failure to investigate, not assumed solved by an onset fix. A full numerical audit or broad sweep is not the first action.

## Priority 2: microphysics user boundary

Current implementation has SurfaceDepositionKernel and SurfaceDepositionComponent; K_sigma maps event rates [event/s] to signed receiver current density [A/m²]. Source rate r_s = flux_s A_s [event/s], j_r = sum_s K_rs r_s, I_r = A_r j_r, then assemble only mapped receivers into EQS nodes. K_rs is C/(m² event). Distinguish K_sigma from charge-per-event matrix Q_rs = A_r K_rs [C/event]; the latter is a derived integration/diagnostic quantity; K_sigma remains the primary physical and public interface by user decision. Physical receiver rows lacking an EQS DOF (receiver_nodes=-1) remain explicitly accounted, not silently mapped or dropped. Charge balance uses area-weighted columns; source/sink or unassembled charge must be explained, not forced to neutral without a physical accounting model.

User workflow goal: identify source bins and receiver surfaces; inspect areas, coordinate conventions and represented 2D depth; supply signed deposition by species and event convention; declare field/gas/gap/pressure dependence, interpolation/support and provenance; validate dimensions, mappings and charge accounting; inspect K and resulting current; run EQS without editing solver internals. For field-dependent K, define evaluation and consistent derivative/Jacobian semantics; external transport/microscopic simulation results are not automatically validated just because imported. Preserve existing built-in charge closures and deterministic transport behavior as regression anchors. Retire the lightweight Monte Carlo runtime backend; retain immutable historical evidence. See [architecture](MICROPHYSICS_ARCHITECTURE.md) for E/D/C/B/A/V boundaries, strict DOMAIN scope and staged implementation. No premature file-format commitment.

## Research and publication

Independent transient verification, experimental validation (including measurement uncertainty and calibration separation) and original multigap/spacer research are distinct. Literature and dedicated monogap measurement work can be planned in parallel, but numerical correction is maximum implementation priority and K usability second. Do not treat 29 proposals or passing software CI as proof of all scientific claims. Preserve all fourteen limitation IDs and update their statuses only after evidence review. No broad campaign or additional multiphysics without a bounded objective.
