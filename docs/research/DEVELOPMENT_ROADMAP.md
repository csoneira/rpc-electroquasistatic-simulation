# RPC-EQS scientific development and release roadmap

Adopted as a development objective on 2026-12-15. Stable baseline: immutable v0.3.0, integration 85a2669ce63b2cec3d049bc326dda15b017ae2d7. User priority 1: solve known numerical deficiencies. Priority 2: make the user-facing microscopic deposition K operator interaction as clear and extensible as possible. The [scientific limitations register](SCIENTIFIC_LIMITATIONS.md) remains authoritative for evidence and status; this roadmap is sequencing, not evidence that limitations are resolved.

## Releases and milestones

| Target | Milestone | Acceptance evidence |
| --- | --- | --- |
| v0.4.0 M1 | Reproduce and isolate numerical failures on the released baseline | Exact resolved native finite-feed 2D plan and event, actual failing iterate or successful crossing, independent balance diagnostics, no physical/tolerance changes |
| v0.4.0 M2 | Correct transient numerical representation and ideal HV jumps | Small reproducer and regression for each demonstrated cause; strict realized capacitive impulse and dynamic free-node/terminal certificates, precision-safe state, no hiding failures |
| v0.4.0 M3 | Native finite-feed irradiation and complete cycle | Unseeded compact 2D startup, irradiation, flux-off, HV-off and discharge with unchanged declared boundary and deposition model; demonstrate actual endpoints and accepted steps |
| v0.4.0 M4 | Quantified temporal accuracy and conservation | Independently reconstruct accepted full/half-step balances and event impulses; matched refinement at common times, field/current observables and predeclared criteria; equilibrium only where separately demonstrated |
| v0.5.0 M1 | Public K-matrix scientific contract | Clear sign, units, source/receiver areas, indexing and mapping, per-incident-event versus conditional charge, components, assembled/unassembled accounting, field/gap/pressure dependence and validity domain |
| v0.5.0 M2 | External microphysics workflow | Stable documented input/API boundary, explicit geometry/mesh mapping and sparse matrix interchange design; validation and diagnostics with actionable errors; preserve existing backend, no silent extrapolation or charge loss |
| v0.5.0 M3 | Runnable microphysics examples | Minimal hand-computable signed K, then nonlocal kernel and external microscopic-data example with provenance; GUI/CLI or documented Python integration as appropriate; compare independent current calculation, conservation, field-dependent Jacobian where applicable and persistence/analysis |
| v0.6.0 | Experimental validation, closure validity, mesh and DOMAIN | Source traceability, calibration/hold-out separation, matched physical inputs and uncertainties; Das passive comparison candidate; independent measurements where available; matched mesh/time/DOMAIN studies and physical weighting |
| v0.7.0 | Active 3D and controlled multigap/spacer studies | Matched 2D/3D controls, active conservation and convergence, line ends and actual geometry; aligned/staggered comparisons with fixed-charge and field-dependent controls, per-gap weighted metrics |
| Later | Additional physics and design applications | Separately approved microscopic coupling extensions, tensor conductivity, patterned electrodes, transport, electromechanics, gain/efficiency or breakdown models with their own verification and validation |

Target versions are proposals for substantial milestones, not automatic publication commitments. Compatible corrections can use patch versions. Work sequentially on develop; promote coherent release candidates through test and main only with exact CI, genuine compatible example references, independent evidence, user release approval and immutable annotated tags. Do not change package metadata early simply to label a work package: it changes the simulation-input digest. Maintain stable public interfaces unless a documented migration is approved. No version changes in the first diagnostic.

## Current milestone disposition (2026-12-16)

M1–M4 for v0.4.0 are accepted for the tested finite-feed 2D configuration; [consolidated evidence](../audit/reports/RPC-149-review.md). No further integration or temporal refinement required for that bounded campaign. Final 0.4.0 metadata, genuine compatible Example 01 reference and exact-head develop CI are verified (RPC150). Complete promotion preflight and PR/test CI, then obtain explicit user release approval. Then proceed to v0.5.0 public deposition K contract. Broader limitations remain open; no global solver-default or physical-validation claim.

## Priority 1: numerical research (original plan)

SL-01/02 are demonstrated finite-feed failures, not yet proven to share a cause. SL-03/04/11 are closely related acceptance requirements; SL-08 precision-safe history is needed wherever reconstructing split-state balances requires it. Distinguish representability, algebraic conditioning, nonlinear line search, physical source model, temporal truncation error and discrete spatial error. Do not change physical supply waveforms, geometry, material values, closure, tolerance or default policy to conceal failure. Predeclare quantitative criteria before certification, retain negative results and source/step histories. A passing compact 2D cycle does not certify arbitrary 3D.

First diagnostic: native compact disk-spacer 2D finite-feed case, exact existing proposal, cold start, bounded through the previously failing flux onset (RPC-036). Compare the historical 100 s/1044-step failure against current v0.3.0-equivalent product. Then use evidence to design minimal reproducer and correction. RPC-046 second realized split HV decrement is a separate failure to investigate, not assumed solved by an onset fix. A full numerical audit or broad sweep is not the first action.

## Priority 2: microphysics user boundary

Current implementation has SurfaceDepositionKernel and SurfaceDepositionComponent; K_sigma maps event rates [event/s] to signed receiver current density [A/m²]. Source rate r_s = flux_s A_s [event/s], j_r = sum_s K_rs r_s, I_r = A_r j_r, then assemble only mapped receivers into EQS nodes. K_rs is C/(m² event). Distinguish K_sigma from charge-per-event matrix Q_rs = A_r K_rs [C/event]; the latter may be a more natural external input, but any interchange design must document and test conversion. Physical receiver rows lacking an EQS DOF (receiver_nodes=-1) remain explicitly accounted, not silently mapped or dropped. Charge balance uses area-weighted columns; source/sink or unassembled charge must be explained, not forced to neutral without a physical accounting model.

User workflow goal: identify source bins and receiver surfaces; inspect areas, coordinate conventions and represented 2D depth; supply signed deposition by species and event convention; declare field/gas/gap/pressure dependence, interpolation/support and provenance; validate dimensions, mappings and charge accounting; inspect K and resulting current; run EQS without editing solver internals. For field-dependent K, define evaluation and consistent derivative/Jacobian semantics; external transport/microscopic simulation results are not automatically validated just because imported. Keep existing built-in closures as reproducible examples. Choose interchange format and public API after contract audit and review; no premature backend or format commitment.

## Research and publication

Independent transient verification, experimental validation (including measurement uncertainty and calibration separation) and original multigap/spacer research are distinct. Literature and dedicated monogap measurement work can be planned in parallel, but numerical correction is maximum implementation priority and K usability second. Do not treat 29 proposals or passing software CI as proof of all scientific claims. Preserve all fourteen limitation IDs and update their statuses only after evidence review. No broad campaign or additional multiphysics without a bounded objective.
