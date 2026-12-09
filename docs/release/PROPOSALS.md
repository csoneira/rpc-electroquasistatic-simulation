# Proposal register

Initial classification from all 29 actual proposal.json definitions at 07b58f52afaebd3fd9f367067cb5b2296f5a0518. This is a scientific organization and proposed disposition, not a second executable registration index. The runner continues to discover proposal.json files. All IDs, configurations, result identities and historical data are retained. The plan-only census in RPC-042 will verify actual expanded counts, setup inheritance, dimension availability and warnings; no completion or validity is inferred merely from a definition. "Keep" means retain the scientific purpose, not certified production operation.

| Proposal ID | Scientific purpose and proposed disposition |
| --- | --- |
| abbrescia_alice_direct_electrode | Literature comparison; two coupled measured operating points. Keep as reference validation, RPC-028 evidence; calibration versus held-out, ideal full-face electrodes and diagnostic switching disclosed. |
| abbrescia_alice | Literature-related finite-feed reference; voltage × rate axes, 2D/3D. Keep distinct from ideal direct proposal; native finite feed unresolved; classify comparison assumptions, do not claim matched Cartesian points all measured. |
| carboni_high_rate | Literature comparison across 10/10.8 kV and five rates; idealized feed/spacers. Keep as separate validation candidate, inspect measured support and manual CI evidence before claiming validation. |
| santonico_cardarelli_1981 | Historical Bakelite RPC application, voltage/rate scan; research reconstruction unless independent comparison established. |
| passive_hv_turn_on | Passive direct/finite-feed line/disk setups, dimensions and DOMAIN depths. Keep reference baseline, clarify which comparison changes physical geometry versus DOMAIN. |
| active_rate_hv_turn_on | Direct vs external-feed spacer active operation, Lippmann–Riegler closure. Keep related to passive family; distinguish physical configuration from numerical tests. |
| disk_spacer_active_solver_assessment | Active compact finite-feed 2D/3D direct and GMRES variants. Keep computational benchmark, seeded 2D evidence RPC-037–041; native ordinary failure, full split startup and 3D unverified. Clarify duplicate central-slice abstract. |
| disk_spacer_mesh_scaling | Passive 2D/3D mesh scaling. Keep benchmark, no broad sweep required for release. |
| domain_size_3x3_disk_hv_feed | DOMAIN y-depth scan central cut versus full 3D. Keep numerical sensitivity, distinguish true 3D depth effects from repeated 2D cuts and compare passive_hv_turn_on overlap. |
| glass_resistivity_transients | Physical rho, voltage, rate scan. Keep research, not numerical verification. |
| microgap_field_redistribution | Lower-contact filament clearance scan and local 25 µm reference. Keep physical investigation; bounded 2D evidence RPC-026/029/030/032/033, not universal 3D/pitch convergence. |
| microgap_mesh_adaptation | Fixed geometry thin/middle/thick versus adapted mesh. Keep numerical benchmark; coarsening explicitly disabled, review controls and comparability. |
| microgap_potential_mesh_benchmark | Five passive 2D meshes, initial HV held on. Keep baseline numerical comparison; inspect overlap with adaptation without merging different protocols. |
| microgap_potential_mesh_benchmark_3d | Five 3D meshes, limited central line segment and assumed y-uniformity. Keep separate dimension-specific benchmark; candidate small representative 3D test, not line-end physics. |
| lippmann_riegler | Planar vs spacer bars, zero vs empirical charge, seven rates. Keep controlled closure/geometry comparison; document LUT support, no experimental comparison inferred. |
| lippmann_riegler_single_gap_turn_on | Spacer-free 0.3 mm LUT-native one-gap 2D full switching case. Keep compact reference candidate for canonical workflow/temporal checks. |
| lippmann_riegler_multigap_equilibrium | Three-gap vs DFH-inspired five-gap, matched no-flux controls; not gap-count-only comparison. Keep research, document different detector inputs and stabilization criterion. |
| lippmann_riegler_two_gap_staggered | Matched aligned/staggered and zero-flux controls, high rates. Keep physical comparison, review LUT support. |
| lippmann_riegler_two_gap_hv_scan | Same family, voltage and rate scan incl cosmic. Keep research extension, clarify overlap and controls. |
| dfh_aligned_staggered | Five-gap half-stack with representative assumed layouts and noncalibrated gas closure. Keep explicitly exploratory, not literal chamber reconstruction. |
| marq_tof_tracker | Five-gap planar vs representative fishing lines, voltage/rate axes. Keep detector application, not validation absent measurements. |
| minitrasgo | Two-gap 300 mm square, staggered vs aligned lines and rate/voltage. Keep application, preserve 2D/3D distinction. |
| lip_monogap_rpc | 30 cm square wire-fed passive electrode pattern comparison. Keep passive reference within LIP family. |
| lip_monogap_electrode_rate_scan | 2 m square 3D copper/paint/silver patterns at cosmic and 50 kHz/cm². Keep high-cost research, no production readiness by definition alone. |
| lip_monogap_rpc_2d_electrode_comparison | 2D feed slice 0.3 mm gap and 0.6 mm glass, cosmic/high rate. Keep distinct geometry and dimension; review common inputs with 2 m family. |
| lip_monogap_rpc_2d_electrode_comparison_2m | 2 m 2D two-rate comparison. Review as subset of seven-rate campaign only after resolved setup/output equivalence. |
| lip_monogap_rpc_2d_electrode_rate_scan_2m | Seven-rate 2D 2 m scan. Candidate primary LIP rate study, review overlapping point identities/outputs and closure range. |
| lip_monogap_rpc_2d_hades_70 | 70 Hz/cm² dedicated equilibrium, three sheet resistivities. Keep application-specific distinct operating point. |
| lip_monogap_rpc_2d_paint_resistivity_scan_2m | Two sheet resistivities and seven rates for three patterns, existing 5 MΩ/square baseline. Keep extension, explicitly connect baseline and verify shared geometry. |

## Required cleanup contract per family

1. Read actual resolved physical/computational setups and inheritance, not just filenames/descriptions. Identify scientific question, independent variables, controlled variables, matched controls, outputs and interpretation/acceptance criterion. Identify all closure support and geometry/dimensional assumptions.
2. Check point IDs, dimensions, sweep multiplicity (including coupled axes), redundant/overlapping configurations, actual events and stopping criteria, requested outputs, analysis script existence and compatibility. Use native plan-only for each proposal; do not run whole grids.
3. Classify actual evidence: planned, executed, numerically verified, experimentally validated, or known limitation. Prefer small documented reference examples. Never infer status from a pretty plot or historical file presence.
4. Consolidate common documentation and genuinely identical shared defaults first. Before changing inheritance, compare fully resolved configs, coordinates, schedules, stop, recording and numerical policies for every affected point. Keep identifiers stable; intentional semantic changes require explicit review and approval. Do not delete apparently redundant proposals until evidence and result compatibility are understood.
5. Update family descriptions/README and link specific analyses. If proposal has no specific analysis, say common analysis only; do not invent an analyzer. Keep diagnostics/benchmarks separate from detector research.

Suggested order: validation/reference (Abbrescia, Carboni, Lippmann single gap), passive/active finite feed and mesh/DOMAIN/microgap, Lippmann multigap/spacer family, LIP family, remaining detector applications. This register is maintained as release evidence changes; it is not a loader registry or permission to launch unbounded sweeps.
