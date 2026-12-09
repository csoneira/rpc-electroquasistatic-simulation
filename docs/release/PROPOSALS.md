# Proposal register

Initial classification from all 29 actual proposal.json definitions at 07b58f52afaebd3fd9f367067cb5b2296f5a0518. This is a scientific organization and proposed disposition, not a second executable registration index. The runner continues to discover proposal.json files. All IDs, configurations, result identities and historical data are retained. [RPC-042](../audit/RPC-042.md) verified all 29 native plans: 545 points (337 2D/208 3D), 37 physical setup paths, 49 computational setup paths, all 20 declared analysis hooks present, 9 common-only. Resolution is not proof of execution or scientific validity. "Keep" means retain the scientific purpose, not certified production operation.

| Proposal ID | Total | 2D | 3D | Scientific purpose and proposed disposition |
| --- | ---: | ---: | ---: | --- |
| abbrescia_alice_direct_electrode | 2 | 2 | 0 | Literature comparison; two coupled measured operating points. Keep as reference validation, RPC-028 evidence; calibration versus held-out, ideal full-face electrodes and diagnostic switching disclosed. |
| abbrescia_alice | 9 | 5 | 4 | Literature-related finite-feed reference; voltage × rate axes, 2D/3D. Keep distinct from ideal direct proposal; native finite feed unresolved; classify comparison assumptions, do not claim matched Cartesian points all measured. |
| carboni_high_rate | 20 | 10 | 10 | Literature comparison across 10/10.8 kV and five rates; idealized feed/spacers. Keep as separate validation candidate, LUT gap clamp from 2 mm outside 0.1–0.3 mm; inspect measured support and manual CI evidence before claiming validation. |
| santonico_cardarelli_1981 | 24 | 12 | 12 | Historical Bakelite RPC application, voltage/rate scan; research reconstruction unless independent comparison established. |
| passive_hv_turn_on | 18 | 9 | 9 | Passive direct/finite-feed line/disk setups, dimensions and DOMAIN depths. Keep reference baseline, clarify which comparison changes physical geometry versus DOMAIN. |
| active_rate_hv_turn_on | 2 | 0 | 2 | Direct vs external-feed spacer active operation, Lippmann–Riegler closure. Keep related to passive family; distinguish physical configuration from numerical tests. |
| disk_spacer_active_solver_assessment | 5 | 2 | 3 | Active compact finite-feed 2D/3D direct and GMRES variants. Keep computational benchmark, seeded 2D evidence RPC-037–041; native ordinary irradiation failure and split abrupt HV-off stagnation; full native cycle experimental, 3D unverified. Clarify duplicate central-slice abstract. |
| disk_spacer_mesh_scaling | 2 | 1 | 1 | Passive 2D/3D mesh scaling. Keep benchmark, no broad sweep required for release. |
| domain_size_3x3_disk_hv_feed | 7 | 4 | 3 | DOMAIN y-depth scan central cut versus full 3D. Keep numerical sensitivity, distinguish true 3D depth effects from repeated 2D cuts and compare passive_hv_turn_on overlap. |
| glass_resistivity_transients | 72 | 36 | 36 | Physical rho, voltage, rate scan. Keep research, not numerical verification. |
| microgap_field_redistribution | 10 | 5 | 5 | Lower-contact filament clearance scan and local 25 µm reference. Keep physical investigation; bounded 2D evidence RPC-026/029/030/032/033, not universal 3D/pitch convergence. |
| microgap_mesh_adaptation | 4 | 4 | 0 | Fixed geometry thin/middle/thick versus adapted mesh. Keep numerical benchmark; coarsening explicitly disabled, review controls and comparability. |
| microgap_potential_mesh_benchmark | 5 | 5 | 0 | Five passive 2D meshes, initial HV held on. Keep baseline numerical comparison; inspect overlap with adaptation without merging different protocols. |
| microgap_potential_mesh_benchmark_3d | 5 | 0 | 5 | Five 3D meshes, limited central line segment and assumed y-uniformity. Keep separate dimension-specific benchmark; candidate small representative 3D test, not line-end physics. |
| lippmann_riegler | 56 | 28 | 28 | Planar vs spacer bars, zero vs empirical charge, seven rates. Keep controlled closure/geometry comparison; document LUT support, no experimental comparison inferred. |
| lippmann_riegler_single_gap_turn_on | 1 | 1 | 0 | Spacer-free 0.3 mm LUT-native one-gap 2D full switching case. Keep compact reference candidate for canonical workflow/temporal checks. |
| lippmann_riegler_multigap_equilibrium | 4 | 4 | 0 | Three-gap vs DFH-inspired five-gap, matched no-flux controls; not gap-count-only comparison. Keep research, document different detector inputs and stabilization criterion. |
| lippmann_riegler_two_gap_staggered | 6 | 6 | 0 | Matched aligned/staggered and zero-flux controls, high rates. Keep physical comparison, review LUT support. |
| lippmann_riegler_two_gap_hv_scan | 30 | 30 | 0 | Same family, voltage and rate scan incl cosmic. Keep research extension, clarify overlap and controls. |
| dfh_aligned_staggered | 36 | 18 | 18 | Five-gap half-stack with representative assumed layouts and noncalibrated gas closure. Keep explicitly exploratory, not literal chamber reconstruction. |
| marq_tof_tracker | 60 | 30 | 30 | Five-gap planar vs representative fishing lines, voltage/rate axes. Keep detector application, not validation absent measurements. |
| minitrasgo | 60 | 30 | 30 | Two-gap 300 mm square, staggered vs aligned lines and rate/voltage. Keep application, preserve 2D/3D distinction. |
| lip_monogap_rpc | 4 | 0 | 4 | 30 cm square wire-fed passive electrode pattern comparison. Keep passive reference within LIP family. |
| lip_monogap_electrode_rate_scan | 8 | 0 | 8 | 2 m square 3D copper/paint/silver patterns at cosmic and 50 kHz/cm². Keep high-cost research, no production readiness by definition alone. |
| lip_monogap_rpc_2d_electrode_comparison | 8 | 8 | 0 | 2D feed slice 0.3 mm gap and 0.6 mm glass, cosmic/high rate. Keep distinct geometry and dimension; review common inputs with 2 m family. |
| lip_monogap_rpc_2d_electrode_comparison_2m | 8 | 8 | 0 | 2 m 2D two-rate comparison. Review as subset of seven-rate campaign only after resolved setup/output equivalence. |
| lip_monogap_rpc_2d_electrode_rate_scan_2m | 28 | 28 | 0 | Seven-rate 2D 2 m scan. Candidate primary LIP rate study, review overlapping point identities/outputs and closure range. |
| lip_monogap_rpc_2d_hades_70 | 9 | 9 | 0 | 70 Hz/cm² dedicated equilibrium, three sheet resistivities. Keep application-specific distinct operating point. |
| lip_monogap_rpc_2d_paint_resistivity_extension_2m | 42 | 42 | 0 | Two sheet resistivities and seven rates for three patterns, existing 5 MΩ/square baseline. Keep extension, explicitly connect baseline and verify shared geometry. Directory and analysis hook retain the historical scan_2m name; executable ID is extension_2m. |

## Declared closure support warnings (RPC-042)

Both Abbrescia models extend the 0.25 mm anchor to 2 mm. Carboni uses 2 mm and miniTRASGO uses 1 mm outside the Lippmann–Riegler qEg LUT gap support [0.1, 0.3] mm with clamp policy. These are explicit model assumptions, not planner errors; no retuning or silent changes. Active finite-feed full-cycle operation is experimental per the readiness scope decision. Catalog IDs and physical configurations are unchanged.

## Reviewed family organization (RPC-043)

- LIP: retain seven proposals (107 points). The 2 m 2D baseline is the seven-rate 5 MΩ/square scan, with 0.3 mm gap, 0.6 mm glass, 3 kV/gap, 1.3e12 ohm cm glass and LUT closure. The two-rate comparison matches eight resolved configurations and numerical policies at cosmic/50 kHz/cm², but has 20 s instead of 300 s horizon, no history/snapshots and separate analyzer; retain short protocol. The 1/100 MΩ/square extension deliberately adds 42 points; HADES-70 has distinct flux/equilibrium protocol; 3D passive and two-rate campaigns remain dimension/protocol specific. Link families, not merge run identities.
- Passive/domain: three corresponding 2D central slices at y-depth 4/12/24 mm, same operations, active numerical and recording/stop policy, different unused temporal3d block and legacy spacer_width normalized by 2D disk slice backend. Different proposal IDs/analysis; no simulated equivalence claimed. Separate 14 mm cut. True 3D matches have different temporal3d mesh and resolved geometry.spacer_width_mm 0 vs 2 despite identical geometry3d disk diameter/centers. Source inspection: backend_3d builds 2D WORLD setup then 3D model; rpc_world skips zero-width projected regions, spatial_model_3d_geometry uses explicit 3D diameter/centers. Whether final 3D material maps/regions match is unresolved; inspect actual geometry-only construction before changing defaults, no inference from diameter alone.
- Active disk: base direct and restricted DOMAIN central 2D points share nominal physics and numerical controls but different DOMAIN; preserve distinct. Abrupt finite-feed full-cycle failure documented; RPC-044 first smooth HV decrement passed impulse certification but following implicit relaxation failed; RPC-045 coordinate transfer and one implicit step succeeded; RPC-046 reference correction passed first ramp event and six adaptive steps, but second event failed charge certificate. Finite-feed full-cycle remains experimental; no defaults changed.
- Exact resolved family evidence in [RPC-043](../audit/RPC-043.md); no proposal deletion or numerical equivalence claim. Remaining proposal families still need controlled scientific-question/assumption/output review.

## Required cleanup contract per family

1. Read actual resolved physical/computational setups and inheritance, not just filenames/descriptions. Identify scientific question, independent variables, controlled variables, matched controls, outputs and interpretation/acceptance criterion. Identify all closure support and geometry/dimensional assumptions.
2. Check point IDs, dimensions, sweep multiplicity (including coupled axes), redundant/overlapping configurations, actual events and stopping criteria, requested outputs, analysis script existence and compatibility. Use native plan-only for each proposal; do not run whole grids.
3. Classify actual evidence: planned, executed, numerically verified, experimentally validated, or known limitation. Prefer small documented reference examples. Never infer status from a pretty plot or historical file presence.
4. Consolidate common documentation and genuinely identical shared defaults first. Before changing inheritance, compare fully resolved configs, coordinates, schedules, stop, recording and numerical policies for every affected point. Keep identifiers stable; intentional semantic changes require explicit review and approval. Do not delete apparently redundant proposals until evidence and result compatibility are understood.
5. Update family descriptions/README and link specific analyses. If proposal has no specific analysis, say common analysis only; do not invent an analyzer. Keep diagnostics/benchmarks separate from detector research.

Suggested order: validation/reference (Abbrescia, Carboni, Lippmann single gap), passive/active finite feed and mesh/DOMAIN/microgap, Lippmann multigap/spacer family, LIP family, remaining detector applications. This register is maintained as release evidence changes; it is not a loader registry or permission to launch unbounded sweeps.

## Representative validation selection (RPC-051)

The 3D microgap mesh benchmark is a five-mesh comparative campaign, not five independent reference solutions. Select only `middle_3d` for the bounded passive R4 verification (10 s, constant 3 kV, zero flux, central line segment). Its full campaign analyzer requires the thinnest reference, coarse map and several large meshes for a runtime fit; it is not appropriate for a one-point selection. Common derived products remain applicable to the selected completed point. This does not replace the original campaign or change its axes. No physical or numerical settings modified. The 2D and 3D benchmark DOMAINs/horizons differ; no matched mesh comparison or convergence claim is made.
