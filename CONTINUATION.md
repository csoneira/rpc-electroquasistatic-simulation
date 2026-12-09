# RPC EQS audit continuation

## Checkpoint: RPC-041, 2026-12-09
- Repository: csoneira/rpc-electroquasistatic-simulation; branch: audit/rpc-eqs-scientific; draft PR #34 targeting main; no merge authorized.
- Initial main checkpoint: c91398a3f3bf2dc5fe909997a5750cc9742ee7a4.
- RPC-001 through RPC-040 reviewed; matched passive spacer comparison and diagnostic reconciliation complete. Permanent authorized direct-electrode proposal validated natively at both matched rates. Both matched Abbrescia direct-electrode full cycles completed; bounded direct-electrode validation closed. RPC-026 completed one native passive fishing-line microgap point; see [docs/audit/RPC-026.md](docs/audit/RPC-026.md). Native finite copper feed remains unresolved.
- Latest substantive solver/analysis checkpoint: 45e295b26f6ad70125e7e554747aeac5635e1bcf (463 tests pass). RPC-023 test-only checkpoint 1e2da61d62b84bba90cb20aa070210685cbfb8c8; CI pull_request 47845904598: completed/success; push 47845883971: completed/success.
- RPC-027 was blocked by inherited equilibrium policies; RPC-028 explicitly disables both criteria in the separately authorized direct proposal. RPC-028 compile, focused tests and native two-point execution completed; see [docs/audit/RPC-028.md](docs/audit/RPC-028.md).
- RPC-029 refinement and RPC-030 lateral-domain sensitivity reviewed; RPC-031 stopped at geometry representation; RPC-032 completed a passive disk run; RPC-033 reconciled its field windows. RPC-034 blocked at runner stop-policy preflight. RPC-035 focused CLI tests and plan-only checks passed, but the native active point failed in Newton before point persistence; see [docs/audit/RPC-035.md](docs/audit/RPC-035.md). RPC-036 reproduced that failure and captured the failed iterate; see [docs/audit/RPC-036.md](docs/audit/RPC-036.md). RPC-037 reached the active state with a bounded seed and certified one existing split step; see [docs/audit/RPC-037.md](docs/audit/RPC-037.md). RPC-038 completed one seeded adaptive split segment from physical 100 to 101 s; see [docs/audit/RPC-038.md](docs/audit/RPC-038.md). Starting-checkpoint CI 48049892461/48049902910 passed; evidence CI 48052458846/48052471127 passed (471 tests, 4 expected warnings); RPC-036 starting-head CI 48053597431/48053605369 and evidence CI 48056453095/48056463048 passed; RPC-037 starting-head CI 48066852502/48066862010 and evidence CI 48074840800/48074854839 passed; RPC-038 starting-head CI 48097607918/48097624505 and evidence CI 48103849572/48103869819 passed. RPC-039 blocked by absent temporary seed; source CI 48109321274/48109334920 and evidence CI 48259312126/48259324465 passed. RPC-040 regenerated the seed and completed physical 100..500 s with 63 accepted active supersteps; starting CI 48262052526/48262065653 and evidence CI 48263997356/48264008746 passed. Next responsible agent: local Codex (RPC-041 plateau and flux-off recovery to 9999 s).
- User direction: restore physical operation, use seeded and gradual protocols, preserve simplicity and existing validated results. AGENTS.md controls. User explicitly approved separate permanent Abbrescia direct-electrode proposal in PR #34 comment 7487572964; no native-feed changes or other production proposal changes authorized.
- Remote HEAD is authoritative. After RPC-041 EXECUTED/BLOCKED return ownership to ChatGPT. No merge to main is authorized.

## RPC-001 implemented correction
The production implementation already separates stage0 WORLD setup, step1 deposition, step2 EQS, step3 electromechanics, backends, storage and mrpc_analysis. Preserve this architecture. The prior baseline supports ordinary and split voltage states, explicit split Newton linear controls, and rejects stale rounded split diagnostics. Do not treat historical model descriptions as current specifications.

In ordinary-state displacement diagnostics, (V_i_new - V_j_new) - (V_i_old - V_j_old) can lose a small nodal temporal change when edge drops are large. Compute delta V at each node in extended precision first, then form edge differences. This preserves representable increments without changing the continuous model or discretization. Applied to TerminalReactionOperator._edge_sum (and therefore accepted terminal charge), backward_euler_reaction and the independent direct_boundary_flux_reaction. Split-state path remains unchanged; no claim that lost input precision can be recovered. The solver state, physical parameters, closure and mesh are unchanged. Persisted historical diagnostics are not rewritten; decide any migration only after checking provenance and consumers.

New regression: software/tests/test_displacement_current_precision.py. Synthetic vacuum capacitor graph with two columns, three rows, fixed terminal levels 0/9000 V, signed interior increments +/-1e-18 V, dt=1e-12 s. Both terminal charges are -EPS0*increment, both currents -EPS0*increment/dt, nodal displacement currents sum to zero. This imposed trajectory tests the diagnostic operator, not an EQS solution or experimental detector. Relative tolerance 1e-14 and no absolute floor.

## RPC-001 verified evidence
- Baseline main push Actions: runs 47282735688 and 47282010944 completed successfully.
- Independent NumPy arithmetic reproduction (not a full repository run): 9000 V, 1e-18 V nodal increment, C=1e-12 F and dt=1e-9 s; old edge-drop subtraction gave 0 V, corrected -1e-18 V, current -1e-21 A.
- Code/test checkpoint 48c71fb: push run 47781666601 and PR run 47781701925 completed successfully. PR job 146501968465 installed editable package and executed python -m pytest -q software/tests: **324 passed, 1 warning in 18.38 s**. Warning: test_alice_250um_empirical_uses_shared_field_endpoint_rules requests a field above 112 kV/cm, closure uses endpoint extension. Not a new failure; review policy separately.
- Local RPC-001 validation on audit HEAD a5fc16b46596c9d2555d39f3adb5efae5a5ffb3d: existing repository .venv (Python 3.10.12; NumPy 2.2.6, SciPy 1.15.3, pandas 2.3.3, matplotlib 3.10.9, imageio 2.38.0, pytest 9.1.1); longdouble float128 precision 18 decimal digits. py_compile passed; test_displacement_current_precision.py: 2 passed in 0.72 s; test_split_eqs.py: 34 passed in 4.27 s. Full details in docs/audit/RPC-001.md. No source/config/data changes; no production simulation or experimental validation. No new full production simulation or experimental validation claimed. Documentation-only HEAD 6785cb8: PR run 47782118843 and push run 47782108795 completed successfully (verified remotely before this retry). Retry documentation commit a5fc16b: push 47787421526 and PR 47787430997 succeeded. Evidence commit 95d0424: push 47789658739 and PR 47789668673 succeeded. ChatGPT reviewed the actual evidence and commit diff; only authorized documentation changed.

## RPC-002: independent split boundary-flux verification
The 2D direct_boundary_flux_reaction diagnostic previously passed SplitVoltageState to potential_grid (np.asarray(state).reshape), which does not support this representation. Using rounded potentials as a workaround loses small conductive and capacitive currents and can change the deposition law near zero field. This is a diagnostic capability defect, not evidence that the underlying split integrator is incorrect.

Changed software/src/mrpc_analysis/shared/electrode_currents.py: evaluate the reference and correction grids separately; form temporal differences of each component before spatial differences; calculate signed effective gap fields from separate interface drops; call the existing deposition_from_gap_fields API. Rebuild C/G boundary-edge weights independently from material arrays as before. Reject mixed representations and invalid nodal vectors. Ordinary-state conductive differences now also use longdouble arithmetic; no new model parameters or evolution equations. Scope remains fully biased outer rows of a 2D rectangular mesh, not arbitrary 3D or external-feed terminals. The independent check shares the physical deposition law but not graph coefficient assembly.

New software/tests/test_split_boundary_flux.py: two signed imposed trajectories with +/-1e-18 V interior corrections hidden by 9000 V rounded potentials. With unit dimensions, upper conductivity 2 S/m and synthetic linear total deposition coefficient 3 A/(V/m), dt=1e-12 s, analytical lower reaction is -EPS0*increment/dt and upper reaction is lower reaction - (2+3)*increment in A. Test relative tolerance 1e-14 without absolute floor, source neutrality/global residual and mixed-state rejection. Two additional production 2D planar cases (active and passive) compare independent material-flux and assembled reactions for a single split backward-Euler step, relative tolerance 1e-12 plus a roundoff floor proportional to the larger terminal reaction. Imposed trajectories are diagnostic tests, not solved detector histories.

Remote source commit diff and HEAD verified. Source-checkpoint CI observed at handover: pull_request 47790316448: completed/success; push 47790301615: completed/success. No direct local Python compilation or repository tests by ChatGPT; private repository file operations were performed through GitHub integration, not a local clone. No claim of production simulation or experimental validation.

RPC-002 full source-checkpoint CI job 146530649669: 328 passed, 1 warning in 17.46 s. Local evidence commit 2c2fa8fce6e093ac57fb804170aa3926aa7d57f6 contains only CONTINUATION.md and docs/audit/RPC-002.md; reviewed. Local .venv Python 3.10.12 compilation passed, precision regressions 6 passed in 1.20 s, planar EQS verification 8 passed in 1.90 s, clean tracked tree before evidence. Evidence HEAD push 47791037848 and PR 47791048898 completed successfully. No new production or experimental validation.

## RPC-003: split adaptive field excursion precision
Inspection of simulation.py established that step-doubling error already differences correction vectors, whereas the signed hard limiter and all-gap magnitude metric subtract individually rounded field values. The latter controls timestep growth and recorded max_gap_field_change_fraction, not the current-balance equilibrium criterion. For fixed-reference split states, compute signed gap drop change from temporal increments of corrections, then spatial differences. For any real signed fields a,b, abs(abs(b)-abs(a)) = min(abs(b-a),abs(b+a)); compute the sum from separate reference/correction spatial drops and the difference from temporal increments. Divide by gap*E0. Keep the signed maximum over active gas patches, magnitude maximum over all patches (including blocked ones) as before. Validate identical references; a reference jump is not an implicit step. No changes to the ordinary-state path, discrete evolution, step-doubling tolerance, event diagnostics, production configs, or stored historical artifacts. Extra array work has not been profiled. Extremely ill-conditioned cancellation between reference and correction components remains a limitation; do not claim exact arithmetic.

Changed software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/simulation.py: independently testable helper _split_gap_field_excursions, wired into signed limiter, growth and accepted-step history. New software/tests/test_split_adaptive_field_excursions.py: six cases: +/-9000 V reference with 1e-18 V correction; active/blocked mask and polarity reversal (signed excursion 0.4, magnitude 0 for +2 to -2 at E0=10, unit gap); 2D/3D planar controller injection of synthetic binary-exact correction rate 2^-50 V/s, dt=2^-10 s, nominal gap voltage 6000 V, normalized full excursion approximately 1.45e-22, hard limit 75% of full excursion. Expect first rejection then two accepted half steps, zero step-doubling error, recorded magnitude half excursion each. Synthetic advance isolates controller behavior and is not a physical PDE trajectory. Relative tolerance 1e-14 without absolute floor for tiny nonzero excursions.

Source diff and remote HEAD verified. Source-checkpoint CI verified directly by ChatGPT on 2026-12-07 for exact SHA 787279b51c7da02f453e8646683512574e4ece6b: pull_request 47791640339: completed/success; push 47791631423: completed/success. Push job 146535025948 executed python -m pytest -q software/tests: 334 passed, 1 warning in 18.92 s. Documentation checkpoint 1b906ec also passed push 47791820745 and PR 47791834848. The previously recorded pending PR status is superseded; RPC-003 is cleared for local execution. No direct local Python compilation or repository tests by ChatGPT; GitHub integration used for source changes. No production simulation or experimental validation.

RPC-003 local evidence commit 38becee77a943c6286c59f3daf5698f09964465a reviewed by ChatGPT: only CONTINUATION.md and docs/audit/RPC-003.md changed. Existing .venv Python 3.10.12 compilation exit 0; six new cases passed in 1.11 s; adaptive-time and split EQS tests 41 passed in 6.25 s; no warnings or tracked changes. Evidence HEAD push 47793106302 and PR 47793115363 succeeded. No production simulation. RPC-003 closed.

## RPC-004: zero-field Jacobian and spacer derivative assembly
For I(E)=lambda q(abs(E)/E0) k_sign, when q(0)=0 and q has a right derivative, common signed derivative exists if k_minus=-k_plus (or zero slope). Built-in zero-width Gaussian and MC previously returned zero Jacobian at zero field although their physical operator equals local transport. Equal-width deterministic Gaussian also has antisymmetric transport under polarity reversal (spacer-intercepted species cancel on the same physical receiver). Equal nonzero MC widths do not guarantee this because of independent species seeds. In deposition_models.py encode common derivative in D with positive orientation at zero; deposition_jacobian.py applies the corresponding chain factor without a backend-name gate, and deposition_contracts.py documents the zero column convention for nonsmooth cases. Preserve physical current and physical field_sign at zero. Unequal transport and discontinuous q(0)>0 retain zero numerical linearization, not a differentiability claim. No closure parameter changes. Seven new signed one-sided finite-difference tests in test_deposition_zero_field_jacobian.py cover local, Gaussian and MC zero width, equal Gaussian nonzero width, unequal Gaussian/MC and nonzero q(0), blocked sources and gauge/charge invariants. First source commit c5ef53c478e0e7ceb8f58709656ad9632d1c01fc: push 47794580662 and PR 47794590543 succeeded; push job 146545016730: 341 passed, 1 warning in 26.97 s.

The production 2D spacer receiver assembly additionally reconstructed D by scaling K by dq/q, explicitly raising when q=0 and dq!=0, even when a valid common derivative exists or a zero linearization is intended. At a nonzero-field zero-charge tabulated knot, the selected right slope can also be nonzero. Built-in backend now retains its physical derivative kernel when there are unassembled receivers; spacer_idep.py validates its receiver layout and applies the same patch mapping and flux weighting as the physical K, independently of q. The optional derivative_kernel field is internal in-memory data, not a new physical deposition source or persisted history. Existing external/legacy result providers without derivative rows retain prior fallback (including its explicit failure at q=0,dq!=0). Six new test_spacer_zero_charge_derivative.py cases cover disk/fishing-line zero field with symmetric/asymmetric spread, and right derivative at nonzero-field zero-charge knot with nonzero spacer contribution and neutral assembled derivative. No new transport physics or new mesh state. Computational overhead not profiled; nonsmooth branch Newton convergence and empirical closure validity remain open.

Latest source commit eb729d961d7c8d9b4b113492f761f4aa22c6bdec: remote diff verified. Source-checkpoint CI observed at handover: pull_request 47794966582: completed/success; push 47794955035: completed/success. Full-suite job 146546305229: 347 passed, 1 warning in 27.20s. No direct local Python compilation or full repository execution by ChatGPT. No production simulation or experimental validation.

RPC-004 local evidence commit 24715a32062fe486017a2dcd13cf0b6e8aa074ef reviewed: only authorized docs changed. Python 3.10.12 existing .venv, compilation passed, new tests 13 passed in 2.67 s, existing tests 50 passed in 24.50 s; no local warnings, clean worktree before evidence. Evidence HEAD push 47795578198 and PR 47795593546 succeeded. RPC-004 closed.

## RPC-005: first-hit transport and bounded conditional Monte Carlo sampling
In deposition_geometry.py the previous Gaussian/MC destination dispatch tested whether the endpoint was inside a spacer before checking earlier intersections. With multiple separated spacers and respect_blocked_segments enabled this could assign a trajectory to a farther spacer behind its first intercepted surface. Common _transport_receiver_row now checks the first intersection before endpoint fallback, in both directions. When respect_blocked_segments is false, endpoint-only behavior is retained. Physical species charges, source areas, and Gaussian weighting are unchanged; receiver allocation can change intentionally in multiple-spacer geometries. MC nearest-detector selection now uses the current gap index, not always gap zero.

MC used two unbounded rejection loops, for truncated normal displacements and detector-span conditioning. A detector with only one positive-area receiver coordinate has zero continuous acceptance measure; very narrow support yields arbitrarily slow rejection. For a single coordinate all endpoints are mapped locally. For positive-width support, intersect the displacement truncation interval with the detector span. If both bounds lie within one sigma of zero, sample the same conditional Gaussian using a uniform proposal and acceptance exp(-dx^2/(2*sigma^2)), bounded below by exp(-1/2). Degenerate representable displacement support returns its single value. For ordinary wider support retain the original seeded normal rejection draws. Both rejection paths now have a finite batch budget (128 per loop) and raise DepositionError rather than hang if exhausted. Narrow-support seeded realizations may change intentionally even though the conditional law is unchanged. Gaussian and MC still use distinct discretization rules; no claim that their discrete weights are identical. Performance improvement has not been measured on production configurations. No mesh/closure/solver equation or production config changes.

New test_transport_interception_and_sampling.py: eight cases (four first-hit left/right Gaussian/MC, single-receiver MC, two narrow-support cases, analytic conditional second-moment test). Tests assert charge conservation, zero allocation to the farther spacer when first-hit enabled, unchanged endpoint-only option, deterministic repeated samples, singleton current magnitude, near-uniform narrow interval occupancy, and bounded support plus expected second moment for N(0,1) conditioned to [-1,1]. Statistical tolerances fixed in source, not a production experimental calibration.

Source-checkpoint CI observed at handover: pull_request 47796085404: in_progress; push 47796070558: completed/success. Full-suite job 146550007640: 355 passed, 1 warning in 15.94s. No direct local Python compilation or full repository execution by ChatGPT. No production simulation or experimental validation.

RPC-005 local evidence commit 038404e14a190caca3c58522513650124ff8ac20 reviewed: only authorized docs changed. Python 3.10.12 existing .venv, compilation passed, eight new tests passed in 1.09 s, 29 existing tests passed in 22.48 s; no warnings or timeouts, clean worktree before evidence. Source PR 47796085404 and push 47796070558 both verified successful; full suite 355 passed, 1 warning. Evidence HEAD push 47796636726 and PR 47796649645 succeeded. RPC-005 closed.

## RPC-006: consistent Dirichlet enforcement and independent network energy verification
Production 2D and default interface-preserving 3D assembly sum adjacent transverse material sections in parallel onto an edge spanning a single mesh interval; series interfaces along edge direction are represented by distinct intervals. Do not replace transverse area-weighted arithmetic coefficients by harmonic averages. Legacy 3D nodal-smearing mode is unchanged. For mesh-aligned cell-constant coefficient m (epsilon or sigma), cell-local edge weight is m*cell_volume/(edge_length^2*2^(dimension-1)); in 2D include extrusion depth in cell volume. Sum weights for shared edges. Consequently V^T M V equals the sum of those weights times squared potential differences (twice electrostatic stored energy for M=C, Joule power for M=G). Added independent cellwise sum and reciprocity, row-nullspace and nonpositive off-diagonal checks for nonuniform heterogeneous 2D and fully heterogeneous 3D meshes, including zero conductivity. This is discrete operator verification, not a proof of accuracy for unresolved curved or nonconforming material interfaces.

Found and corrected inconsistent boundary enforcement. 2D _setup_fixed used np.isclose with default relative tolerance 1e-5, so a 9000 V prescription and a conflicting 9000.01 V prescription on one node could silently overwrite each other. Set rtol=0 with existing absolute tolerance 1e-12 V for surfaces and points, consistent with 3D. 3D _setup_fixed_values selected nearest x/z plane without checking distance and silently accepted surfaces with empty spans or empty detector-y intersection when other terminals were present. Reject missing normal planes beyond 1e-10 m and surfaces containing no mesh nodes, consistent with 2D surface enforcement. Preserve existing span tolerance 1e-12 m, y footprint convention, point matching, terminal IDs and valid boundary values. No assembly coefficient changes, physics parameter changes or new mesh constraints for valid cases. Previously accepted invalid geometry may now fail explicitly. A surface clipped to a domain outside the detector y footprint needs an explicit representation/policy rather than silent omission; current tests use synthetic malformed setups.

Modified spatial_model_2d_network.py, spatial_model_3d_network.py; new test_eqs_network_contracts.py contains twelve cases: four surface/point voltage-conflict tests across dimensions, six missing-plane/empty-span/empty-y tests for both surface orientations, and two independent cell-energy/Laplacian tests. No production simulation, no profiling or experimental validation. Source diff and HEAD verified. Source-checkpoint CI observed at handover: pull_request 47797138642: completed/success; push 47797125980: in_progress. Full-suite job 146553621613: 367 passed, 1 warning in 14.51s. No direct local Python compilation or full repository execution by ChatGPT.

RPC-006 local evidence commit 9dde4a53d6c29278d679a6ea2d4143449cf7f3c8 reviewed: only authorized docs changed. Python 3.10.12 existing .venv, compilation passed, twelve new tests passed in 0.59 s, 34 existing tests passed in 3.34 s; no warnings or timeouts, clean worktree before evidence. Source PR 47797138642 and push 47797125980 both successful; full suite 367 passed, 1 warning. Evidence HEAD push 47798380197 and PR 47798393120 succeeded. RPC-006 closed.

## RPC-007: floating-component charge constraints and split event field precision
For a conductively floating component S with structurally zero net deposition, integrating the nodal EQS balance gives conservation of Q_S = sum_{i in S,j outside S} C_ij^edge (V_i-V_j). Internal capacitive edges cancel exactly. Prior code formed membership.T @ Cff, after large internal edge weights had already been accumulated into the diagonal; a weak crossing capacitance could disappear from that diagonal and hence the computed total charge row. Example: C_internal=1e6 F with two external capacitors 2e-12 and 3e-12 F; both boundary diagonal increments round away. These are deliberately extreme graph benchmarks, not physical RPC capacitances. eqs_solver.py now builds the free-voltage coefficients from full C crossing edges, excluding internal edges symbolically. A crossing between two constrained components contributes with opposite signs in the respective physical charge rows. Fixed-voltage contributions cancel between stationary states with unchanged boundary voltages. Row normalization and selection of structurally source-neutral components remain unchanged. Reduced-only external model providers lacking C keep previous row-sum fallback, which cannot recover missing diagonal precision. This is not a general cure for ill-conditioned Cff/Gff, collective charge invariants involving combinations of individually source-active components, or nonsmooth stationary branches.

simulation.py: extend the existing split field-excursion kernel with an explicit reference-changing option used only for operation events; default still rejects reference changes during implicit steps. Compute reference and correction temporal differences separately before spatial edge drops, retaining magnitude identity min(abs(Enew-Eold),abs(Enew+Eold)). Record precision-preserving all-gap magnitude excursion in scheduled events at both dispatch sites and automatic equilibrium HV-off. No change to the capacitive jump solver, operation timing, impulse charge integration, ordinary-state fields, or storage format. The existing TwoSum update and terminal impulse evaluation were inspected, not claimed to be newly corrected. Split history stability and a high-contrast free-charge certificate for HV jumps remain open.

New test_floating_charge_and_hv_precision.py: six cases (two internal capacitance scales with analytic stationary floating voltage 6 V and 10e-12 C conserved charge, coupled floating components with reciprocal charge rows, two signed common-mode reference changes with tiny 1e-18 V field-producing correction, and reference-changing polarity reversal). New event precision tests exercise the helper, not a full synthetic event driver; existing production split jump, adaptive and restart tests cover the wired path. Source diff and HEAD verified. Source-checkpoint CI observed at handover: pull_request 47799692341: completed/success; push 47799684030: completed/success. Full-suite job 146562263443: 373 passed, 1 warning in 22.42s. No direct local Python compilation or full repository execution by ChatGPT. No production simulation, experimental validation or performance claim.

RPC-007 local evidence commit 0db06f11f9a6c3c59cb3e3b29117084ff8139036 reviewed: only authorized docs changed. Python 3.10.12 existing .venv, compilation passed, six new tests passed in 0.55 s, 62 existing tests passed in 6.64 s; no warnings or timeouts, clean worktree before evidence. Source PR 47799692341 and push 47799684030 both successful; full suite 373 passed, 1 warning. Evidence HEAD push 47800382800 and PR 47800392967 succeeded. RPC-007 closed.

## RPC-008: collective floating charge for exact pairwise deposition exchange
Previous _floating_charge_constraints classified components receiving any structurally nonzero net source as unconstrained. This misses conserved total charge across a set of floating conductive components exchanging equal/opposite deposited charge. Let P be conductive membership and B=P.T K be projected receiver-area-weighted deposition columns; a conserved combination must satisfy a.T B=0 for all structural polarities. Implement the safe pairwise case: exactly two nonzero projected coefficients of opposite equal magnitude define an undirected connection between conductive components. Union all such pairs from both structural polarities; a group with a conductively anchored member or with any member touched by another nonzero (non-pair) column is not certified. Zero projected columns do not alter classification. No tolerance-based zeroing of a weak external source. This conservative graph construction is not a full weighted left-nullspace analysis for arbitrary nonlocal transport; it may miss genuine additional invariants and exact floating-point comparison is only a certificate for the represented structural coefficients, not a proof of exact physical arithmetic. Uses RPC-007 crossing capacitance rows on the resulting groups. Keep individual local flat-branch Jacobian checks for members of collective groups, because one total charge constraint does not remove all relative modes. More general differential rank deficiency with nonzero projected rows remains open. Ordinary and split stationary solvers share the corrected constraints; time stepping, material properties and production configurations unchanged. Additional graph-building cost unprofiled.

Changed eqs_solver.py; new test_collective_floating_charge.py has eight cases: ordinary/split stationary exchange with analytic 6 V common potential and 10 pC conserved total (individual charges change); ordinary/split flat source branch rejection; four graph classifications (isolated exact pair, terminal exchange, unbalanced projection, conductive anchoring). Updated two existing parameterized cases in test_stationary_eqs_constraints.py: artificially isolate all free nodes while retaining actual 2D/3D local source geometry; require each active receiver to belong to a two-member collective constraint rather than an individual constraint, and retain independent singleton interior-gas constraint. The changed assertion reflects the corrected physical invariant rather than relaxed numerical acceptance. Source commit diff and remote HEAD verified. Source CI push 47800988068 and PR 47800999117 both completed/success; PR job 146566737020: 381 passed, 1 warning in 18.98 s. No direct local Python compilation or full repository execution by ChatGPT; no production simulation or experimental validation.

Read-only follow-up on split voltage-window certification: simulation.py records rounded V in memory or DiskPotentialHistory and uses it for three voltage-window policies; checkpoint version 2 retains only final split pair, not split history. A correct solution needs fixed-reference correction histories for the relevant post-operation window, sufficient metadata to distinguish epochs and explicit checkpoint/restart persistence. Do not silently substitute rounded history or disable existing policies. No storage change in RPC-008. Review checkpoint consumers and bounded-memory/disk behavior before implementing. Ideal HV jump charge certificate also remains pending.

RPC-008 local evidence commit ccee53a1ec418e6a52f4c78f7373e112419ee56f reviewed: only authorized docs changed. Python 3.10.12 existing .venv, compilation passed, eight new tests passed in 0.75 s, 60 existing tests passed in 8.21 s; no warnings or timeouts, clean worktree before evidence. Source PR 47800999117 and push 47800988068 both successful; full suite 381 passed, 1 warning. Evidence HEAD push 47801914695 and PR 47801927916 succeeded. RPC-008 closed.

## RPC-009: precision-preserving split voltage stability and restart
Three voltage-window policies previously used rounded recombined V history, losing sub-resolution changes preserved in the split solver. For a fixed-reference operation epoch the full per-node span equals the correction span exactly in real arithmetic. simulation.py now retains an independent correction buffer only when split mode and at least one of the three voltage-stability policies are active (EquilibriumStop voltage stability, equilibrium_hv_off, equilibrium_stop_after_hv_off). Each zero-duration record begins a new epoch, including initial state, scheduled HV/flux operations and automatic HV-off. Within an epoch the reference must remain identical. Compute differences from a correction anchor in longdouble before interpolating the observation-window boundary and taking min/max, preserving interior extrema. If a requested window begins before the epoch, return infinity (not stable). Ordinary potential stability and existing current-balance certificates unchanged. No new physical model or time-integration changes.

Keep rounded output history and existing final split pair unchanged. Only incomplete wall-clock results requiring stability save the correction epoch in history.npz member stability_correction_V and controller version 3 with stability_epoch_start_index. The existing final reference is the epoch reference; no duplicated reference history required. result_store.py reads controller versions 1/2/3 and reads the new member for 3; potential_history.py supports streaming a named NPY member to a temporary memmap. Driver checks the epoch index matches last zero-duration record, shape, dtype, finite values, fixed-node zero corrections, matching rounded rows and final correction. Legacy version 2 checkpoints cannot be accepted for split stability certification; no silent reconstruction from rounded data. Version 1 ordinary and version 2 split without stability remain supported. Existing payload checksums cover history.npz. No migration or modification of historical results. The correction buffer retains the entire current epoch, not just a rolling observation window; extra memory/disk cost is unprofiled (disk mode bounds array RAM). Completed runs do not persist this restart-only buffer; this is not a full historical split analysis format.

First source commit 3291ab6afb0647d3282fda4539b820aa8fc00f4e: modified simulation.py, shared/results.py, storage/result_store.py, storage/potential_history.py, added seven cases in test_split_stability_history.py. Source PR 47802518773 and push 47802510336 both successful; PR job 146571970397: 388 passed, 1 warning in 24.27 s. Second source/test commit d5763868a66ba23a61772a46717856118e85c786: expanded restart coverage to both flux-only and HV-changing events in memory/disk modes, added positive stable decisions for all three policies. Total twelve new cases: two ordinary equilibrium-policy sub-resolution tests (2D/3D split), two operation-policy sub-resolution tests, four persisted restart equivalence/legacy rejection tests, one interpolated-boundary/interior-extrema test, three stable-policy acceptance tests. Imposed binary-exact correction advancement is a synthetic controller test, not a physical PDE trajectory; existing physical EQS regressions retained. Final source checkpoint CI: pull_request 47802655831: completed/success; push 47802640210: completed/success. Full-suite job 146572441176: 393 passed, 1 warning in 28.37s. No direct local Python compilation or full repository execution by ChatGPT. No production simulation, experimental validation or performance claim.

RPC-009 local evidence commit c34b624545ae7383746c3e909ac3b165e518f43d reviewed: only authorized docs changed. Python 3.10.12 existing .venv, compilation passed, twelve new tests passed in 2.01 s, 57 existing tests passed in 8.01 s; no warnings or timeouts, clean worktree before evidence. Source PR 47802655831 and push 47802640210 both successful; full suite 393 passed, 1 warning. Evidence HEAD push 47803259052 and PR 47803271982 succeeded. RPC-009 closed.

## RPC-010: ideal HV-jump free-charge certificate and backend setpoint publication
Ideal HV step with finite conduction/deposition has zero free-node charge impulse. Existing Cff/Cfb algebraic solve verification can pass despite weak capacitances lost in assembled diagonal. Example three-node chain Cstrong=1e6 F, Cweak=1e-12 F, fixed increments 1/0 V, free increment 1 V: exact zero assembled residual after rounding, physical residual 1e-12 C. True split free increment has correction -Cweak/(Cstrong+Cweak), about -1e-18 V. These are deliberately extreme graph tests, not physical RPC parameter predictions.

New capacitive_jump.py::certify_capacitive_jump reconstructs free-node edge-charge sums from upper triangular off-diagonals of full C in longdouble. Temporal reference/correction differences remain separate until spatial edge drops. Require abs(residual_i) <= 1e-30 C + 1e-6 * sum_j abs(edge_charge_ij) at every free node (defaults chosen as explicit local numerical verification policy, not experimental tolerances). This certificate is independent of assembled diagonals but uses the same discrete C edges, not an independent spatial discretization. Both 2D and 3D apply_operations certify proposed increments; simulation.py independently certifies realized ordinary/split state transitions for changed prescribed voltages, regardless of optional terminal recording. Metrics emitted via existing operation timing callbacks. No finite-time current assigned to a zero-duration impulse. No repair, solver tolerance changes, added conductivity or new high-contrast jump solver: cases beyond representable accuracy now fail explicitly. Extreme example demonstrates a valid split increment but the backend still solves a single float64 jump; it is not claimed to solve such extreme networks. Local charge floor may obscure smaller absolute residuals; production-wide tolerance suitability and additional edge traversal overhead not profiled. Public backend call certifies proposed increment; driver also checks realized state. A driver-level certificate failure aborts execution, not a fully transactional rollback of the model, so do not continue a failed instance. No new initialization certificate, general high-contrast conditioning or experimental validation.

First source commit 7298dcfe8670b83d64e80bf299de9cd9276097b8: new eleven regression cases in test_capacitive_jump_certificate.py, extreme matrix vs edge check, planar capacitive division in both dimensions and direct/CG, corrupted realized driver state in both representations and dimensions, operation telemetry without terminal history. Source PR 47803791308 and push 47803775374 completed/success; PR job 146576331817: 404 passed, 1 warning in 23.68 s.

Second source commit dcf54bfa56eb606981f8f3ccd2adeabd4a5d92b0: both backend apply_operations previously published setpoints before validation. Compute proposed finite scaled setpoints, reject invalid voltage shape/values and nonfinite result, solve and certify before publication. 2D refresh irradiation profile through existing setter; 3D preserve existing scalar flux convention. Six added tests check unchanged previous voltage and flux on rejected backend jump, bad shape, and overflow in both dimensions. This protects setpoint publication on tested failures, not all mutable cache/telemetry state or arbitrary exceptions during flux-profile refresh. Total seventeen new tests. Source diff and HEAD verified. Final source checkpoint CI: pull_request 47804016369: completed/success; push 47804004895: completed/success. Full-suite job 146577116575: 410 passed, 1 warning in 19.55s. No direct local Python compilation or full repository execution by ChatGPT. No production simulation, experimental validation or measured performance improvement.

RPC-010 local evidence commit 41f2f9b972723e1f00445691fe0b21f93b378f57 reviewed: only authorized docs changed. Python 3.10.12 existing .venv, compilation passed, seventeen new tests passed in 1.60 s, 73 existing tests passed in 9.43 s; no warnings or timeouts, clean worktree before evidence. Source PR 47804016369 and push 47804004895 both successful; full suite 410 passed, 1 warning. Evidence HEAD push 47806127085 and PR 47806136977 succeeded. RPC-010 closed.

## RPC-011: split capacitive jump refinement
RPC-010 rejected high-contrast jumps whose assembled linear residual passed but whose physical edge-charge residual failed. RPC-011 uses the same full-C edge balance to iteratively refine a split jump. Compute reference boundary increments and their floating point remainders with TwoSum; obtain reference free increment from existing Cff solve with -Cfb times reference boundary increment. Evaluate reference and correction spatial drops separately before summing edge charge in longdouble. On physical certificate failure, solve Cff e=-R_free and add e to free correction without recombining reference. Maximum four correction solves by default (plus initial solve); enforce unchanged per-node 1e-30 C absolute + 1e-6 local incident charge scale tolerance. No changes to assembled coefficients, factorization algorithms, time integration or production parameters. The 1e6 F / 1e-12 F chain benchmark recovers +/-1 V reference and opposite +/-1e-18 V correction after one refinement, with equal/opposite terminal impulses about 1e-12 C; this is a deliberately extreme numerical graph, not a physical detector. Singular Cff or nonconvergent correction remains an explicit failure, not a claimed general conditioning solution.

Both production apply_operations methods now accept/return SplitVoltageState for split input; ordinary ndarray and None setpoint-only paths retained. Shared apply_split_capacitive_jump adds the reference increment to existing reference with TwoSum, retains existing correction plus rounding remainder plus new correction, sets exact prescribed fixed reference and zero fixed correction, verifies realized charge before publishing setpoints. A flux-only no-op on voltage returns the same immutable state. Driver passes actual split state instead of zero ndarray, requires split result, and independently certifies realized HV transitions as before. Third-party split operation backends must support new contract; ordinary callers unchanged. Existing corrupted-driver regression adapted to modify a split correction explicitly; same physical failure acceptance. No full transactional rollback of arbitrary driver exceptions, and precision can still be lost if accumulated corrections themselves have disparate scales; final certificate rejects such failures. No changes to model-default initial_state (still ordinary capacitance solve), no general solution for singular Cff, no full historical split analysis. Repeated edge traversal and extra sparse solves unprofiled; 2D solver telemetry retains last individual solve, 3D totals factorization and solve durations in split operation branch. Backend Protocol in backends/api.py has pre-existing outdated operation/implicit step signatures and should be aligned in a separate architecture pass.

Modified capacitive_jump.py, spatial_model_2d.py, spatial_model_3d.py, simulation.py, adapted test_capacitive_jump_certificate.py and added test_split_capacitive_jump.py (ten new cases: signed analytical chain, bounded nonconvergence, retained prior correction, direct/CG planar backends 2D/3D, high-contrast synthetic graph installed on each production backend). Source commit 395ff1052cc3070fe8632270c643ccf51aecdd25; diff and remote HEAD verified. Source CI at handover: pull_request 47810928818: completed/success; push 47810918860: completed/success. Push full-suite job 146600762341: 420 passed, 1 warning in 23.33 s. No direct local Python compilation or full repository execution by ChatGPT; no production simulation, experimental validation or performance claim.

RPC-011 local evidence commit fc373880fe3ea25ddae236d558654aaed07b1637 reviewed: only authorized docs changed. Python 3.10.12 existing .venv, compilation passed, ten new tests passed in 1.23 s, 82 existing tests passed in 7.83 s; no warnings or timeouts, clean worktree before evidence. Source PR 47810928818 and push 47810918860 both successful; full suite 420 passed, 1 warning. Evidence HEAD push 47811684746 and PR 47811694948 succeeded. RPC-011 closed.

## RPC-012: electrostatic initialization in split coordinates
Model-default electrostatic initialization assumes zero assembled free-node charge, Cff V_f + Cfb V_b = 0, not conductive stationary equilibrium. Previously the driver obtained an ordinary initial state even in split mode, erasing sub-resolution charge-induced voltage differences before time stepping. Refactor RPC-011 bounded edge-residual refinement into shared helper in capacitive_jump.py. New solve_split_electrostatic_state selects actual fixed potentials and optional equipotential conductive reference coordinates before refinement, then strictly certifies zero free-node charge with unchanged tolerance (1e-30 C + 1e-6 times local incident absolute edge charge). No setpoint mutations; zero fixed potentials require no sparse solve in split mode. Both production models expose initial_split_state; transient default split initialization and default split stationary-continuation seed now use it. Explicit user-supplied states, persisted charged seeds and restart paths do not acquire a zero-charge constraint. Existing ordinary stationary path unchanged. Updated EQSSpatialModel Protocol signatures to match actual operation/implicit step methods and declare split initializer. No production config, mesh or material changes.

First commit 3ec35ca527ba98bf9297538f3d9f09883f1f1456 attempted strict enforcement in ordinary initialization too; CI push 47812287367 and PR 47812300205 failed (428 passed, 3 failed, 1 warning). Second commit 6214ce6563ec217bd9a07688fee255cee0915a2a included split stationary continuation and preserved threshold float conversion; push 47812475794 and PR 47812487770 failed same three existing tests (430 passed, 3 failed, 1 warning). Failures: test_embedded_electrodes_use_prescribed_nodes, test_2d_transient_gmres_matches_direct_potential_field_and_deposition, test_2d_capacitance_cg_matches_direct_with_explicit_tolerance. Local edge residuals 2.417301e-23 C vs limit 2.517301e-29 C and 7.683563e-24 C vs limit 1.038005e-26 C in near-flat regions. These show ordinary algebraic convergence does not guarantee strict local physical certification; no exclusive rounding-cause claim. Final commit e313df32385ff2e53fe3f82c1210c70118fa9069 deliberately retains historical algebraic ordinary initialization acceptance but reports actual edge residual, relative error and Boolean initial_free_charge_certified through existing timing diagnostics. Strict explicit certify_electrostatic_initial_state still rejects a nonconservative ordinary state; split default requires the same strict certificate. Changed only the new extreme ordinary regression to assert uncertified status plus explicit strict rejection; pre-existing tests and tolerances unchanged. Two new representative Lippmann-Riegler proposal planar mesh tests verify certified split initialization with direct and Jacobi-CG. Ordinary mode may still return a state failing the strict certificate; this is a documented compatibility decision, not a physical certification. Diagnostics are currently timing metadata, not a new persistent scientific validity field. Strict jump policy from RPC-010/011 unchanged. Singular Cff, arbitrary reference coordinate cancellation, wider production validity and cost remain open.

New test_electrostatic_initialization.py contains fifteen cases: four planar analytical initial-state direct/CG tests (2D/3D), two extreme high-contrast synthetic graph driver default split cases, two preservation of charged supplied split initial conditions, one reference selection test, two zero-HV no-solve cases, two stationary continuation seed contract tests (mocked continuation, not a stationary physical solve), two representative proposal mesh direct/CG tests. Modified capacitive_jump.py, spatial_model_2d.py, spatial_model_3d.py, simulation.py, backends/api.py. Source commits/diffs and HEAD verified. Final source CI at handover: pull_request 47812696415: completed/success; push 47812683768: completed/success. Push full-suite job 146606881699: 435 passed, 1 warning in 16.97 s. No direct local Python compilation or full repository execution by ChatGPT; no production simulation, experimental validation or performance claim.

RPC-012 local evidence commit c8528447ab527699ea6132de2e695839ba5433f8 reviewed: only authorized docs changed. Python 3.10.12 existing .venv, compilation passed, fifteen new tests passed in 3.09 s, 173 existing tests passed in 15.74 s; no warnings or timeouts, clean worktree before evidence. Source PR 47812696415 and push 47812683768 both successful; full suite 435 passed, 1 warning. RPC-012 closed.

## RPC-013: empirical q(E,P,g) coordinate identity and consistent support diagnostics
Read repository prepared-table catalog and provenance documents for ALICE 250um, Lippmann-Riegler and Abbrescia 2024. The ALICE total ten-gap charge divided by ten and reference pressure 1013 mbar are repository assumptions. Lippmann-Riegler digitized simulation curves use equal-reduced-field pressure transfer and prepared smooth low-field turnoff. Abbrescia charge is inferred from one current/rate anchor and extended as constant across field, gap and pressure; gamma-cluster flux convention matters. These statements describe repository provenance, not independent review of original publications. No change to source datasets, prepared tables, production parameters or empirical functional assumptions.

Runtime _tabulated_qeg_lut_charge formerly used np.isclose to group discrete table axes, potentially merging distinct nearby pressures/gaps into one curve. Use exact equality to identify already represented tabular coordinates; retain interpolation between them. Extract shared _qeg_table_context, axis bracket and contributing field support helpers. Nominal charge_closure_scope_warnings previously used the entire table's global field range and catalog default file regardless of override, so could miss an endpoint extension on an active curve. Both nominal and runtime paths now use the effective table and common positively weighted curve interval [max lower limits,min upper limits], including exact interior axis coordinates without zero-weight neighbors. Retain the runtime absolute axis tolerance 1e-12 and upper-field tolerance 1e-10 kV/cm; low-field turnoff still permitted and nominal report explicitly distinguishes it. Generic configured LUTs now also receive nominal scope diagnostics. Shared _effective_qeg_parameters resolves named closure defaults and nonblank relative table overrides; invalid nonstring overrides rejected in the named registry path and nominal scope. Runtime clamps above field endpoints and outside gap/pressure exactly as previously, with existing allow/warn/error behavior. Piecewise-linear field derivative and first/last knot conventions unchanged. Explicit rejection of nonfinite nominal or converted absolute fields prevents overflow being silently treated as clamping. Skips evaluating zero-weight interpolation neighbors. Existing table validation still rejects missing pressure-gap pairs and duplicate field knots.

Source first commit 5490d9bb9560cff87b1f75c2915926fd97df8477: thirteen additional regression cases, runtime/scope consistency for heterogeneous field endpoints, close coordinate identity, generic override, analytic interpolation derivative, invalid absolute field overflow. Existing test_physics.py ALICE endpoint case now explicitly asserts ChargeClosureDomainWarning for the known 112 kV/cm endpoint; warning is not suppressed or removed from production evaluator. First source PR 47813936645 passed; actual job 146611163200: 448 passed in 17.66 s (no unhandled pytest warnings). Second commit 1c1946f760c6cb7d91686e42f02596865a2be06f shares effective table resolution and adds four cases for blank overrides and exact interior pressure-gap coordinates. Total seventeen new tests in test_qeg_support_consistency.py. Source final CI: pull_request 47814087889: completed/success; push 47814076043: completed/success. Full-suite job 146611680445: 452 passed in 30.57s. No direct local Python compilation or full repository execution by ChatGPT. No production simulation, experimental validation or performance claim. Additional table-context parsing cost in planning/hot path not profiled; no caching changes. Catalog provenance remains distinct from an arbitrary override's physical validity; persistent effective-table provenance and runtime domain-exposure records remain future work. General custom/negative ratio contracts, nonsmooth turnoff/endpoint Newton behavior and closure experimental applicability require separate analysis.

RPC-013 local evidence commit 7b239126fdb0831ee4c0cfbe9c3b8193ed90ee2a reviewed: only authorized docs changed. Python 3.10.12 existing .venv, compilation passed, seventeen new tests passed in 0.21 s, 53 existing tests passed in 6.98 s; no warnings or timeouts. First worktree checkout failed with 188 MB free; user freed disk space and a fresh worktree passed. User deletions under legacy/PAST_ARTIFACTS in original checkout were preserved. Source PR 47814087889 and push 47814076043 succeeded, 452 passed; evidence PR 47815368583 and push 47815356642 succeeded. RPC-013 closed.

## RPC-014: restore practical Lippmann-Riegler analysis and prioritize physical validation
User explicitly prefers physical validation and bug-free operation over additional solver complexity. New AGENTS.md policy records this direction. Defer nonlinear/generalized numerical extensions unless a supported real case demonstrates a defect. Re-run existing physically validated cases, compare against pre-audit baseline and literature/experimental evidence, fix concrete workflow errors minimally. No solver changes in RPC-014.

Concrete bug: both production specific Lippmann-Riegler analyzers reference docs/publication/reference_data/lippmann_riegler_fig3b_validation.csv, which no longer exists in the checkout; actual archived file is docs/legacy/publication/reference_data/lippmann_riegler_fig3b_validation.csv. Corrected both paths and plot legends to say Archived planar DC reconstruction, rather than suggesting this reference is original published data. Preserve historical CSV column name published_planar_DC_percent for downstream compatibility, with explicit comments. Two new end-to-end analyzer regression cases use minimal completed stored-point fixtures, real archived reference and real plotting; verify -7% input-derived field change and -6.92527027134265% archived reference at 500 Hz/cm2. No source-data or model changes. Source commit da460005f8557f2faad75f870735a8009bb4be60; push CI 47816027469 and PR 47816042067 completed/success; PR job 146618355847: 454 passed in 20.85 s, no unhandled pytest warnings. GitHub Actions Node 20 deprecation is infrastructure only.

Historical reference: docs/legacy/publication/reference_data/2026_10_12_VALIDATION_lippmann_riegler_fig3b_validation.md distinguishes the Riegler DC relation, repository reconstructed LUT fixed point and digitized published Monte Carlo data. At 500 Hz/cm2 the historical reconstructed DC result is -6.92527%, while digitized published field-dependent mean is -7.46447%. Neither is a measured field from a detector; this is literature-model validation. The historical LUT implementation differs from current prepared CSV interpolation; the current proposal has finite geometry, not an infinite planar slab. Do not equate any discrepancy with a solver defect without checking model equivalence. The current planar proposal uses a single gap, 3 mm resistive plate and nominal 100 kV/cm, with one effectively metallic plate. The independent experimental Abbrescia ALICE STD comparison is a subsequent priority; its historical leave-one-condition-out evidence shows roughly 4% current and 13 V voltage discrepancies, not a full efficiency validation. Read actual sources before rerunning. Existing analysis charge_closure_report.py already records accepted-state closure coverage when history is available; RPC-013's future-work wording should not imply no coverage mechanism exists. Newton trial coverage, precise full split history and effective provenance are distinct limitations, not priorities absent concrete need.


RPC-014 local evidence commit 25266c7300e571da168cc535676f09796a130f10 reviewed: only authorized docs changed. Source CI 47816027469 and 47816042067 passed, 454 tests. Evidence push 47817494482 and PR 47817507184 passed. Local compilation and 17 focused tests passed (22.33 s); both existing planar 2D production points completed with identical reported audit and baseline observables and stop conditions. Passive at zero flux: mean field 99.9999979321 kV/cm, center change -0.000001223%, 368 supersteps, 51.36 simulated s. Active at 500 Hz/cm2: mean field 93.0742096255 kV/cm, center change -6.925787723%, mean current density 0.6925782376 nA/cm2, 317 supersteps, 27.15 simulated s. Net deposition zero in both cases (balanced deposition, not zero absolute current). Archived reconstructed DC -6.925270271% and digitized published MC -7.464468%; current center result differs from reconstruction by -0.000517 percentage points. Both versions emitted upper endpoint-extension warning above 200 kV/cm; not suppressed. Corrected specific analyzer ran and wrote CSV/SVG. Measured execution wall times 57.784 s audit vs 51.025 s baseline (+13.25%); single execution per version, no causal or statistical performance conclusion. No 3D or full sweep. RPC-014 closed.

## RPC-015: Abbrescia ALICE experimental-input consistency and production reproduction
Reviewed actual production proposal, inherited physical/computational configurations, analyzer, digitized current data, prepared constant charge table, archived independent rate comparison, and original publication (M. Abbrescia et al., EPJC 84, 300 (2024), DOI 10.1140/epjc/s10052-024-12545-8, section 3 and Table 1, also arXiv:2311.08259). The paper's voltage correction uses R approximately 1e7 ohm, total resistive thickness 4 mm, chamber dimensions 50 x 50 cm. For uniform through-thickness conduction this implies rho = R*A/d = 6.25e10 ohm cm (effective resistivity corresponding to the published correction, not an independent bulk material measurement). The current proposal's declared rho is 1.5625e10 ohm cm with two 2 mm plates, i.e. one quarter of that equivalent value. The production WORLD uses per-plate overrides if present, otherwise the point bulk rho in SI; inspect actual resolved cfg and material map before interpreting the difference. It would imply an ideal planar R=2.5e6 ohm absent other contributions. Finite geometry, HV feed, contacts, side closure and transient state can alter total voltage drop. This is a concrete input inconsistency relative to the historical planar validation, not yet proof that the current finite proposal or solver is wrong. The lower rho was already present when the proposal was introduced (09f928af5), not introduced by the audit. Do not change rho or any production parameters without user authorization.

Actual prepared q table is constant at 45.091702815832456 pC per modeled gap/event, anchored at ABS=10. At the two matched configured operating points:
- ABS=10: 71.80591805289168 Hz/cm2, source 9876.359042607131 V, nominal j=3.2378511173 nA/cm2, ideal planar drop 20.2365695 V using current rho vs 80.9462779 V using published R. Predicted gas voltages 9856.1224731 vs 9795.4127647 V. Archived digitized knee 9795.41 V.
- ABS=2.2 (held-out condition): 267.97211565673985 Hz/cm2, source 10353.622483012701 V, nominal j=12.0833190021 nA/cm2, ideal planar drop 75.5207438 V vs 302.0829751 V. Predicted gas voltages 10278.1017392 vs 10051.5395080 V. Archived measured current 12.6138 nA/cm2 and knee 10038.28 V; archived cross-prediction current error -4.205%, gas voltage error +13.261 V.
These are independent arithmetic calculations from current inputs and the archived evidence, not newly executed EQS solutions. The paper's HV_eff is environment-corrected and its HV_gas is derived by subtracting RI, not a direct measurement of internal gap voltage. Only the held-out rate is an independent current-scale cross-check conditional on the anchor, not a full efficiency or microscopic validation.

A second analysis limitation: _measured_evidence checks interpolation support at each fitted knee, but its full response curve subtracts dark current via np.interp at irradiated-curve samples outside the dark data's range (9055.2585 to 10057.0410 V; irradiated curves reach 10459.8930 and 10663.1016 V). Endpoint extension is implicit there. The matched historical knees (9795.41 and 10038.28 V) are within dark support, though response-curve interpolation can still differ from interpolating each original current curve at the exact knee. Record this limitation; do not silently replace experimental assumptions or change the full curve before assessing actual results. Compare fitted knee data directly as well as existing analyzer output.

No new solver, test, config or data changes in RPC-015 at this stage. Source CI remains verified 454 passed; documentation-only handover. Prioritize reproduction of two exact existing matched points (not the other cross-product points) and the existing analyzer; real HV feed and scheduled switching also exercise the stricter RPC-010 certificate on a practical configuration. If audit fails and baseline succeeds, this is a concrete regression to fix before additional numerical work. If both succeed with physical discrepancies, identify input/model vs numerical causes before changing anything. If both fail, record pre-existing practical failure. Avoid full sweep and 3D. No new experimental or performance validation claimed at this stage.


RPC-015 evidence commit c5c0be185a90a6ec337c76d8344d3dafe724d5f3 reviewed: only authorized docs changed. Evidence CI PR 47820385986 and push 47820377308 successful. Compilation and 17 focused tests passed (30.99 s). The actual production Abbrescia p0001/p0007 plans resolved the configured 1.5625e10 ohm cm bulk resistivity, 2 mm gap and glass thickness, epsilon glass=5, sigma gas=0, sigma spacer=1e-16 S/m and existing schedule. Catalog-declared gap extension warning retained. Measured knees from existing analyzer: 9795.412765 V and 3.23785112 nA/cm2 (ABS=10), 10038.278730 V and 12.61375016 nA/cm2 (ABS=2.2). Audit failed the new ordinary HV jump certificate at node 1958 (1.301313e-21 C residual vs 1.302313e-27 C limit). Baseline independently failed temporal accuracy at t=10.002 s, dt=0.002 s, normalized error 1.35562. Neither produced a complete store or 999 s snapshot. No physical validation, audit/baseline equivalence or finite-geometry resistance conclusion. RPC-015 is a reviewed blocked benchmark, not a successful validation.

## RPC-016: practical ordinary HV startup regression correction
The strict per-node edge charge criterion introduced by RPC-010 is too restrictive for ordinary float64 potentials in near-equipotential regions of the actual Abbrescia configuration. A small local incident charge scale can demand accuracy below voltage representability. Preserve physical edge residual and strict status, but include a local ordinary-only backward-error allowance eta_i=64*eps_float64*(abs(C) @ s)_i, with s=abs(jump) for the computed increment and s=abs(old)+abs(new) for the realized ordinary transition. Require abs(R_i)<=1e-30 C + 1e-6*incident_absolute_edge_charge_i + eta_i. The factor 64 is a fixed engineering margin, not a rigorous forward-error bound, an experimental uncertainty, or proof that every residual inside the allowance is caused by rounding. Uses assembled absolute matrix only for numerical scaling; physical residual still from off-diagonal edges. Existing strict certify_capacitive_jump and split solver/refinement/realized-state certificates unchanged. No added solver, user option, material coefficient, deposition law or time-integration change. Ordinary diagnostic metrics record strict Boolean and allowance; this permits unresolvable high-contrast synthetic ordinary jumps if within the backward-error allowance, without claiming they satisfy the strict certificate. Deliberate 1 V corruption and invalid solve tests retained and pass. The prior synthetic backend test in test_split_capacitive_jump.py explicitly changed its ordinary expectation from runtime rejection to successful backward-error acceptance with strict Boolean false and separate explicit strict rejection; the high-contrast split correction requirements and existing corruption tests are unchanged. This is a transparent policy correction driven by a demonstrated production failure, not a relaxation of physical split accuracy.

Source commit 4571ae502a1435079bf386499b6528b4ffda1444 changes capacitive_jump.py, spatial_model_2d.py, spatial_model_3d.py, simulation.py, the existing synthetic split jump regression and adds test_abbrescia_hv_startup.py. Three new cases: actual production p0001 and p0007 HV startup reproduces exact ordinary electrostatic state and prescribed terminal voltage; synthetic near-equipotential ordinary acceptance/strict rejection and 1 V corruption rejection. Source push 47820925265 and PR 47820936463 completed/success; PR job 146634953529: 457 passed in 15.96 s, no unhandled pytest warnings. Both real production startup tests passed; not a full transient run. No direct local execution by ChatGPT or measured performance improvement.

The separate pre-existing temporal failure is consistent with the controller correctly enforcing its configured minimum timestep, not yet proof of a defective algorithm. Inherited dt_min_s=0.002, dt_initial_s=0.01, dt_max_s=500, default potential_atol_V=1 and potential_rtol=1e-3 (unless effective config overrides); controller stops rather than accept normalized error>1 at minimum timestep. No changes to these defaults or acceptance criterion. A glass material Maxwell time estimate eps0*5*(1.5625e10*0.01) is about 6.92 ms, not necessarily the fastest system time constant. Test a temporary point-config copy with dt_min_s=0.00025 (8x smaller) while retaining all other settings, including error tolerances, initial timestep and stop/event schedule. This is a bounded diagnostic variant, not a proposed permanent config change or a claim that 0.25 ms suffices. If both versions complete, compare against measured knees and predicted drops; if not, preserve evidence and examine the actual failure rather than automatically reducing further. Production configuration changes need explicit user authorization. Keep the resistivity discrepancy investigation open.


RPC-016 local evidence commit 789399525dcc6634a8a04a65e80d9e949db8f676 reviewed: only authorized docs changed. Source CI PR 47820936463 and push 47820925265 successful, 457 passed; evidence PR 47822473849 and push 47822464166 successful. Local compilation and 55 tests passed (7.26 s). Audit original Abbrescia startup now passed charge certificate but failed at t=10.002 s with dt=0.002 s, normalized temporal error 1.35562, same as original baseline RPC-015. Diagnostic-only dt_min_s=0.00025 passed this failure but both audit and baseline failed 2D nonlinear EQS Newton line search, residual_inf_A=1.100023e-03. No full point, 999 s snapshot or analyzer output; exact nonlinear-failure time/node and cause not yet reported. This verifies the actual HV-startup fix but not full physical reproduction. Do not repeat entire two-case sweeps or reduce dt again without evidence.

## RPC-017: isolate the shared nonlinear failure before changing algorithms
Read actual 2D implicit_step in spatial_model_2d_linear_solver.py, current-balance function in eqs_solver.py, simulation step-doubling control, actual Abbrescia table and inherited external feed geometry. Two testable hypotheses, not established causes:
1. Absolute-coordinate residual F=(Cff/dt+Gff)*V_f - (Cff*Vold_f/dt-Gfb*V_b) - I_dep can suffer cancellation with the inherited copper-like external HV feed conductivity 5.8e7 S/m at kV potentials. The line search compares raw infinity norms before checking convergence with newton_current_balanced, which already includes a local machine-epsilon allowance. If every representable trial slightly increases a residual already at arithmetic resolution, an otherwise acceptable iterate can fail the line search. Need actual worst-node conductance, residual scale, update norm, existing balance result and edge-based residual before concluding. The 1.1 mA raw maximum is substantially larger than the expected ~16.19 microampere total positive deposition at lower rate in the 2D unit-depth (0.5 m2 nominal) slice; these are different quantities, not proof of cause. Distinguish representational loss in stored voltage from cancellation in evaluating its residual.
2. Prepared Abbrescia q magnitude is 45.091702815832456 pC at both 0 and 200 kV/cm, with zero dq/dr; deposition uses sign(E), giving zero physical deposition exactly at E=0 and opposite finite magnitudes on either side. Away from sign changes the source is constant for fixed flux/geometry and the implicit equation is affine (assuming existing transport depends only on polarity). If active local fields reverse near turnoff, discontinuous source can invalidate a Newton line search or even eliminate a classical discrete root. Need count actual active sign changes and current changes across rejected trials. Do not smooth or invent low-field empirical behavior without authorization.
Neither residual cancellation nor polarity changes have yet been established in the real failing iterate. The baseline minimum-step temporal failure is separate. No solver, tolerance, configuration, physical model or test changes in RPC-017. The next packet reads existing logs first, traces one failing point with unchanged diagnostic dt_min and records actual data from the exception frame. Optional bounded trial of the existing split representation only if ordinary failure is reproduced and evidence suggests numerical resolution/cancellation, not a new algorithm or a physical validation. Do not treat successful truncated run as complete Abbrescia validation. Preserve original production configs. Existing physical resistance discrepancy remains open.


RPC-017 local evidence commit 9267b25bacd23f44f3044dd82fe41c3eddee57bf reviewed; only authorized evidence/handover changed. Evidence CI PR 47829034814 and push 47829017180 succeeded. Previous raw timing directory unavailable; runner initially failed before simulation due missing PYTHONPATH, then both absolute and split diagnostic invocations exit 1, no timeout. Absolute failed just after flux-on at 100.01 s, full implicit stage, step 1383, attempt 7, dt=0.00025. At raw worst free node 7064, x=0 m, z=0.007 m, G diagonal 2.761122222e9 S, C diagonal 1.770335825e-9 F, raw infinity residual 1.100023465e-3 A, independent edge residual 2.118233335e-3 A at same node, row scale 5.453966885e13 A, existing roundoff allowance 0.3875276552 A. Full Newton update 1.421745425e-8 V < tol_V=1e-7 V, existing current-balance predicate true. Largest deposition node current 9.67308e-8 A, total positive source 1.611094e-5 A, 183 active locations, minimum active field magnitude 3.08636e6 V/m. All eight trial raw norms increased, zero polarity changes and exactly zero source changes. The polarity-discontinuity hypothesis is not supported at this iterate. Large independent edge imbalance remains, not physically certified merely by existing backward-error allowance. Split diagnostic initialized and jumped HV at 10 s successfully but then failed split current accuracy at the HV-on stage (not flux-on; report's phrase "flux ramp" conflicts with recorded time), final normalized error 1.40694e7 at dt=0.00025; did not reach flux activation. No proof split solves ordinary failure. No physical benchmark completed.

## RPC-018: minimal ordinary 2D Newton convergence control correction
Both existing 3D transient and stationary solvers already allow accepting the current iterate before line search if the full Newton correction is below tol_V and current-balance predicate passes. 2D transient formerly required raw residual descent even when those conditions were already met. RPC-017 reproduced exactly that inconsistent rejection on the real Abbrescia point. Modify only spatial_model_2d_linear_solver.py: after all eight trials fail, accept the original current iterate (not a rejected trial) only if the full undamped correction infinity norm <= existing tol and existing newton_current_balanced predicate passes for that original iterate. All previously successful line-search paths unchanged; no changes to tolerances, linear solve, residual definition, closure, timestep policy or production config. Record newton_converged_without_descent Boolean in existing telemetry. Three regression cases in test_newton_contract.py isolate the control path with a scripted linear correction and real sparse residual/balance calculation: small balanced update accepted, unbalanced residual rejected, full large correction rejected even when damped corrections could be small. These are control-flow tests, not physical Newton trajectories. CI source push 47830407646 and PR 47830420780 completed/success, PR job 146667517957: 460 passed in 29.35 s, no unhandled pytest warnings. No direct full repository execution by ChatGPT or new production reproduction yet. Important limitation: this correction restores the existing ordinary numerical acceptance contract; it does not resolve high-conductance voltage representability or establish independently small physical edge current residuals. In the actual failed state the 2.12 mA edge residual is larger than total deposition current, so terminal/feed current accuracy remains unverified. Do not treat successful run as precise terminal-current validation. Focus on active gap observables and comparison to experimental data. No claim that this alone fixes full campaign. Split failure separate and deferred absent practical need.


RPC-018 local evidence commit e58988f06376eb5cd13dac55e475733c8d225513 and subsequent documentation updates through d7cf497a2f5d069773ca15b6787db5dadae42645 reviewed. Source push 47830407646 and PR 47830420780 passed (460 tests). Latest evidence push 47833798367 and PR 47833811691 succeeded. Local compile and 38 focused tests passed (25.37 s). One prescribed diagnostic two-point run exited 1 in about 64.4 s, not timeout. First point accepted 1382 supersteps through t=100.01 s. At dt_min=0.00025 s the full implicit stage accepted the new no-descent condition, but first half-step (0.000125 s) failed with raw residual 4.910626e-4 A. Zero accepted outer steps used new fallback. No completed points, 999 s snapshots, analyzer or second point; no physical comparison. Original minimum timestep 2 ms still incompatible with observed temporal accuracy. Independent feed current imbalance remains unresolved. Do not continue adjusting acceptance or rerun the same campaign without a new physically justified approach. Preserve explicit open issue; revisit realistic feed modeling/representation only with appropriate evidence and approval. No permanent parameter changes.

## RPC-019: experimental comparison uses common measured current support
Actual Fig. 12 digitized source-off data terminate at gas voltage 10057.04099821747 V; irradiated curves extend to 10459.893048128342 V (ABS=10) and 10663.101604278076 V (ABS=2.2). Previous _measured_evidence subtracts np.interp dark current on the full irradiated sample grid, silently extending dark current outside measured support. It also omits dark-current breakpoints when interpolating the difference; reconstructed curve values at a fitted knee can differ from the separately calculated knee values. Correct using the union of both measured voltage knot sets restricted to intersection of their supports. Reconstruct source voltage using the existing gamma-only RI convention (unchanged); reject nonmonotone mapping rather than sort a potentially multivalued inverse. Both real curves are monotone on common support by independent arithmetic. Supported gas-voltage intervals: ABS=10 [9062.388591800356,10057.04099821747] V; ABS=2.2 [9055.258467023174,10057.04099821747] V. Approximate reconstructed source-voltage intervals from actual CSVs: [9085.23,10165.44] V and [9133.24,10377.28] V respectively. No new measured data or extrapolation assumptions. Both matched knees remain supported and retain their original separately inferred values. One actual production cross-combination, lower rate 71.80591805289168 Hz/cm2 and higher source voltage 10353.622483012701 V, is unsupported. Retain its simulated observables, leave measurement-only fields and residual blank, add measurement_comparison_status and comparison count in JSON, rather than abort the entire analyzer or fabricate a value. Other CSV field names retained. Consumers of previously always-numeric measurement columns must tolerate blank values. The configured constant charge model prediction is still a nominal Phi*q prediction, not a measured terminal current. Actual finite-geometry Abbrescia run still blocked; the tests use minimal stored-state fixtures, not completed physical simulations.

Source commit 45e295b26f6ad70125e7e554747aeac5635e1bcf changes only analyze_campaign.py and adds test_abbrescia_measurement_support.py. Three cases: actual measurement support and knee consistency for both ABS settings; end-to-end analyzer on all four actual voltage/rate combinations using synthetic stored potentials (retains four rows, three supported comparisons, one unsupported with blank measurement fields; real data and plots). Final source CI at handover: pull_request 47834799901: completed/success; push 47834787279: completed/success. Full-suite job 146682752123: 463 passed in 27.17s. No direct local repository execution by ChatGPT, no numerical solver or production config/data modifications. Next practical validation: use the already successful RPC-014 two-point runner with only the abstract experiment selector changed from planar to finite_spacers. This is a controlled comparison geometry, not an experimentally established spacer layout.


RPC-019 local validation was still READY at the time of this explicit user reprioritization. No RPC-019 local report present. Keep the three measurement-support regressions and complete the focused analysis checks in RPC-020. Preserve the prior finite-spacer packet in git history at a724a02e; resume only after the Abbrescia regression work or explicit change of priority.

## RPC-020: isolate historical Abbrescia transient regression
Historical successful stationary validation and present finite-geometry transient are distinct experiments. Historical script legacy/validation/abbrescia_independent_rate_validation_standalone.py uses an 8-node simplified planar geometry, eight-level flux continuation, effective rho=6.25e10 ohm cm from published resistance and measured cross-rate current/voltage comparison. Current finite external-feed proposal uses rho=1.5625e10 ohm cm, scheduled HV on at 10 s and flux on at 100 s, many nodes and abrupt transitions. Historical held-out ABS=2.2 prediction was about 12.083 nA/cm2 vs measured 12.6138 nA/cm2, gas-voltage error about +13.26 V. Do not equate historical stationary success with proof that the full transient ever completed. Identify an actual last successful finite transient checkpoint, if any.

Verified exact historical commit 20e9a462f84351e273eb6b044797a521ccab1645 ("Control transient integration error with backward Euler step doubling") and its parent 0a27830ab09fa67007c0592d504cbf3c324d0c78. Its only changes: simulation.py, numerical methods documentation, adaptive accuracy and planar tests. The complete configs and data Git tree SHAs are identical across this pair: configs 19cb52a8f543412c0a311b6a77e3ac8cb85df160, data 6e42ded05cf6c47cad58afcd43fe85e417b00072. Current config tree differs only in unrelated LIP monogap/HADES and Lippmann-Riegler files; Abbrescia proposal and its inherited configs unchanged (verify resolved cfg and schedule at runtime). Data tree still identical. Both historical revisions expose the same production proposal plan and run_transient signatures. Parent controller accepts a single backward-Euler solve based on field-excursion policy (including historical minimum-step behavior); child uses full step vs two half steps and normalized temporal-error acceptance. The current failure at minimum timestep and later half-step failure make this a strong causal candidate, not established causation until executed. Existing baseline c91398a and audit failures documented in RPC-015 through 018; do not repeat those identical failed configurations.

First reproduce the actual historical stationary validation unchanged against current production modules in a clean isolated checkout, then execute one exact existing finite-geometry p0001 point before and after the suspect commit, unchanged native configuration, schedule and stopping criteria. Capture resolved settings and run results, not just test counts. If parent completes and child fails with temporal error, isolate the regression to this commit for that case; if both fail, this change alone does not explain the earlier failure; if both complete, inspect later history. Preserve historical numerical behavior, even if it accepts steps that would fail a modern criterion: this is a diagnostic comparison, not approval of historical accuracy. Report actual physical observables and comparison to experimental reference only where available. Do not revert globally, weaken tolerances, modify physical inputs, invent a new solver or claim success until the evidence is reviewed. No source or production config changes in this handover.


RPC-020 evidence commit 73c6245bdc8720591633de73f5442701a2b9a41d reviewed; only authorized docs changed. Evidence push 47839185668 and PR 47839203374 successful. Local compilation and 15 focused tests passed in 3.80 s. Sparse historical script needed root pyproject.toml; after checkout correction, unchanged script exited 0. Historical stationary experiment reproduced exactly to displayed precision on current audited solver: ABS=10 anchor -> ABS=2.2 predicted 12.083319 vs measured 12.613750 nA/cm2, current error -4.205182%, gap-voltage error +13.260779 V; ABS=2.2 anchor -> ABS=10 predicted 3.379986 vs measured 3.237851 nA/cm2, current error +4.389780%, gap-voltage error -3.553364 V. Free residual maxima 1.65648e-19 and 1.09448e-19 A; global residual sums zero. This confirms preservation of original physical validation, not finite-transient completion. Exact parent/child same cfg digest 946e0986990809b0a9f2dddd27c8ba6f7e9590d723c6f278660fab5e01128f78 and 7644 unknowns. Parent 0a27830 accepted 1324 supersteps to 100.007 s then failed Newton at 2 ms, residual 6.114142e-4 A. Child 20e9a46 accepted 11 steps to 10.002 s then failed temporal error 1.355616 at 2 ms. Step doubling introduces the earlier failure but its removal would not solve the full transient. No last successful finite transient established; do not revert globally on this basis.

## RPC-021: practical operating-protocol alternatives, no new solver
The user explicitly suggested seeded operation, starting at nominal operating conditions, and gradual rather than abrupt HV and irradiation turn-on. These are sensible distinct physical initial-value problems. Historical stationary validation concerns the irradiation plateau, not switching transients. For plateau predictions a correctly prepared stationary state is a legitimate starting point, provided prescribed voltages, geometry, material inputs and deposition match. A stationary solve may still fail for finite-feed geometry; do not substitute passive_dc current-only state or arbitrary interpolation as a physical seed. Use existing charge-constrained passive stationary solve and eight-level flux continuation through existing solve_stationary API. A successful seeded hold verifies plateau operation, not startup or shutoff dynamics. Ordinary high-conductance feed residual and historical resistivity discrepancy remain explicit limitations. Do not use any residual-based numerical acceptance as a claim of independent physical terminal-current certification.

The existing OperationSchedule/OperationEvent API implements piecewise constant setpoints, not continuous ramps. For a minimal diagnostic approximate a smooth sigmoid-like finite-duration smoothstep s(u)=3u^2-2u^3 on u in [0,1] with 100 equal intervals over 10 s (0.1 s each), monotonically from 0 to 1 with zero endpoint slopes in the underlying continuous curve. Events at right endpoints, starting 10 s for HV and 100 s for flux, complete at 20 s and 110 s respectively. Separate HV and flux ramps so irradiation is not imposed at nearly zero applied HV. Maximum setpoint step about 1.5% of nominal. The 10 s duration is an assumed diagnostic, not measured apparatus response; the actual implemented staircase retains finite jumps and is not a continuous boundary law. No ramp API, solver, precision or tolerance changes. Native dt_min=2 ms remains unchanged, so event spacing exceeds minimum. Stop at 1000 s, retain 999 s plateau snapshot; intentionally omit later turn-off events in all variants. This tests the observable relevant to original experimental validation before attempting full original schedule. Do not call it successful reproduction of the original 11000 s program. Native physical geometry, resistivity, nominal voltage/rate, charge closure and all solver settings unchanged. Use separate output per mode and keep temporary schedules outside tracked configs. If plateau succeeds, investigate source and gap-voltage comparison with archived experimental support and report any discrepancy, not tune.


RPC-021 evidence at 1debfc95d849f6664a6a897e460f7efe5cb8fe5b reviewed; only permitted documentation changed. Evidence CI at inspection: pull_request 47842320808: completed/success; push 47842305556: completed/success. Seeded preparation failed passive charge-constrained direct solve, relative residual 1.071845e-7, backward error 7.008303e-18; no seed. HV staircase successfully completed all 100 events by 20 s and accepted 1451 steps up to 100.1 s. The first flux scale 0.000298 (0.021398 Hz/cm2) failed Newton for every attempted timestep down to 2 ms, last raw residual 2.268056e-3 A. No accepted step under nonzero flux and no plateau snapshot. This makes abrupt HV turn-on a successfully mitigated problem but demonstrates that a very small first irradiation increase does not cure the separate active finite-feed issue. No proven complete transient. Do not retry the same seeds or ramps unchanged.

## RPC-022: distinguish detector physics from extreme feed conditioning
Inspection of actual stage0_setup/hv_feed_2d.py confirms that finite-routing model defaults to a local contact span equal to routing width (0.1 mm here), with natural boundary conditions on detector surfaces and prescribed voltages only at source terminal points. A full-face metal contact is a different explicitly requested model (electrode_contact_span_mm=null), not default. Inherited Abbrescia configuration represents a narrow finite-material contact, not the uniform through-thickness resistance approximation in the published RI correction. The actual published electrode/contact details and finite apparatus resistance have not been independently established by this inspection. The local contact and lateral glass transport can affect gas fields even if metal resistance is negligible. Never infer that a changed feed is the same physical geometry.

Two distinct diagnostic objectives:
A. Reproduce the measured irradiation plateau using the existing direct outer-electrode boundary model on a finite detector mesh, literature-equivalent rho=6.25e10 ohm cm, same nominal voltages, fluxes, gap, glass thickness, closure and other resolved settings. Set hv_feed=None on temporary copied cfg only; build fresh model, no projection from another mesh. Direct electrode branch is explicitly supported by build_rpc_world_setup (no finite routing attached if None). Use existing passive stationary and eight-level active continuation, then seeded hold 1000 s, snapshot 999 s. This is a new controlled finite-mesh approximation of the historical planar experiment, not a repair or equivalent execution of the original finite-routing proposal. The rho change is derived from published R*A/d, not fitted to force agreement. Report actual resolved geometry/blocked cells and whether finite boundaries/side closure affect prediction. Compare both matched points only if low-rate completes.
B. Preserve the actual finite routing geometry and local contact, original rho=1.5625e10 ohm cm, and native numerical controls. Use the same RPC-021 HV/flux staircase with a temporary effective feed conductivity 58 S/m, then 580 S/m only if 58 succeeds. These are deliberately reduced effective conductivities (not physical copper values), a diagnostic for a high-conductance limiting model, not an unconditional recommendation. At fixed geometry the largest feed-dominated G diagonal previously measured 2.761e9 S scales approximately with sigma, so 58 S/m yields about 2.761e3 S, and 580 about 2.761e4 S; at 10 kV ulp-scale branch-current errors then about 5 nA and 50 nA respectively instead of 5 mA. For a rough straight 4 cm total routing length, width 0.1 mm and 2D unit depth, R=L/(sigma A) is about 6.9 ohm at 58 S/m and 0.69 ohm at 580 S/m. At tens of microamperes the estimated routing voltage drop is sub-millivolt, small relative to 10 kV and tens of volts expected across resistive plates. This estimate ignores mesh geometry, spreading/contact resistance, leakage and transient charging; check actual model fields and terminal/DC balance, not just this estimate. The effective metal Maxwell time is still much smaller than ms, but full-system modes are not guaranteed unchanged. A successful low/high conductivity pair with stable gap observables supports a practical approximation for those observables only, not preservation of precise metallic current, transient impulse or actual copper physics. If failure persists, no further arbitrary conductivity reductions or acceptance relaxation. Do not change production files. No new algorithm. These diagnostic assumptions were selected by ChatGPT for physical scale and conditioning, not measured apparatus material.


RPC-022 evidence 0646279b45600e6c677a9dbd742d71abbf3d5d44 reviewed; only authorized docs changed, evidence push 47845315274 and PR 47845333932 succeeded. Both direct-literature points completed at 1000 s with 18 accepted supersteps, 4625 nodes (185 x 25), 366 fixed nodes, 6 blocked columns, active area 0.4965125 m2, conductivity map [0,1e-16,1.6e-9] S/m. p0001: active gap 9795.527336 V, j=3.237851 nA/cm2; measured 9795.412765 V,3.237851 nA/cm2. p0007: active gap 10051.967079 V, j=12.083319 nA/cm2; measured 10038.278730 V,12.613750 nA/cm2; error +13.688350 V and -4.205%. Historical anchor model predicts 10051.539509 V,12.083319 nA/cm2. Difference to historical planar predictions <0.43 V. Low rate is charge calibration anchor, high rate is independent prediction. Edge residual maxima 7.33e-20 and 7.21e-20 A; terminal DC sums -9.58e-18 and -9.68e-18 A; 999-to-1000 s max voltage changes 3.64e-11 and 2.91e-11 V. Real finite-mesh physical plateau successfully reproduced. Native feed with temporary 58 S/m failed at irradiation ramp, 1454 accepted supersteps to 100.13 s, last residual 2.302299e-9 A, exit 1 after 70.716 s. The lower raw residual does not establish a physically acceptable solution. No further feed reduction, repeated run or claim of copper equivalence. Prior temporary runner lacked ramp helper; Codex restored identical RPC-021 helper observationally, no model code change. Record full evidence in existing RPC-022.md.

## RPC-023: protect demonstrated physical plateau, exercise full direct-electrode cycle
New test-only commit 1e2da61d62b84bba90cb20aa070210685cbfb8c8 adds two parameterized real finite-mesh seeded plateau tests in software/tests/test_abbrescia_direct_plateau.py. Resolve actual proposal points, explicitly use direct outer electrodes and literature rho derived from R*A/d, same production stationary solver and eight-level flux continuation, hold to 1000 s. Independently check historical planar gap voltage within 1 V (observed difference <0.43 V), nominal charge-current law, stationary voltage stability, deposited-current neutrality, edge free-node residual and terminal current. The 1 V comparison is a regression allowance for finite boundary effects, not a measurement uncertainty or numerical solver tolerance. No mocks, production source, config or tolerance changes. Source CI pull_request 47845904598: completed/success; push 47845883971: completed/success. Do not claim new test results until logs verified. If CI known failure, stop and return to ChatGPT. The native full cycle has not yet been restored; verify direct alternative full 11000 s cycle with gradual switching and normal persisted output/analysis. This tests a distinct model and explicitly assumed operation program, not the published switching response or original native finite routing. Use existing OperationEvent staircase approximation of cubic smoothstep for all four transitions: HV on 10-20 s, flux on 100-110 s, flux off 1000-1010 s, HV off 10000-10010 s. Original plateau snapshot 999 s retained. Initial zero HV and flux, fixed 11000 s endpoint, no seed. Durations 10 s and 100 increments are diagnostic choices not measured apparatus response. No new solver. Only direct-model low point first; high point if low completes. Use standard production run/store/analysis, update explicit metadata to reflect rho and diagnostic variant. If full cycle fails, retain already validated seeded plateau, no further attempts without new evidence. User approval needed to make a named permanent direct-electrode proposal (recommended) or alter existing proposal; preserve native finite-feed configuration separately.

## Immediate practical validation queue
1. RPC-026: one native 2D local-domain fishing-line microgap proposal run and common analysis, no configuration changes. Abbrescia direct cycles completed; no further repetition.
2. Review results and request approval for a separate explicitly named direct-electrode production validation proposal or scoped change to existing proposal. Preserve validated plateau even if full cycle fails; separate numerical and physical model issues.
3. Return to finite-spacer comparison, practical performance and cumulative complexity review. Native finite-feed issue open, no further speculative numerical complexity.

## Deferred scientific/architecture investigations (historical queue; not automatic implementation tasks)
1. RPC-003 addresses fixed-reference split step field excursions; RPC-007 extends this to reference-changing operation events. RPC-009 corrects split voltage-stability policies with restartable fixed-reference epochs. Remaining: ordinary-state field changes, full split historical analysis/provenance, and rolling history buffer optimization after profiling. RPC-010 adds independent ideal HV jump free-charge verification and safe backend setpoint publication. RPC-011 adds bounded split HV jump edge-residual refinement. RPC-012 adds certified split electrostatic initialization and ordinary charge diagnostics. Remaining: singular/high-contrast capacitance factorization, ordinary uncertified near-flat states, persistent provenance, tolerance and cost on representative configurations. Prioritize practical representative validation and empirical closure validity/domain handling, then nonlinear convergence and architecture.
2. RPC-004 corrects symmetric zero-field Jacobian and independent spacer derivative assembly; RPC-005 corrects first-hit routing and degenerate MC sampling. Continue nonlinear deposition audit: nonsmooth unequal transport, directional/generalized Jacobian policy and Newton convergence across polarity reversals, additional closure knots/endpoints and empirical validity. Verify physical and assembled source neutrality and units, including nonlocal spacer cases. RPC-013 unifies nominal/runtime field-support and effective table resolution, retains endpoint laws and explicitly tests ALICE warning. Continue empirical physical validity, effective-table provenance for overrides, runtime domain exposure persistence and nonlinear convergence at discontinuous turnoff and piecewise-linear knots.
3. RPC-006 verifies cellwise C/G energy for heterogeneous nonuniform meshes and corrects inconsistent Dirichlet enforcement. RPC-007 corrects crossing-edge charge rows for individually conserved floating components. RPC-008 implements exact pairwise collective source-neutral constraints. Continue general nonlocal weighted invariants and differential rank certification, high-contrast conditioning beyond RPC-011 bounded split HV refinement, unresolved material interfaces and geometry clipping, and high-contrast conditioning. Existing aligned planar and sheet-resistance tests are preserved.
4. Audit adaptive time stepping and stop policies, temporal and spatial refinement against analytical relaxation and numerical references; assess mesh/contact sensitivity and computational cost.
5. Review remaining spacer geometry and effective gas-field/deposition reconstruction, distinguishing 2D and 3D models and empirical assumptions. Verify Gaussian vs MC discretization convergence on nonuniform meshes; they currently use different discrete weighting rules. Consider caching deterministic transport only after profiling. Review physical current/charge closure inputs, geometry provenance and supported rate programs.
6. Review code duplication and long numerical functions after correctness contracts are established. Prefer independently testable kernels, preserve package dependency direction, and separate refactors from scientific corrections. Profile before optimizing.

## Historical local execution packet RPC-023
Status: EXECUTED (2026-12-07). Tested source checkpoint `f2b9ddff4f09573def0695613e38aaa1d8ab9181`, containing test-only source commit `1e2da61d62b84bba90cb20aa070210685cbfb8c8`. Only committed changes: docs/audit/RPC-023.md and CONTINUATION.md status/evidence/owner. No source, tests, production config, historical results or original checkout edits were modified. Temporary direct model and smoothstep schedule were diagnostic only. See [docs/audit/RPC-023.md](docs/audit/RPC-023.md) for commands, results, timeout evidence and retained artifact paths.

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short --branch
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor 1e2da61d62b84bba90cb20aa070210685cbfb8c8 "$head_sha"
git diff --name-only 1e2da61d62b84bba90cb20aa070210685cbfb8c8 "$head_sha"
# Inspect: only CONTINUATION.md allowed beyond test checkpoint.
PY="$PWD/.venv/bin/python"
test -x "$PY"
df -h /tmp "$PWD"
audit_dir=$(mktemp -d)
run_root=$(mktemp -d)
git worktree add --detach --no-checkout "$audit_dir" "$head_sha"
git -C "$audit_dir" sparse-checkout set --cone software configs data docs/audit
git -C "$audit_dir" checkout --detach "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
export MPLBACKEND=Agg
"$PY" -m py_compile software/tests/test_abbrescia_direct_plateau.py
timeout 120s "$PY" -m pytest -q software/tests/test_abbrescia_direct_plateau.py software/tests/test_abbrescia_hv_startup.py software/tests/test_abbrescia_measurement_support.py
git status --short
```

If tests pass, create this runner at "$run_root/direct_cycle.py" outside Git. Uses one matched point per invocation and the actual production store and normal specific analyzer. Explicitly label the diagnostic physical model, update fixed parameters and resolved numerical metadata, set schedule on plan, retain original recording requests. Use new empty output roots. Compare actual stored 999 s active gap/current with RPC-022 seeded plateau; additionally report analyzer footprint mean separately, since it is not identical to active-area mean. Read actual terminal current via independent edge DC balance at 999 s and confirm late plateau stability where possible. Exact same direct mesh expected, verify material map.

```python
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import sys
import time
import numpy as np
from mrpc_sim.proposal.plan import build_proposal_plan, numerical_policy_from_config
from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_sim.shared.operations import OperationEvent, OperationSchedule
from mrpc_sim.shared.run_contracts import FixedTimeStop
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian_edge_balance
from mrpc_analysis.shared.derived_point import _evaluate_state
from mrpc_analysis.specific.abbrescia_alice.analyze_campaign import analyze

point_id, output = sys.argv[1:]
root = Path(output).resolve()
assert not root.exists()
plan = build_proposal_plan(Path("configs/specific/proposals"), "abbrescia_alice",
    abstract_experiment_ids={"reference_geometry"}, dimensions={"2D"})
native = next(p for p in plan.region.points if p.point_id == point_id)
cfg = deepcopy(native.cfg)
cfg["hv_feed"] = None
rho = 6.25e10
p = replace(native, cfg=cfg, rho_ohm_cm=rho,
    label=native.label+" (diagnostic direct-electrode gradual cycle)")
def ramp(start,key,up,n=100,duration=10.):
    events = []
    for k in range(1,n+1):
        u = k/n
        s = 3*u*u - 2*u*u*u
        events.append(OperationEvent(start+duration*u,**{key:s if up else 1.-s}))
    return tuple(events)
schedule = OperationSchedule(initial_hv_scale=0.,initial_flux_scale=0.,
    events=ramp(10.,"hv_scale",True)+ramp(100.,"flux_scale",True)
    +ramp(1000.,"flux_scale",False)+ramp(10000.,"hv_scale",False))
meta = deepcopy(dict(plan.region.metadata))
for key in ("fixed_experiments","dimensions_by_point"):
    meta[key] = {point_id:meta[key][point_id]}
meta["diagnostic_model"] = "direct electrodes; literature effective rho; smoothstep staircase"
parameters = dict(plan.fixed_experiment_parameters[point_id])
parameters["rho_ohm_cm"] = rho
plan = replace(plan, region=replace(plan.region,points=(p,),metadata=meta),
    fixed_experiment_parameters={point_id:parameters},
    numerical_policy={point_id:numerical_policy_from_config(cfg,dimension=p.dimension)},
    operation_schedule={point_id:schedule},stop_policy=FixedTimeStop(11000.))
print(json.dumps({"point":point_id,"parameters":parameters,"cfg":cfg,
    "schedule":schedule.as_dict(),"diagnostic":meta["diagnostic_model"]},default=str),flush=True)
start = time.perf_counter()
result = execute_proposal_to_store(plan,root,recording_policy=plan.recording_policy)
print("simulation_wall_s",time.perf_counter()-start,"completed",result.completed,flush=True)
assert result.completed
point_dir = root/"points"/point_id
manifest = json.loads((point_dir/"manifest.json").read_text())
print("execution",json.dumps(manifest["execution"],default=str),flush=True)
model = build_model(p)
model.apply_operations(hv_scale=1.,flux_scale=1.)
with np.load(point_dir/"snapshots.npz") as raw:
    idx = np.flatnonzero(raw["time_s"] == 999.)
    assert idx.size == 1
    V = raw["potential_V"][idx[0]]
np.testing.assert_allclose(V[model.fixed_idx],model.fixed_V,rtol=0.,atol=1e-8)
state,_ = _evaluate_state(model,V,"2D")
w = state["active_source_area_m2"]
mask = w>0
I = state["deposition_current_A"]
balance = laplacian_edge_balance(model.G,V)-I
terminal = balance[model.fixed_idx]
print(json.dumps({"N":model.N,"conductivities_S_m":np.unique(model.sigma_elem).tolist(),
    "active_gap_V":float(np.average(np.abs(state["gap_effective_fields_V_m"])[mask],weights=w[mask])*model.gap),
    "active_j_nA_cm2":float(np.average(np.abs(state["gap_current_density_A_cm2"])[mask],weights=w[mask])*1e9),
    "net_deposition_A":float(I.sum()),"positive_deposition_A":float(I[I>0].sum()),
    "stationary_edge_residual_A":float(np.max(np.abs(balance[model.free_idx]))),
    "terminal_DC_sum_A":float(terminal.sum()),
    "positive_terminal_DC_A":float(terminal[model.fixed_V>0].sum())}),flush=True)
print("specific_analysis",analyze(root,"2D"),flush=True)
```

Run low once, then held-out once only if low simulation and analysis complete. Separate output roots avoid timing-log collision. 240 s per case, no retries. If execution succeeds but analysis fails, retain completed stores and distinguish that outcome; do not repair locally. Normal orchestration analysis may be invoked once on completed store with 120 s bound if desired and resources permit (no duplicate full analysis if already sufficient).

```bash
timeout 240s "$PY" "$run_root/direct_cycle.py" reference_geometry__p0001 "$run_root/low/run" >"$run_root/low.log" 2>&1
# If low completed:
timeout 240s "$PY" "$run_root/direct_cycle.py" reference_geometry__p0007 "$run_root/high/run" >"$run_root/high.log" 2>&1
git status --short
```

Acceptance: new tests pass, report actual end time/steps/stop reason, all four staircase transition endpoints and applied events, temporal failures if any, actual 999 s snapshot observables and independent DC residual (not dynamic charge-balance certificate), compare to RPC-022 and experimental references, actual stored manifest/CSV results and wall times. No physical equivalence to original local-contact finite feed; no measurement-based ramp duration; no new solver or production configs. Record actual failure or timeout and preserve evidence. If full cycle fails, seeded plateau remains valid. Do not automatically retry with altered settings.

Before publishing, fetch again and verify remote audit HEAD still equals head_sha. If advanced unexpectedly, preserve evidence locally, stop without pushing. Otherwise ensure clean detached audit checkout before evidence, stage only docs/audit/RPC-023.md and CONTINUATION.md, review staged diff, commit "Validate Abbrescia direct-electrode plateau and full cycle on manzanita", and push via git push origin HEAD:refs/heads/audit/rpc-eqs-scientific (normal fast-forward only). Record EXECUTED or BLOCKED and return ownership to ChatGPT even on failure. Verify remote HEAD with git ls-remote; record observed CI if available. After publishing, tell user to enter continue in ChatGPT, not again in Codex.

## RPC-023 local execution handover (2026-12-07)

Starting and tested audit head was `f2b9ddff4f09573def0695613e38aaa1d8ab9181`; this was the remote head before evidence publication. Local `py_compile` passed. The focused set `test_abbrescia_direct_plateau.py`, `test_abbrescia_hv_startup.py`, and `test_abbrescia_measurement_support.py` passed: 8 tests in 48.91 s with four retained charge-closure endpoint-extension warnings. Both EQS regression workflow runs on the tested head (47846335242, 47846317959) completed successfully.

The production run/store/analysis path completed the p0001 direct-electrode full cycle: exit 0, 11000 s fixed endpoint, 2010 supersteps, 400 scheduled ramp events, simulation runtime 224.143 s. The actual persisted 999 s active-area observables reproduce RPC-022's seeded plateau (gap-voltage delta `−2.9e-11 V`; current unchanged to shown precision). The standard Abbrescia analyzer wrote a CSV and comparison artifacts; its footprint mean voltage is 9795.977362 V, separate from active-area mean 9795.527336 V. The 999-to-1000 s max potential change is `1.05e-6 V`; 1001 s is during flux ramp-down. Independent free-node edge residual is `2.79e-16 A`, terminal DC sum `−1.72e-19 A`.

Conditional p0007 full cycle was attempted once and hit the prescribed 240 s timeout (exit 124). It produced no point store, snapshot, execution result, or analysis; only the region manifest and log are retained. The RPC-022 seeded p0007 plateau remains valid. No retries, source edits, or tolerance changes. Detailed metrics, CSV values, hashes and artifact paths are in `docs/audit/RPC-023.md` and `/tmp/rpc-eqs-rpc023-runs`.

**Packet status: EXECUTED. Next responsible agent: CHATGPT.** Review p0001's full-cycle reproducibility and p0007's bounded timeout. No local rerun is authorized by this completed packet.


## RPC-024: review RPC-023 and extract existing performance evidence

ChatGPT reviewed evidence commit 68ca68ea043e4e838f05ad77fb84e70651bfb5f9: only CONTINUATION.md and docs/audit/RPC-023.md changed. Push CI 47849318513 completed/success; PR CI 47849338830: completed/success at review. Source test CI verified previously: 465 passed, 4 expected gap-table extrapolation warnings. Local 8 focused tests passed. p0001 full cycle reached 11000 s with 2010 supersteps and 400 events in 224.143 s, using unseeded zero HV/flux initial state and standard persistence/analysis. At 999 s, active gap 9795.527336489515 V and current 3.23785111725901 nA/cm2 reproduce RPC-022. Free edge DC residual 2.788342641e-16 A, terminal sum -1.717044972e-19 A. The 999-to-1000 s potential change is 1.048886e-6 V. Footprint mean 9795.977362499094 V and center 9795.412764675659 V are distinct observables. p0007 timed out at 240 s, no completed point store; this is not evidence of divergence or equilibrium. No measured switching response, high-rate full-cycle validation, or native routing equivalence established. No permanent proposal change authorized. Do not reinterpret anchor agreement as independent experimental prediction.

Code inspection: proposal/run.py writes root.parent/metadata/execution_timing.csv for each point, including before persistence; storage/timing_log.py flushes every 64 rows, so an externally killed process can retain most timing rows without a point store or final summary (tail may be missing). simulation.py logs solver_attempt (start time, dt, status, implicit_solve_s, field_update_s, normalized errors, iteration data), operation_update, recording and persistence events. Each scheduled operation resets dt to configured initial value. Step doubling invokes three implicit advances per attempt. Thus the 400 diagnostic staircase events may contribute to runtime, but this is a hypothesis, not a measured bottleneck. Read the actual logs before optimization, or authorizing a fresh bounded run. No new instrumentation or solver changes justified yet.

## Historical local execution packet RPC-024
Status: EXECUTED (2026-12-07). Source checkpoint `f2b9ddff4f09573def0695613e38aaa1d8ab9181`; handover checkpoint before execution `345ee45765c771b17e32c1d7526bc7869762d39a`. Read-only timing/artifact investigation only; no simulations, source/test/config changes, or writes to RPC-023 outputs. See [docs/audit/RPC-024.md](docs/audit/RPC-024.md) for measurements and preserved paths. Next responsible agent: CHATGPT.

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short --branch
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor 68ca68ea043e4e838f05ad77fb84e70651bfb5f9 "$head_sha"
git diff --name-only 68ca68ea043e4e838f05ad77fb84e70651bfb5f9 "$head_sha"
# Only CONTINUATION.md allowed beyond evidence checkpoint.
PY="$PWD/.venv/bin/python"
test -x "$PY"
audit_dir=$(mktemp -d)
git worktree add --detach --no-checkout "$audit_dir" "$head_sha"
git -C "$audit_dir" sparse-checkout set --cone software configs data docs/audit
git -C "$audit_dir" checkout --detach "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
export MPLBACKEND=Agg
ls -lh /tmp/rpc-eqs-rpc023-runs/{low,high}/metadata/execution_timing.csv
```

If available, read both existing timing CSVs using csv.DictReader or pandas. No in-place edits. Use bounded read-only analysis (120 s total; no new solver advance, no invocation of execute_proposal_to_store). Inspect columns, actual event/status counts, source revision/digest, last complete row, file sizes and SHA-256. Ignore malformed/truncated tail rows explicitly and report count. No fabricated zero metrics for missing values. Summarize:
- Each point: accepted/rejected solver_attempt counts by status, dt min/median/max, elapsed time sum and median/p95 per attempt, implicit solve time and field update time sums, actual nonlinear iteration totals where present, peak RSS. Use solver_attempt rows only for attempt totals, not profile summary; do not sum overlapping parent/child timers. Separately report operation_update elapsed time, counts, recording and persistence elapsed time by actual event names. Report point_total if present. Explain unaccounted overhead and partial logs.
- Phase table using attempt start time: [0,10), [10,20), [20,100), [100,110), [110,1000), [1000,1010), [1010,10000), [10000,10010), [10010,11000]. For each phase show accepted steps, rejected status counts, sum attempt elapsed, operation update count/time, min and median accepted dt. Flag boundary rows and partial coverage. For accepted attempts estimate latest reached simulated time as max(start + dt), not last log timestamp; not a durable completed state or guarantee of actual process termination time.
- Compare low and high costs over the shared completed time interval only, using attempt-end cutoff (include completed attempts up to common reached time; report partial last phase separately). Identify whether timeout reflects progress through normal steps, unusually small dt, repeated temporal/field/solver rejections, costly nonlinear work, or other evidence. If timing insufficient, say so. No speculation presented as diagnosis. Do not infer completion from an estimated time.
- Read low/run/points/reference_geometry__p0001/{manifest.json,snapshots.npz,history.npz} and existing analyzer CSV, if present. Verify recorded hashes against RPC-023 evidence (report any discrepancy). Report actual keys, time coverage, finite values, actual 0 and final states where stored. From existing snapshots only (no evolution), reconstruct signed/absolute active-area mean gap voltage and current using the existing packet's copied direct model (hv_feed=None, rho=6.25e10 ohm cm), applying setpoints appropriate to snapshot timestamps from the stored schedule. If rebuilding or operation semantics uncertain, report raw snapshot nodal extrema, time and terminal levels instead. Check stored zero-HV state and post-switch-off residual voltage; nonzero interior potentials can reflect residual charge, not automatically a failure. Do not impose a new final-zero criterion or claim a dynamic conservation certificate. Report snapshot times actually available and distinguish pre/post-event semantics if known. No rerun or overwrite of analyzer products. Preserve raw local artifacts.

Suggested command: create a temporary analysis script outside Git, run with `timeout 120s "$PY" /tmp/<unique-rpc024-script>.py`, save summaries in a new temporary directory. If any inputs are unavailable or time bound exceeded, record partial evidence and return to ChatGPT. Report exact commands and paths, environment, assumptions, and limitations in docs/audit/RPC-024.md. Before publication fetch and confirm remote unchanged; commit only allowed files and push normal fast-forward to audit branch. Update top-level next owner and active packet to EXECUTED or BLOCKED and CHATGPT, verify remote HEAD and record observed CI. Do not run any other packet. Ask user to enter continue in ChatGPT.

## RPC-024 local execution handover (2026-12-07)

Starting audit head was `345ee45765c771b17e32c1d7526bc7869762d39a`; remote remained unchanged through evidence preparation. Existing timing CSVs and p0001 artifacts were available and all four point payload hashes matched the RPC-023 manifest/evidence. The read-only analysis completed with exit 0 within 120 s. No simulation or source/test/config operation was run.

Low p0001 timing file: 4828 valid rows, zero malformed; 2010 accepted attempts and no rejected statuses; `dt` min/median/max 0.01/0.02/500 s; attempt elapsed sum 215.995 s, median/p95 0.02937/0.28004 s; implicit solve sum 215.710 s; 4864 inner nonlinear iterations; point total 224.079 s. High p0007 partial timing file: 4088 valid rows, zero malformed; 1694 accepted attempts and no rejected statuses observed; latest accepted attempt end estimate 10004.83 s; no completion/persistence/point-total events. It advanced normally into the HV-off staircase before the 240 s timeout. Over the common interval both have 1694 accepted attempts and identical `dt` min/median/max, but p0007 attempt time is 27.071 s (12.99%) higher. Flux-off phase [1000,1010) costs 117.323 s for p0007 and 89.894 s for p0001 on 397 accepted steps each. Logged operation updates total about 1.1–1.45 s; measured timing does not establish a definitive computational root cause.

Stored p0001 history starts at an identically zero 0 s state and reaches 11000 s; snapshot times are 10, 100, 999, 1000, 1001, 9999, 10000, 10001, 11000 s. Final history/state/snapshot agree exactly, fixed electrodes are zero, and interior final potential is approximately ±0.01121 V. This is retained state after switch-off, not an imposed zero criterion. At 999 s the reconstructed active-area mean gap/current are 9795.527336 V and 3.237851 nA/cm²; stationary free-node edge residual is `2.79e-16 A`. This is not a dynamic conservation certificate. Full phase tables, event timings, snapshot setpoint replay and artifact hashes are in `docs/audit/RPC-024.md`.

**Packet status: EXECUTED. Next responsible agent: CHATGPT.** Review the measured phase costs and decide the next bounded action. No solver change or new simulation is justified or authorized by this artifact-only packet.

Next ChatGPT decision: assess performance from measured data, then choose the smallest justified practical step. A separate named direct-electrode permanent proposal remains recommended but requires explicit user authorization. If no meaningful timing bottleneck is demonstrated, avoid new solver complexity. Return to finite-spacer/production validation and cumulative review as appropriate.


## RPC-025: review performance evidence and complete the held-out full cycle
ChatGPT reviewed RPC-024 evidence commit f13204a6ff401abc793c0c941470eb167a635bba; only CONTINUATION.md and docs/audit/RPC-024.md changed. Push CI 47853949437 and PR CI 47853975219 both completed/success. Source regression remains the previously verified 465 passed, 4 expected closure-domain warnings. No solver changes in RPC-024.

RPC-024 demonstrates that the previous high-rate external timeout is a budget limitation with normal recorded progress, not evidence of nonlinear divergence. Both timing logs are integrity-checked, the high log is partial with a possibly unflushed tail. Its last accepted end estimate is 10004.83 s, after the full irradiation plateau and flux-off ramp, with 1694 accepted steps and no observed rejections. Common interval low/high attempt costs 208.385/235.456 s (12.99% higher for high); same accepted count, dt range and recorded nested nonlinear iteration total. Low total attempt 215.995 s, implicit solve 215.710 s, flux-on 92.584 s and flux-off 89.894 s (84.48% combined). High flux-on/off costs 91.004/117.323 s. Operation updates only 1.447/1.079 s in retained logs. No measured justification for a more elaborate solver, changed tolerances, modified switching schedule or speculative optimization. Per-attempt cost difference is not diagnosed and may reflect runtime variability. Low persisted final electrodes are zero and interior extrema approximately +/-0.01121 V, consistent with retained charge; final state/history/snapshot identical, all finite; not a dynamic conservation proof.

One new 360 s outer timeout is authorized for the unchanged high-rate diagnostic because the previous 240 s execution already made normal progress into the final HV ramp. This is a bounded validation-budget decision based on measured evidence, not a numerical tolerance change, predicted completion guarantee or permission for indefinite retries. Keep exactly the prior 400 smoothstep events and all original recording/analysis requests. No coarser switching, seed, altered empirical charge, conductivities, timestep or solver controls. No native-feed retry or low-rate repeat. Permanent named proposal still requires user authorization. Direct-electrode physical validation is not copper-feed equivalence or validation of the experimental switching waveform.

## Historical local execution packet RPC-025
Status: EXECUTED (2026-12-07). Starting audit head `a990d0c0e3c8dd8fdccbd1f2c1fb7a5e135c7264`; tested the same code head. Single authorized RPC-023 p0007 runner invocation completed with exit 0 in 207.377 s, including analysis. See [docs/audit/RPC-025.md](docs/audit/RPC-025.md) for command, numerical evidence, timings, artifact paths and hashes. Only this report and this handover were changed. Next responsible agent: CHATGPT.

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short --branch
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor f13204a6ff401abc793c0c941470eb167a635bba "$head_sha"
git diff --name-only f13204a6ff401abc793c0c941470eb167a635bba "$head_sha"
# Only CONTINUATION.md allowed beyond evidence checkpoint.
PY="$PWD/.venv/bin/python"
test -x "$PY"
df -h /tmp "$PWD"
audit_dir=$(mktemp -d)
run_root=$(mktemp -d)
git worktree add --detach --no-checkout "$audit_dir" "$head_sha"
git -C "$audit_dir" sparse-checkout set --cone software configs data docs/audit
git -C "$audit_dir" checkout --detach "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
export MPLBACKEND=Agg
runner=/tmp/rpc-eqs-rpc023-runs/direct_cycle.py
test -f "$runner"
sha256sum "$runner"
# Inspect runner against historical RPC-023 packet in CONTINUATION.md.
# If missing or materially different, STOP and report BLOCKED. Do not improvise.
# Verify original full schedule, rho, direct electrodes, point ID, fixed endpoint,
# normal store and analyzer, no seed, and no new solver controls.
timeout 360s "$PY" "$runner" reference_geometry__p0007 "$run_root/high/run" >"$run_root/high.log" 2>&1
# Record actual exit status immediately; inspect output even on failure.
git status --short
```

Record actual exit code, wall time, source revision/digest, runner SHA, environment, new artifact paths and hashes, stop reason, end time, mesh/material map, accepted steps and all operation endpoints/events if complete. Inspect existing timing CSV at "$run_root/high/metadata/execution_timing.csv" whether completed or timed out. If complete, compare attempt count and phase costs with original high partial log over shared interval; report any numerical/step differences without attributing uncontrolled timing variation to physics. If timeout, report latest retained accepted end estimate, rejection counts and final log status with missing-tail caveat. Do not repeat the run. If simulation persists a completed point but analysis fails/times out, distinguish the two outcomes and retain the store, do not rerun or repair.

Acceptance for completed full cycle: fixed endpoint 11000 s, initial zero HV/flux, 400 scheduled events and all four transition endpoints, finite stored snapshots and final state, actual 999 s active-area gap and deposited current compared separately to RPC-022 high-rate seeded plateau (10051.967079 V and 12.083319 nA/cm2) and matched experimental values (10038.278730 V, 12.613750 nA/cm2). Historical planar prediction 10051.539509 V. Report differences explicitly; plateau regression allowance 1 V relative to historical planar prediction is not experimental uncertainty. Independently evaluate DC residual/terminal balance at 999 s, net deposition, positive terminal vs positive deposition and 999-to-1000 s voltage stability using stored states only. Report analyzer footprint and center metrics separately; no assumption that footprint equals active mean. For final state report actual electrode levels and interior extrema, finite history coverage, final snapshot/state consistency; do not require interior voltage exactly zero or call DC diagnostics dynamic charge conservation. Preserve expected 2 mm closure-domain warning, do not suppress. All read-only post-run inspection bounded by 120 s total; no new simulation calls.

Execution handover: complete run to 11000 s with 2010 supersteps, all 400 scheduled events and expected closure warning; exact command and quantitative results are in the linked RPC-025 report. No failed command or code change. Remote was unchanged at starting head before evidence publication. Next ChatGPT decision: review direct-cycle evidence, consider whether to request explicit approval for a separate permanent direct-electrode proposal, and choose subsequent representative spacer/production workflow validation. Avoid further performance machinery absent a reproducible practical defect. Do not merge to main.


## RPC-026: close direct-electrode Abbrescia diagnostic and validate existing fishing-line microgap proposal
ChatGPT reviewed RPC-025 evidence commit 4c0f8768d30777d837f6322ce1875d465b3cae49 and documentation head b196361b5b9150eb9def186865ce924ecd0089eb; only evidence and handover files changed. CI observed 47857797449: completed/success, 47857815760: completed/success, 47857922770: completed/success, 47857949504: completed/success. Previous source suite 465 passed with 4 retained expected closure-domain warnings. Both 4625-node unseeded direct cycles completed to 11000 s with 2010 accepted attempts, no recorded rejects, 400 events. Low/high active-area voltage 9795.527336/10051.967079 V and current 3.237851/12.083319 nA/cm2. High independent prediction relative to measured 10038.278729 V and 12.613750159 nA/cm2: +13.688350 V (+0.1364%) and -4.2052%. Seeded vs unseeded high voltage delta within 1.1e-11 V (not experimental uncertainty). High plateau DC free-node residual 2.28e-16 A, terminal sum -1.62e-20 A, net deposition 1.36e-20 A, 999-to-1000 s voltage excursion 1.622672e-6 V. Both final states have zero fixed electrodes and small nonzero interior potentials. Both stored full histories and analysis complete. High runtime 207.377 s versus original partial 240 s timeout; shared accepted sequence identical and prior/new shared attempt runtimes 235.456/193.006 s. Timing variation not a demonstrated algorithmic defect. Close this bounded direct-electrode objective; no solver optimization or repeat justified. No claim of dynamic conservation certification, measured switching waveform validation, closure validity beyond nominal 0.25 mm table, or equivalence to native finite copper feed. Permanent separate named direct proposal recommended but explicit user approval still needed. Do not edit any production proposal.

Next practical scientific investigation: existing microgap_field_redistribution proposal, local_domain_25um_clearance 2D. Actual config defines 0.25 mm gas gap, 0.225 mm nylon lower-contact line, 25 um nominal clearance, 0.35 mm glass, rho=1e12 ohm cm, 3000 V/gap, zero irradiation/zero avalanche closure; HV on at 10 s and off at 100 s; local DOMAIN and existing equilibrium-after-HV-off rule, maximum horizon 1000 s, original snapshots. This is a passive field-redistribution study, not experimental validation. Existing test_microgap_local.py tests a legacy isolated dielectric solver, not the current production geometry; do not treat its enhancement threshold as a production acceptance criterion. A local field maximum is mesh-dependent and may be affected by near-contact geometry. Element field magnitude and effective gap field are different observables; do not conflate. Establish native production evidence before comparing spacer shapes or changing geometry. Nominal reference E0=3000/0.00025=12e6 V/m; use only for normalization, not as measured far-field. No comparison to an unmatched disk or earlier historical plot.

## Historical local execution packet RPC-026
Status: EXECUTED (2026-12-07). Starting audit head `990a6646f630478ce205e0557a39c449caaf0c9e`; tested source revision is the same. One native 2D zero-rate fishing-line microgap point completed in 16.97 s, with early `equilibrium_after_hv_off` stop at 113.41 s, 846 accepted steps and no rejects. See [docs/audit/RPC-026.md](docs/audit/RPC-026.md) for exact command, field diagnostics, mesh, integrity and artifact details. Only this evidence report and handover are changed. Next responsible agent: CHATGPT.

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short --branch
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor b196361b5b9150eb9def186865ce924ecd0089eb "$head_sha"
git diff --name-only b196361b5b9150eb9def186865ce924ecd0089eb "$head_sha"
# Only CONTINUATION.md allowed beyond evidence checkpoint.
PY="$PWD/.venv/bin/python"
test -x "$PY"
df -h /tmp "$PWD"
audit_dir=$(mktemp -d)
run_root=$(mktemp -d)
git worktree add --detach --no-checkout "$audit_dir" "$head_sha"
git -C "$audit_dir" sparse-checkout set --cone software configs data docs/audit
git -C "$audit_dir" checkout --detach "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
export MPLBACKEND=Agg
```

Create runner "$run_root/microgap.py" outside Git. Uses native unchanged plan, common production analysis, actual stored state at 99 s (before HV-off). No extra evolution in analysis. If plan unexpectedly contains multiple points or wrong physical clearance, stop and record rather than override. The common derived product is distinct from any optional proposal-specific analysis.

```python
from pathlib import Path
import json
import sys
import time
import numpy as np
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d_geometry import REGION_GAS, REGION_SPACER
from mrpc_analysis.shared.derived_point import derive_proposal_run_outputs, _evaluate_state
from mrpc_analysis.shared.operating_state import restore_scales
root = Path(sys.argv[1]).resolve()
assert not root.exists()
plan = build_proposal_plan(Path("configs/specific/proposals"),
    "microgap_field_redistribution",
    abstract_experiment_ids={"local_domain_25um_clearance"}, dimensions={"2D"})
assert len(plan.region.points) == 1
p = plan.region.points[0]
params = dict(plan.fixed_experiment_parameters[p.point_id])
print(json.dumps({"point":p.point_id,"parameters":params,"cfg":p.cfg,
    "stop":str(plan.stop_policy),"recording":str(plan.recording_policy),
    "schedule":str(plan.operation_schedule)},default=str),flush=True)
assert float(params["fishing_line_diameter_mm"]) == 0.225
assert float(params["gap_mm"]) == 0.25
assert p.rate_hz_cm2 == 0 and p.spacer_shape == "fishing_line"
t = time.perf_counter()
result = execute_proposal_to_store(plan,root,recording_policy=plan.recording_policy)
print("executor_wall_s",time.perf_counter()-t,"completed",result.completed,flush=True)
assert result.completed
point_dir = root/"points"/p.point_id
manifest = json.loads((point_dir/"manifest.json").read_text())
print("execution",json.dumps(manifest["execution"],default=str),flush=True)
print("common_analysis",derive_proposal_run_outputs(root),flush=True)
with np.load(point_dir/"snapshots.npz",allow_pickle=False) as raw:
    idx = np.flatnonzero(raw["time_s"] == 99.)
    assert idx.size == 1
    V = raw["potential_V"][idx[0]]
model = build_model(p)
restore_scales(model,(1.,0.))
assert np.isfinite(V).all()
np.testing.assert_allclose(V[model.fixed_idx],model.fixed_V,atol=1e-8,rtol=0.)
state,_ = _evaluate_state(model,V,"2D")
E = state["element_E_magnitude_V_m"]
gas = model.region_elem == REGION_GAS
spacer = model.region_elem == REGION_SPACER
assert E.shape == gas.shape and gas.any() and spacer.any()
assert np.isfinite(E).all()
E0 = 12e6
print(json.dumps({"N":model.N,"gas_cells":int(gas.sum()),
    "spacer_cells":int(spacer.sum()),
    "gas_E_over_nominal_max":float(E[gas].max()/E0),
    "gas_E_over_nominal_cell_quantiles":(np.quantile(E[gas],[.5,.9,.99])/E0).tolist(),
    "max_abs_deposition_A":float(np.max(np.abs(state["deposition_current_A"]))),
    "fixed_voltage_min_max":[float(model.fixed_V.min()),float(model.fixed_V.max())]}),flush=True)
```

```bash
timeout 240s "$PY" "$run_root/microgap.py" "$run_root/local/run" >"$run_root/local.log" 2>&1
# Record actual exit status immediately; inspect preserved outputs even if failed.
git status --short
```

Report exact commands, environment, hashes, source revision/digest, resolved geometry/DOMAIN bounds, material and gap maps, mesh spacings including clearance resolution, native schedule and applied events, completion/stop reason/end time, accepted/rejected steps and phase costs. Check actual recorded final time (equilibrium early stop permitted by native configuration, do not require exactly 1000 s). Verify finite stored history/snapshots, raw payload integrity and derived provenance; record initial/final electrode values and zero source (exact zero expected from zero closure/flux). At 99 s report gas-cell field quantiles (explicitly unweighted cell statistics), max, location of peak from actual cell centers and material/gap classification; if feasible report volume/area-weighted gas mean and a defined away-from-spacer reference using physical distance and actual mesh coordinates, not arbitrary column indices. Describe whether local DOMAIN truncation and mesh resolve the nominal 25 um clearance; no claim of continuum-converged maximum. If shape/coordinate semantics uncertain, report raw maps and extrema only. No claim that a high local field predicts gain or breakdown. If solver or analysis fails, report exact stage/exception and partial timing evidence; do not repair or change settings locally. If runner assertions fail after simulation/analysis completed, distinguish completed store from diagnostic failure. No retries. Do not require comparison to legacy enhancement threshold or assume no exterior-field influence. After review, choose matched geometry or refinement only if justified.

Execution handover: the single native run and common analysis completed. At 99 s, gas-field p50/p90/p99 were 11.9997/14.4765/27.9797 MV/m and maximum 30.6556 MV/m at (0.75625, 0.578125) mm; this local maximum is mesh-dependent and not a gain or breakdown prediction. Payload and derived provenance checks passed. The first shell redirection failed before Python because the temporary output parent did not exist; after creating the directory, the one authorized simulation invocation completed normally. The original main checkout's 177 pre-existing deletions and two stashes remain untouched. No source or production configuration changes. Next ChatGPT decision: review this native baseline and decide whether a matched geometry or refinement is justified before any comparison. Do not treat legacy thresholds as acceptance criteria, do not claim continuum convergence, and do not merge to main.


## RPC-027: user-authorized permanent direct-electrode Abbrescia proposal
RPC-026 evidence reviewed at 4132266721369bb7ac5aa83df027572a2b9d7790; only CONTINUATION.md and docs/audit/RPC-026.md changed. CI 47860265238 and 47860282270 completed/success. Native local 25 um clearance model completed at 113.41 s, 3445 nodes, 846 accepted steps, zero rejects and zero deposition; gas-field max 30.6556 MV/m at (0.75625,0.578125) mm, nominal E0 12 MV/m, gas area weighted mean 12.5589 MV/m, away-from-spacer mean 12.0069 MV/m; four clearance cells, domain truncation and peak not convergence-certified. No repeat until after this proposal task. Original dirty main checkout remains untouched.

User authorized permanent separate direct model (PR #34 comment 7487572964). Implemented new active proposal `abbrescia_alice_direct_electrode` using coupled axes (only matched ABS=10 and 2.2) and inherited native physical/computational setups with null feed and 400 explicit events. Original proposal unchanged. New IDs p0001/p0002 map to native p0001/p0007. Analyzer uses region proposal_id rather than hardcoded native identifier; legacy manifest fallback retained. Same constant charge table, measurement support, footprint/center comparison and plotting. Direct summary distinguishes 899 s after ramp onset from 889 s at full flux; no experimental switching claim. Added resolved equivalence test and synthetic analyzer identity test. No solver changes. Validate CI and local native proposal, do not treat code inspection as executed validation.

## Historical local execution packet RPC-027
Status: BLOCKED (2026-12-07) by known CI failure. Source checkpoint `e6ffdd8fc366a00e27fb74a985a23927b8a88877`; parent `4132266721369bb7ac5aa83df027572a2b9d7790`. Both CI runs `47861917674` (push) and `47861934636` (PR) failed. Full-suite output: 466 passed, 1 failed, 4 expected warnings. Failing test: `test_direct_proposal_matches_validated_model_and_schedule`, asserting equality of the proposal's post-HV-off equilibrium criteria with expected `None` values. Following the packet's stop condition, local py_compile, focused tests and native simulation were not run. No source/config/test files changed locally. Evidence: [docs/audit/RPC-027.md](docs/audit/RPC-027.md). Next responsible agent: CHATGPT.

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short --branch
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor 4132266721369bb7ac5aa83df027572a2b9d7790 "$head_sha"
git diff --name-only 4132266721369bb7ac5aa83df027572a2b9d7790 "$head_sha"
PY="$PWD/.venv/bin/python"
test -x "$PY"
df -h /tmp "$PWD"
audit_dir=$(mktemp -d)
run_root=$(mktemp -d)
git worktree add --detach --no-checkout "$audit_dir" "$head_sha"
git -C "$audit_dir" sparse-checkout set --cone software configs data docs/audit
git -C "$audit_dir" checkout --detach "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
export MPLBACKEND=Agg
"$PY" -m py_compile software/src/mrpc_analysis/specific/abbrescia_alice/analyze_campaign.py software/tests/test_abbrescia_direct_proposal.py software/tests/test_abbrescia_measurement_support.py
timeout 150s "$PY" -m pytest -q software/tests/test_abbrescia_direct_proposal.py software/tests/test_abbrescia_direct_plateau.py software/tests/test_abbrescia_measurement_support.py software/tests/test_abbrescia_hv_startup.py
```

If focused tests pass and CI not known failed, execute new proposal natively without plan mutations, both points in one isolated run, max 720 s including specific analysis; one invocation only. The previous runs are already physically validated, this checks declarative production reproducibility, metadata and paired point identity. Create temporary runner outside repo:
```python
from pathlib import Path
import sys
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_analysis.specific.abbrescia_alice.analyze_campaign import analyze
root = Path(sys.argv[1]).resolve()
assert not root.exists()
plan = build_proposal_plan(Path("configs/specific/proposals"), "abbrescia_alice_direct_electrode")
assert len(plan.region.points) == 2
result = execute_proposal_to_store(plan, root, recording_policy=plan.recording_policy)
assert result.completed
print(analyze(root, "2D"), flush=True)
```
```bash
timeout 720s "$PY" "$run_root/direct_production.py" "$run_root/run" >"$run_root/production.log" 2>&1
# Record actual exit status immediately, inspect completed/partial artifacts.
```

Local validation handover: BLOCKED on the known CI failure; no local compile, focused test, or native run was launched. The only observed failure is the exact schedule-equivalence assertion documented in the linked report. The main checkout's existing changes and stashes remain preserved. ChatGPT must review the source/test discrepancy and publish a new checkpoint before local validation resumes. Do not repair or weaken tests locally, do not retry RPC-027, and do not merge to main.


## RPC-028: correct direct proposal inheritance, preserve exact schedule regression
Reviewed RPC-027 evidence commit abfaed94dd4668608ef2b447fc98129b0ecb6faf (CONTINUATION.md and docs/audit/RPC-027.md only). Source CI runs 47861917674 and 47861934636 failed, PR job 146778037494 log independently retrieved: 466 passed, 1 failed, 4 expected warnings in 57.35 s. Evidence CI 47862674005 and 47862693924 also failed on same code. No local compilation/tests/simulation ran. This is a real configuration defect, not test weakness. Deep merge in shared/config.py retains external_feed_base physical_program.equilibrium_hv_off (100 s, 0.005), and computational stopping.after_hv_off_equilibrium (100 s, 0.005, min_time 100 s); plan.py injects latter into schedule. RPC-023/025 supplied explicit OperationSchedule without either. Native configured equilibrium policies can trigger early HV off and early stop. Exact schedule equivalence must remain. Correction only in authorized new proposal: physical null equilibrium_hv_off and equilibrium_stop_after_hv_off; new computational child inherits exact native reference computational setup, sets stopping.after_hv_off_equilibrium null; new proposal points to child. No solver, native proposal, physical geometry, material, closure, numerical tolerance or event changes. Regression expected config accounts only for this intentional inactive computational stop override; keeps exact equality of schedule against independent 400-event reference and asserts native criteria remain active. New explicit null assertions on resolved config and schedule. User approval remains PR #34 comment 7487572964.

## Historical local execution packet RPC-028
Status: EXECUTED (2026-12-07). Starting audit head `2fab993ab03114994d0a2fd09745d3a345c2c50a`. The authorized compile check and focused tests passed; the single native run completed both points at 11000 s with 2010 accepted steps and no rejections per point, and the analyzer completed. See [docs/audit/RPC-028.md](docs/audit/RPC-028.md) for numerical results, integrity checks, timings, artifacts and limitations. Only the evidence report and this handover were changed locally. Next responsible agent: CHATGPT.

Before launching, check new CI status. If known failed, report BLOCKED including exact failing assertion/log and skip local simulation. Run RPC-027 py_compile and focused pytest (150 s). If tests pass and CI not known failed, run exactly the historical RPC-027 unmodified native production runner for both new proposal points with 720 s total outer bound. Ensure output directory does not exist and log parent exists. Verify fixed time stop at 11000 s for each, exactly 400 applied scheduled events (no equilibrium-triggered events), initial zero HV/flux, original snapshots including 11000 s; report actual accepted steps, timing, payload integrity, analyzer identity and measured comparison. Preserve expected 2 mm closure-domain warning. Compare 999 s active-area plateau against RPC-023/025 as described in RPC-027; post-run read-only inspection max 120 s total. No extra solver invocations or retries. If any test/command fails or timeout occurs, report exact stage, exit and partial evidence. No configuration edits or tests weakened. If CI passes and run completes, record full results; source CI should now contain 467 tests, actual count authoritative.

Execution handover: both direct-electrode proposal points reproduced the RPC-023/025 finite-mesh active-area plateaus from stored 999 s states. The specific analyzer resolved both proposal IDs and both measurement comparisons; full flux duration is 889 s. Payload hashes, finite histories and final-state/snapshot consistency passed. The 2 mm charge-closure endpoint-extension warning was retained. No source, tests, solver settings or configurations changed locally. Next ChatGPT decision: review RPC-028 and continue the audit; later priority is microgap spatial refinement followed by a matched spacer comparison. Do not infer uncertainty, dynamic-conservation certification, measured switching behavior, or copper-feed equivalence. Do not merge to main.


## RPC-029: close permanent Abbrescia proposal validation; first controlled microgap refinement
ChatGPT reviewed RPC-028 evidence commit 6d4ea55c194c9f56b1f2f63840fff946815e9677; only CONTINUATION.md and docs/audit/RPC-028.md changed. Source CI 47863400910 and 47863422496 both success; full suite 467 passed, four expected closure-domain warnings. Evidence CI 47867275263: completed/success, 47867299616: completed/success. Local compile and 10 focused tests passed. Native direct-electrode proposal completed both matched points in 177.894/193.773 s point_total with 2010 accepted attempts, zero rejects, 400 scheduled events and fixed 11000 s endpoint each; all payloads verified, finite history and exact final state consistency. At 999 s active means 9795.527336/10051.967079 V and 3.237851/12.083319 nA/cm2 reproduce RPC-023/025. High independent prediction measured difference +13.688350 V (+0.13636%), -4.2052% current. Native analyzer identity correct, both within support, full flux duration 889 s. Two read-only inspection script errors (stdlib inspect shadowing and nonexistent spec attribute) corrected without rerunning or mutating artifacts. Close authorized permanent proposal task; no further Abbrescia repeat or solver changes. Original finite-feed remains unresolved; no equivalence claim, uncertainty estimate, measured switching protocol or dynamic conservation certificate. No merge authorized.

RPC-026 passive local 25 um clearance baseline: 3445 nodes, 846 accepted steps, zero rejects, completed at 113.41 s; at 99 s E0=12 MV/m, max gas element E=30.6556 MV/m, weighted mean 12.5589 MV/m, remote subset mean 12.0069 MV/m, clearance four cells. Domain x [0.25,1.25] mm, z [-0.10,1.05] mm; filament nominal center x=0.75 mm and top z=0.575 mm. Need test sensitivity to spatial discretization before comparing shapes. Refine five actual temporal2d.mesh spacing controls by factor 2 (x_fine_dx_mm, x_medium_dx_mm, x_coarse_dx_mm, z_gap_dz_mm, z_glass_dz_mm). Keep halfwidths, physical WORLD/DOMAIN, exterior mesh settings, rasterization/material rules, physical program, temporal controller and other config unchanged. This is detector-mesh refinement, not uniform global h-halving; feature-aligned nodes and exterior spacing may not scale exactly. Report actual resolved meshes and effective clearance cells; two meshes cannot establish convergence order or certify continuum peak. Avoid altering production proposals. Use common physical integration regions, not a changing mesh-dependent gas-cell-center distance subset alone. Since gas material classification is rasterized, record gas/spacer represented cross-section and use area-weighted observables. Do not equate p99 unweighted cell quantile with a physical area quantile. Fixed region above filament top [0.725,0.775] x [0.575,0.600] mm is an a priori descriptive diagnostic region; use overlap of rectangular gas elements with it. Fixed away region x<=0.45 or x>=1.05 mm within gas; same physical cut on both meshes, note differing from RPC-026 nearest-spacer-cell-center reference. E magnitude is cell-centered approximation; finite region averages more interpretable than single-cell maximum; no gain/breakdown claims.

## Historical local execution packet RPC-029
Status: EXECUTED (2026-12-07). Tested source checkpoint `100726c4f491395e7e9e980b9cc3bd0841d658a5`; owner CHATGPT. One refined native-derived 2D point completed from fresh output. Only permitted evidence documents changed. No second refinement, 3D or matched disk comparison was performed.

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short --branch
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor 6d4ea55c194c9f56b1f2f63840fff946815e9677 "$head_sha"
git diff --name-only 6d4ea55c194c9f56b1f2f63840fff946815e9677 "$head_sha"
# Only CONTINUATION.md allowed beyond evidence checkpoint.
PY="$PWD/.venv/bin/python"
test -x "$PY"
df -h /tmp "$PWD"
audit_dir=$(mktemp -d)
run_root=$(mktemp -d)
git worktree add --detach --no-checkout "$audit_dir" "$head_sha"
git -C "$audit_dir" sparse-checkout set --cone software configs data docs/audit
git -C "$audit_dir" checkout --detach "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
export MPLBACKEND=Agg
```

Create runner "$run_root/refine.py" outside Git. Only in-memory numerical overrides. Verify baseline stored raw hashes against RPC-026 and its point configuration before launch; check source digest unchanged or report BLOCKED. Note raw manifest cfg and resolved plan cfg may serialize tuples/lists differently; normalize JSON for equality. No reinterpreting a changed producing digest. The runner keeps numerical_policy consistent with overridden cfg and uses native schedule/stop/recording. Do not silently change other metadata or modify existing files.

```python
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import sys
import numpy as np
from mrpc_sim.proposal.plan import build_proposal_plan, numerical_policy_from_config
from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_sim.shared.payload_integrity import verify_point_payloads
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_analysis.shared.derived_point import derive_proposal_run_outputs
root = Path(sys.argv[1]).resolve()
assert not root.exists()
plan = build_proposal_plan(Path("configs/specific/proposals"),
    "microgap_field_redistribution",
    abstract_experiment_ids={"local_domain_25um_clearance"}, dimensions={"2D"})
assert len(plan.region.points) == 1
p = plan.region.points[0]
baseline = Path("/tmp/rpc-eqs-rpc026-runs/local/run/points") / p.point_id
m = json.loads((baseline/"manifest.json").read_text())
verify_point_payloads(baseline,m)
assert m["execution"]["completed"]
assert m["point"]["cfg"] == json.loads(json.dumps(p.cfg))
assert simulation_code_digest() == m["simulation_input_digest"]
cfg = deepcopy(p.cfg)
mesh = cfg["temporal2d"]["mesh"]
keys = ("x_fine_dx_mm","x_medium_dx_mm","x_coarse_dx_mm",
        "z_gap_dz_mm","z_glass_dz_mm")
for k in keys:
    mesh[k] = float(mesh[k]) / 2.
fine = replace(p,cfg=cfg)
policy = numerical_policy_from_config(cfg,dimension="2D")
refined = replace(plan,region=replace(plan.region,points=(fine,)),numerical_policy=policy)
print(json.dumps({"baseline":str(baseline),"point":p.point_id,
    "mesh_before":p.cfg["temporal2d"]["mesh"],"mesh_after":mesh,
    "schedule":str(plan.operation_schedule),"stop":str(plan.stop_policy)},default=str),flush=True)
result = execute_proposal_to_store(refined,root,recording_policy=refined.recording_policy)
assert result.completed
print("common_analysis",derive_proposal_run_outputs(root),flush=True)
```

```bash
timeout 240s "$PY" "$run_root/refine.py" "$run_root/fine/run" >"$run_root/refine.log" 2>&1
# Record exit code immediately. Inspect partial results if failed, no retry.
```

If complete, reconstruct both stored 99 s snapshots using their own manifest cfg and model (same code digest, no evolution). Validate raw hashes, derived provenance, stored mesh maps vs rebuilt, finite values, actual stop, events, zero deposition, initial/final electrode values, timing rows and counts. Use model.x,z and model.region_elem (REGION_GAS/REGION_SPACER), model.elem_area; restore_scales(model,(1.,0.)), _evaluate_state(model,V,"2D") for field magnitude. Verify shape and gas/spacer mask. Report actual nodal counts, spacing ranges, material area, exact nominal centerline clearance cells and whether rasterized spacer top matches nominal; note geometry/discretization error not isolated from field discretization. Use overlap weights for gas elements in fixed rectangle: wx=max(0,min(x_right,0.775e-3)-max(x_left,0.725e-3)), wz analogous [0.575e-3,0.600e-3], area=outer(wz,wx)*gas. Report area and area-weighted E magnitude and max in positive-overlap cells, not interpolated pointwise maxima. Away-region weights similarly union x<=0.45e-3 and x>=1.05e-3 clipped to mesh cells, full z; apply gas mask. Report weighted gas mean, weighted p50/p90/p99 (sort gas E, cumulative area, first E with cumulative >= fraction total), unweighted quantiles separately for comparison to RPC-026, peak coordinate and E/E0. Report each coarse/fine value and relative difference (fine-coarse)/coarse where defined, peak location displacement; no invented convergence order or acceptance threshold. If useful, compare 50 and 99 s fields within each mesh to assess temporal evolution, not proof of equilibrium. A changed early stop time is permitted by unchanged criterion; the 99 s time must be present. Any numerical/analysis failure should be reported with actual stage and partial evidence; no adjustment/retry. If baseline validation fails before execution, BLOCKED rather than recreate.

Execution handover: the one authorized in-memory refinement and common analysis completed successfully. The refined mesh has 12,423 nodes versus 3,445 baseline nodes; the gas area-weighted mean field at 99 s changed by +0.1391%, while area-weighted p99 changed by +3.1452% and the maximum gas-cell field by +4.6849%. The maximum moved approximately 0.2276 mm to a lower gap edge cell. Rasterized spacer area changed by about −0.39%, so geometry and field discretization effects are coupled. These two meshes do not establish convergence or a continuum peak. Full numerical evidence, commands and retained artifact paths are in [docs/audit/RPC-029.md](docs/audit/RPC-029.md). No source, tests, production configuration or raw result artifacts were modified. Next ChatGPT decision: assess sensitivity of integral and peak observables; choose further refinement or a domain-size check only if warranted, then consider a matched spacer comparison. No merge to main.


## RPC-030: CI review and controlled lateral-domain sensitivity
User reports repeated GitHub Actions failure email notifications. ChatGPT inspected actual latest 30 workflow runs for this RPC repository. Four failures, all older RPC-027 proposal/evidence commits e6ffdd8f and abfaed94 (push/PR pairs 47861917674/47861934636 and 47862674005/47862693924), caused by the previously corrected inherited equilibrium criteria. The ten newest runs all passed, including latest head daf557fed3b14b5d5e068787fec0f89fc1df8b95 (47870916317: completed/success, 47870933917: completed/success). Latest PR verify job 146809910913 log: 467 passed, 4 expected warnings in 28.66 s. Current regression is green. .github/workflows/physical-fast.yml triggers on push, pull_request and manual dispatch, so documentation handovers also duplicate CI; Abbrescia and Carboni heavy validation workflows are manual-dispatch only. Preserve current CI protections and failure visibility; no workflow changes or notification suppression. Minimize redundant handover commits (single evidence+handover commit per packet; do not make a follow-up commit solely to record CI status). When failure known, do not launch simulation. Distinguish older failures from current HEAD. No access to unrelated repositories in this review.

RPC-029 review: compared source 100726c4 to daf557fed3b14b5d5e068787fec0f89fc1df8b95; only CONTINUATION.md and docs/audit/RPC-029.md changed. Same producing simulation digest as RPC-026. One refined run completed 114 s with 847 accepted steps, zero rejected, 12423 nodes (123x101), eight nominal clearance cells, 148.345 s point_total. Baseline 3445 nodes, four cells, 846 accepted. At 99 s area-weighted gas mean 12.558850 ->12.576323 MV/m (+0.1391%), fixed near-top rectangle mean 29.923657->30.018992 (+0.3186%), fixed away mean 12.000143->12.000138 (-0.00004%), weighted p99 26.444555->27.276289 (+3.1452%), global max 30.655626->32.091821 (+4.6849%), peak moved from (0.75625,0.578125) to (0.778125,0.351563) mm near lower gas-gap edge. Rasterized spacer area 0.040000->0.039844 mm2; geometry and field discretization coupled. 50 to 99 s changes small, not equilibrium proof. Two meshes establish sensitivity only; do not extrapolate continuum maximum, convergence order, breakdown, gain, or measurement accuracy. Integral field metrics sufficiently stable to justify checking lateral DOMAIN sensitivity before more costly refinement. No third spatial mesh or solver modification in this packet.

Actual simulation_domain.py clips the solved WORLD and explicitly assigns natural_insulating outer boundary; omitted exterior is not included in the EQS problem. Test expanding x extent from 1.0 to 1.6 mm at unchanged center 0.75 mm, from x [0.25,1.25] to full configured WORLD x [-0.05,1.55] mm. Keep z/y bounds, geometry, material, refined five mesh controls, time integration and native schedule unchanged. This is a lateral-domain sensitivity test at fixed mesh *settings*, not necessarily identical cell axes; compare actual near-spacer axes and material maps before attributing differences solely to boundary placement. Full-world x does not remove all exterior-boundary assumptions. Compare only common physical gas windows; full-domain mean/p99 also reported descriptively, not directly comparable because region differs. Selected 360 s outer timeout based on prior 148 s refined run and larger domain, not a measured runtime guarantee.

## Historical local execution packet RPC-030
Status: EXECUTED (2026-12-07). Starting/tested commit `798120f81754cc4a6d62ebf5f65c293c7d1a626d`; owner CHATGPT. One widened 2D refined-mesh point completed with common analysis. Only `docs/audit/RPC-030.md` and this handover are changed. No second run, 3D, disk comparison, or additional refinement was performed.

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short --branch
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor daf557fed3b14b5d5e068787fec0f89fc1df8b95 "$head_sha"
git diff --name-only daf557fed3b14b5d5e068787fec0f89fc1df8b95 "$head_sha"
# Only CONTINUATION.md allowed beyond evidence checkpoint.
PY="$PWD/.venv/bin/python"
test -x "$PY"
df -h /tmp "$PWD"
audit_dir=$(mktemp -d)
run_root=$(mktemp -d)
git worktree add --detach --no-checkout "$audit_dir" "$head_sha"
git -C "$audit_dir" sparse-checkout set --cone software configs data docs/audit
git -C "$audit_dir" checkout --detach "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
export MPLBACKEND=Agg
```

Create runner "$run_root/widen.py" outside Git. Verify RPC-029 raw hashes and producing digest before launch. Reconstruct the native local plan and prior refinement, then override only x extent. Keep fixed experiment coordinates and region metadata consistent with changed DOMAIN; source setup file remains the native template, not modified. No mutation of previous cfg. 

```python
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import sys
from mrpc_sim.proposal.plan import build_proposal_plan, numerical_policy_from_config
from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_sim.shared.payload_integrity import verify_point_payloads
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_analysis.shared.derived_point import derive_proposal_run_outputs

root = Path(sys.argv[1]).resolve()
assert not root.exists()
plan = build_proposal_plan(Path("configs/specific/proposals"),
    "microgap_field_redistribution",
    abstract_experiment_ids={"local_domain_25um_clearance"}, dimensions={"2D"})
assert len(plan.region.points) == 1
p = plan.region.points[0]
prior = Path("/tmp/rpc-eqs-rpc029-runs/fine/run/points") / p.point_id
m = json.loads((prior/"manifest.json").read_text())
verify_point_payloads(prior,m)
assert m["execution"]["completed"]
assert simulation_code_digest() == m["simulation_input_digest"]
cfg = deepcopy(p.cfg)
for k in ("x_fine_dx_mm","x_medium_dx_mm","x_coarse_dx_mm",
          "z_gap_dz_mm","z_glass_dz_mm"):
    cfg["temporal2d"]["mesh"][k] = float(cfg["temporal2d"]["mesh"][k])/2.
assert m["point"]["cfg"] == json.loads(json.dumps(cfg))
assert cfg["domain"]["delta_x_mm"] == 1.0
assert cfg["domain"]["x0_mm"] == 0.75
cfg["domain"]["delta_x_mm"] = 1.6
wide = replace(p,cfg=cfg)
policy = numerical_policy_from_config(cfg,dimension="2D")
coords = {k:dict(v) for k,v in plan.fixed_experiment_parameters.items()}
coords[p.point_id]["domain_delta_x_mm"] = 1.6
metadata = deepcopy(dict(plan.region.metadata))
metadata["fixed_experiments"][p.point_id]["computational_variables"]["domain_delta_x_mm"] = 1.6
widened = replace(plan,region=replace(plan.region,points=(wide,),metadata=metadata),
    fixed_experiment_parameters=coords,numerical_policy=policy)
print(json.dumps({"prior":str(prior),"point":p.point_id,
    "domain_before":m["point"]["cfg"]["domain"],"domain_after":cfg["domain"],
    "mesh":cfg["temporal2d"]["mesh"],"schedule":str(plan.operation_schedule),
    "stop":str(plan.stop_policy)},default=str),flush=True)
result = execute_proposal_to_store(widened,root,recording_policy=widened.recording_policy)
assert result.completed
print("common_analysis",derive_proposal_run_outputs(root),flush=True)
```

```bash
timeout 360s "$PY" "$run_root/widen.py" "$run_root/wide/run" >"$run_root/widen.log" 2>&1
# Record actual exit status immediately; inspect preserved partial results on failure.
```

If complete, use existing RPC-029 paired diagnostic script as reference, no extra evolution. Reconstruct 99 s states of refined local and widened meshes from their own persisted manifest cfg (same digest), verify hashes, mesh/material arrays, finite states, schedule, zero deposition, actual stop and events, initial/final electrode values, timing rows and counts. Check resolved DOMAIN bounds and outer BC, compare actual cell boundaries in the fixed near-filament rectangle and spacer region, represented gas/spacer areas, clearance cells and node counts. Use RPC-029 area-overlap method with fixed common x=[0.25,1.25] mm and full gas z range, near-top rectangle x=[0.725,0.775], z=[0.575,0.600] mm, and away windows x=[0.25,0.45] union [1.05,1.25] mm, full gas z. Report overlap areas, weighted means, weighted p50/p90/p99 in common region, near-top maximum, common-region maximum with positive-overlap cell center, lower-contact peak if present; for comparison to previous global peak use common region only. Also report full widened-domain metrics separately, including location/material classification of any new global maximum (especially external detector edges); do not treat different averaging areas as boundary sensitivity of identical regions. For lower-contact diagnostic, fixed x=[0.70,0.80], z=[0.35,0.375] mm with gas overlap; report gas area, mean and max for both meshes. If local grids align, report near-spacer cell-by-cell difference, otherwise do not interpolate singular peak or claim pure boundary error. Compute relative differences for defined observables; do not add acceptance thresholds or convergence claims. If failure/timeout report exact stage and retained progress; no reruns. Verify region coordinates and manifest DOMAIN agree after run. Preserve prior evidence and note any uncertainty.

Execution handover: in the common x `[0.25,1.25] mm` gas window, widening the solved x-domain from `[0.25,1.25]` to `[-0.05,1.55] mm` changed the area-weighted mean by +0.0000717%, p99 by −0.000324%, and maximum overlapping gas-cell field by +0.000430%; the maximum remained at the same reported cell center. The regenerated mesh partition differs slightly, so this is domain-plus-mesh sensitivity. Full-domain statistics cover a larger region and are not directly comparable. See [docs/audit/RPC-030.md](docs/audit/RPC-030.md). No source, tests, production configuration, or prior result stores were changed. Next ChatGPT decision: proceed with a matched spacer-shape comparison at this practical resolution, documenting remaining peak sensitivity. No merge to main.


## RPC-031: equal projected-width spacer comparison
RPC-030 evidence reviewed at a173351b6b33a3038bdd68a4fbbd3eaf461dc48e; only CONTINUATION.md and docs/audit/RPC-030.md changed since tested source 798120f8. Latest push/PR CI 47873879547: completed/success, 47873902737: completed/success; preceding source CI 47871989140/47872004565 successful. Single widened refined run completed at 114 s with 847 accepted steps, two events, zero flux/deposition; 13029 nodes (129x101) vs 12423 local. Both raw payloads verified and common analysis provenance matched. At 99 s common x [0.25,1.25] mm gas mean 12.57632334->12.57633236 MV/m, weighted p99 27.276289->27.276200, common max 32.091821->32.091960 (same lower-contact coordinate), upper rectangle mean 30.01899205->30.01890053, lower rectangle mean 26.96304200->26.96315878. Same represented spacer area 0.03984375 mm2, same z axes, slightly changed x partition. Near-spacer field metrics insensitive to tested lateral expansion; not a pure boundary perturbation or a universal domain/convergence certificate. Ancillary timing inspection initially failed due to missing system python; corrected with venv without rerun. No further lateral expansion or third refinement now. CI checks retained; do not make redundant CI status-only commit.

Choose a deliberately matched 2D section: one homogeneous flat through-gap disk spacer, projected width 0.225 mm, versus the existing lower-contact circular filament diameter 0.225 mm at x=0.75 mm. Same materials (epsr=3.2 and sigma=1e-16 S/m for spacer), 0.25 mm gas gap, 0.35 mm glass, rho=1e12 ohm cm, 3000 V/gap, zero irradiation, direct electrodes, refined mesh controls, full-width DOMAIN and native schedule. This is equal projected width, not equal dielectric cross-section, equal mass, equal contact geometry or equal 3D footprint. Flat disk section fills z=0.35..0.60 mm and blocks the upper clearance rectangle; circle leaves 25 um nominal gas clearance. Nominal cross sections disk 0.225*0.25=0.05625 mm2 versus circle pi*0.1125^2=0.03976078 mm2. Actual raster area report required. No claim that a 2D extruded box reproduces finite cylindrical disk edge or a real spacer mechanical design. rpc_world.py flat disk creates box through full gap; width zero is no-spacer sentinel, so explicitly set geometry.spacer_width_mm=0.225. Native mesh_by_shape overrides absent in inspected defaults; verify resolved configuration and mesh before launch. The fishing_line diameter coordinate is inapplicable to disk; remove from disk fixed parameters and computational variables, retain legacy cfg value as unused inherited mesh/geometry alias for consistency (check it does not affect material construction). Record shape change and width in metadata; template paths still native and provenance is in-memory audit variant, not a new production proposal. Only compare common physical gas windows outside footprint x=[0.25,0.6375] union [0.8625,1.25] mm; same z range. Within common gas, report area-weighted means/quantiles, max and location. Also compare fixed near-side gas windows x=[0.5875,0.6375] and [0.8625,0.9125] mm, full gas z; away windows as RPC-030. Full gas stats include different occupied cross sections and must be explicitly distinguished. Disk has no gas above its center; upper rectangle mean/peak is undefined (not zero), no ratio to filament there. If actual mesh/raster overlap differs, use common rectangle intersection weights and disclose represented area; never compare field inside solid as gas. Both shapes' maxima remain discretization-dependent. No breakdown, gain or efficiency prediction.

## Historical local execution packet RPC-031
Status: BLOCKED (2026-12-07). Starting checkpoint `786c8029f681ac89fdf3c42c23a0c5fbbcb968fe`; owner CHATGPT. One prescribed model preflight failed at the required `geometry["type"] == "box"` assertion before simulation. No retry or model modification. See [docs/audit/RPC-031.md](docs/audit/RPC-031.md).

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short --branch
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor a173351b6b33a3038bdd68a4fbbd3eaf461dc48e "$head_sha"
git diff --name-only a173351b6b33a3038bdd68a4fbbd3eaf461dc48e "$head_sha"
# Only CONTINUATION.md allowed beyond evidence checkpoint.
PY="$PWD/.venv/bin/python"
test -x "$PY"
df -h /tmp "$PWD"
audit_dir=$(mktemp -d)
run_root=$(mktemp -d)
git worktree add --detach --no-checkout "$audit_dir" "$head_sha"
git -C "$audit_dir" sparse-checkout set --cone software configs data docs/audit
git -C "$audit_dir" checkout --detach "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
export MPLBACKEND=Agg
```

Create runner "$run_root/disk.py" outside Git. Build native plan, reconstruct RPC-030 exact overrides and verify manifest; only then change shape and width. Preflight model construction (not evolution) checks actual box region, mesh and materials, print raw diagnostics. Do not repair or change settings if mismatch. Use existing build_model and REGION_GAS/REGION_SPACER, validated packet imports. 
```python
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import sys
import numpy as np
from mrpc_sim.proposal.plan import build_proposal_plan, numerical_policy_from_config
from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_sim.shared.payload_integrity import verify_point_payloads
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d_geometry import REGION_GAS, REGION_SPACER
from mrpc_analysis.shared.derived_point import derive_proposal_run_outputs

root = Path(sys.argv[1]).resolve()
assert not root.exists()
plan = build_proposal_plan(Path("configs/specific/proposals"),
    "microgap_field_redistribution",
    abstract_experiment_ids={"local_domain_25um_clearance"}, dimensions={"2D"})
assert len(plan.region.points) == 1
p = plan.region.points[0]
prior = Path("/tmp/rpc-eqs-rpc030-runs/wide/run/points") / p.point_id
m = json.loads((prior/"manifest.json").read_text())
verify_point_payloads(prior,m)
assert m["execution"]["completed"]
assert simulation_code_digest() == m["simulation_input_digest"]
cfg = deepcopy(p.cfg)
for k in ("x_fine_dx_mm","x_medium_dx_mm","x_coarse_dx_mm",
          "z_gap_dz_mm","z_glass_dz_mm"):
    cfg["temporal2d"]["mesh"][k] = float(cfg["temporal2d"]["mesh"][k])/2.
cfg["domain"]["delta_x_mm"] = 1.6
assert m["point"]["cfg"] == json.loads(json.dumps(cfg))
assert p.spacer_shape == "fishing_line" and p.rate_hz_cm2 == 0.
assert cfg["geometry"]["spacer_width_mm"] == 0.
assert not cfg["temporal2d"].get("mesh_by_shape",{}).get("disk")
assert not cfg["temporal2d"].get("mesh_by_shape",{}).get("fishing_line")
cfg["geometry"]["spacer_width_mm"] = 0.225
cfg["geometry"]["disk_profile"] = "flat"
cfg["geometry"]["disk_core_enabled"] = False
cfg["temporal2d"]["spacer_shapes"] = ["disk"]
disk = replace(p,cfg=cfg,spacer_shape="disk")
model = build_model(disk)
gas = model.region_elem == REGION_GAS
spacer = model.region_elem == REGION_SPACER
assert gas.any() and spacer.any()
assert np.all(model.epsr_elem[spacer] == 3.2)
assert np.all(model.sigma_elem[spacer] == 1e-16)
regions = [r for r in model.world.regions if r.role == "spacer"]
assert len(regions) == 1
b = regions[0].bounds
np.testing.assert_allclose([b.x_min_m,b.x_max_m,b.z_min_m,b.z_max_m],
    np.array([0.6375,0.8625,0.35,0.60])*1e-3,rtol=0.,atol=1e-12)
assert regions[0].geometry["type"] == "box"
print("preflight",model.N,model.nx,model.nz,regions[0],
      float(model.elem_area[spacer].sum()*1e6),flush=True)
del model
coords = {k:dict(v) for k,v in plan.fixed_experiment_parameters.items()}
q = coords[p.point_id]
q.pop("fishing_line_diameter_mm")
q.update(spacer_shape="disk",disk_spacer_diameter_mm=0.225,
         disk_profile="flat",disk_core_enabled=False,domain_delta_x_mm=1.6)
metadata = deepcopy(dict(plan.region.metadata))
entry = metadata["fixed_experiments"][p.point_id]
entry["physical_variables"].update(spacer_shape="disk",
    disk_spacer_diameter_mm=0.225,disk_profile="flat",disk_core_enabled=False)
entry["computational_variables"].pop("fishing_line_diameter_mm",None)
entry["computational_variables"]["domain_delta_x_mm"] = 1.6
metadata["description"] = "RPC-031 in-memory equal projected-width flat disk audit variant"
policy = numerical_policy_from_config(cfg,dimension="2D")
variant = replace(plan,region=replace(plan.region,points=(disk,),metadata=metadata),
    fixed_experiment_parameters=coords,numerical_policy=policy)
print(json.dumps({"prior":str(prior),"point":p.point_id,"parameters":q,
    "cfg":cfg,"schedule":str(plan.operation_schedule),
    "stop":str(plan.stop_policy)},default=str),flush=True)
result = execute_proposal_to_store(variant,root,recording_policy=variant.recording_policy)
assert result.completed
print("common_analysis",derive_proposal_run_outputs(root),flush=True)
```

```bash
timeout 360s "$PY" "$run_root/disk.py" "$run_root/disk/run" >"$run_root/disk.log" 2>&1
# Record actual exit status immediately; inspect preserved partial results on failure.
```

If complete, reconstruct 99 s states of stored wide filament and disk from their own persisted manifest cfg, shape and other spec parameters, same simulation digest; no extra evolution. Use previous RPC-030 paired inspection as reference. Verify hashes, mesh/material arrays, finite states, schedule, zero deposition, actual stop and events, initial/final electrode values, timing rows and counts. Check region manifest physical shape/width and bounds, actual node and material maps, represented dielectric and gas area. Report area overlap-weighted mean, weighted p50/p90/p99, max and max coordinates in common external footprint windows, near-side windows, away windows; use gas mask and report areas in each. For upper and lower contact rectangles from prior packets, report gas overlap area; if zero, mean/peak not applicable. Compare full-domain gas-area stats separately with explicit area change, note grid and geometry differences. Report normalized E/E0 (E0=12 MV/m), not gain. Use nonoverlapping physical windows and area-weighted quantile of field magnitude; do not interpolate singular maxima. Compare actual field at 50 and 99 s if useful. If failure/timeout report exact stage, retained timing/progress, no retry. If preflight fails, BLOCKED rather than improvise. If postprocess fails, distinguish persisted successful simulation from diagnostic failure.

Execution handover: RPC-031 stopped at preflight because the built spacer region did not satisfy the packet's asserted geometry type. No simulation or numerical comparison was performed. The runner and error log are preserved under `/tmp/rpc-eqs-rpc031-runs/`; the prior RPC-030 output was not changed. ChatGPT should review the intended geometry representation and issue a replacement packet if appropriate. No merge to main.


## RPC-032: correct RPC-031 diagnostic preflight, not production geometry
Reviewed RPC-031 evidence commit e465ee2811b83906482a2ec22d1268351e2b13a8; only CONTINUATION.md and docs/audit/RPC-031.md changed from 786c8029. Source CI 47876074968/47876095964 passed; evidence CI 47877118777: completed/success, 47877131922: completed/success. Authorized runner exited 1 before evolution at line 52, assertion regions[0].geometry["type"] == "box"; earlier material and bounds assertions passed. No raw output store, simulation, analysis or retry. Actual geometry value was not logged; do not claim observed wrapper until new preflight. Source explanation: backend_2d.py builds WORLD, then slice_rpc_world_setup if geometry_slice_2d present, then clips DOMAIN. world_slice.py _slice_rpc_world_setup_oblique wraps each source region as oblique_slice with source_geometry, theta_rad, b_m, source x bounds and y interval. The selected theta_deg=0,b_mm=0 gives x=u,y=0. world_mesh.py _region_mask evaluates oblique_slice by back-transform and source geometry, including rectangular source; WorldRegion2D.contains_point likewise. The initial type=="box" assertion ignored this wrapper. Replace with exact wrapper/source checks, transformation and bounds checks, independent cell-center rectangle mask, analytic area and inside/outside point membership assertions. Do not remove the physical verification or loosen material/bounds checks. No production defect established and no production code/config changes. New preflight is intentionally strict for this existing section; if any assertion fails, record actual geometry/masks/coordinates and stop, no automatic repair. Same physical comparison and numerical controls as RPC-031, no change to diagnostic region definitions or budgets. One authorized actual evolution, as RPC-031 never started.

## Historical local execution packet RPC-032
Status: EXECUTED (2026-12-07). Starting/tested commit `9c3c8a0b9d9e3d0e85efd6ebd9f670eae8b82eaf`; packet code checkpoint `e465ee2811b83906482a2ec22d1268351e2b13a8`; owner CHATGPT. Corrected preflight passed and the single disk point/common analysis completed. Only `docs/audit/RPC-032.md` and this handover changed; no source, tests, production configs, or prior outputs were modified.

```python
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import sys
import numpy as np
from mrpc_sim.proposal.plan import build_proposal_plan, numerical_policy_from_config
from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_sim.shared.payload_integrity import verify_point_payloads
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d_geometry import REGION_GAS, REGION_SPACER
from mrpc_analysis.shared.derived_point import derive_proposal_run_outputs

root = Path(sys.argv[1]).resolve()
assert not root.exists()
plan = build_proposal_plan(Path("configs/specific/proposals"),
    "microgap_field_redistribution",
    abstract_experiment_ids={"local_domain_25um_clearance"}, dimensions={"2D"})
assert len(plan.region.points) == 1
p = plan.region.points[0]
prior = Path("/tmp/rpc-eqs-rpc030-runs/wide/run/points") / p.point_id
m = json.loads((prior/"manifest.json").read_text())
verify_point_payloads(prior,m)
assert m["execution"]["completed"]
assert simulation_code_digest() == m["simulation_input_digest"]
cfg = deepcopy(p.cfg)
for k in ("x_fine_dx_mm","x_medium_dx_mm","x_coarse_dx_mm",
          "z_gap_dz_mm","z_glass_dz_mm"):
    cfg["temporal2d"]["mesh"][k] = float(cfg["temporal2d"]["mesh"][k])/2.
cfg["domain"]["delta_x_mm"] = 1.6
assert m["point"]["cfg"] == json.loads(json.dumps(cfg))
assert p.spacer_shape == "fishing_line" and p.rate_hz_cm2 == 0.
assert cfg["geometry"]["spacer_width_mm"] == 0.
assert not cfg["temporal2d"].get("mesh_by_shape",{}).get("disk")
assert not cfg["temporal2d"].get("mesh_by_shape",{}).get("fishing_line")
cfg["geometry"]["spacer_width_mm"] = 0.225
cfg["geometry"]["disk_profile"] = "flat"
cfg["geometry"]["disk_core_enabled"] = False
cfg["temporal2d"]["spacer_shapes"] = ["disk"]
disk = replace(p,cfg=cfg,spacer_shape="disk")
model = build_model(disk)
gas = model.region_elem == REGION_GAS
spacer = model.region_elem == REGION_SPACER
assert gas.any() and spacer.any()
assert np.all(model.epsr_elem[spacer] == 3.2)
assert np.all(model.sigma_elem[spacer] == 1e-16)
regions = [r for r in model.world.regions if r.role == "spacer"]
assert len(regions) == 1
b = regions[0].bounds
np.testing.assert_allclose([b.x_min_m,b.x_max_m,b.z_min_m,b.z_max_m],
    np.array([0.6375,0.8625,0.35,0.60])*1e-3,rtol=0.,atol=1e-12)
# The theta/b section is represented by an oblique_slice wrapper.
# Verify its source geometry AND the actual rasterized rectangle.
g = dict(regions[0].geometry)
print("resolved_spacer_geometry",json.dumps(g,default=str),flush=True)
assert g["type"] == "oblique_slice"
assert g["source_geometry"]["type"] == "box"
np.testing.assert_allclose([g["theta_rad"],g["b_m"]],[0.,0.],
                           rtol=0.,atol=1e-12)
assert g["y_min_m"] <= 0. <= g["y_max_m"]
np.testing.assert_allclose([g["source_x_min_m"],g["source_x_max_m"]],
                           [0.6375e-3,0.8625e-3],rtol=0.,atol=1e-12)
# Verify full rectangular occupation in the physical slice using an
# independently calculated cell-center mask, not the WORLD rasterizer.
xc = (model.x[:-1] + model.x[1:]) / 2.
zc = (model.z[:-1] + model.z[1:]) / 2.
X,Z = np.meshgrid(xc,zc)
expected = ((X > 0.6375e-3) & (X < 0.8625e-3)
            & (Z > 0.35e-3) & (Z < 0.60e-3))
np.testing.assert_array_equal(spacer,expected)
# Feature-aligned boundaries should give the analytic rectangle area.
np.testing.assert_allclose(model.elem_area[spacer].sum()*1e6,
                           0.225*0.25,rtol=0.,atol=1e-10)
assert not np.any(gas & expected)
for x,z in [(0.75e-3,0.475e-3),(0.64e-3,0.351e-3),
            (0.86e-3,0.599e-3)]:
    assert regions[0].contains_point(x,z)
for x,z in [(0.63e-3,0.475e-3),(0.87e-3,0.475e-3),
            (0.75e-3,0.34e-3),(0.75e-3,0.61e-3)]:
    assert not regions[0].contains_point(x,z)
print("preflight",model.N,model.nx,model.nz,regions[0],
      float(model.elem_area[spacer].sum()*1e6),flush=True)
del model
coords = {k:dict(v) for k,v in plan.fixed_experiment_parameters.items()}
q = coords[p.point_id]
q.pop("fishing_line_diameter_mm")
q.update(spacer_shape="disk",disk_spacer_diameter_mm=0.225,
         disk_profile="flat",disk_core_enabled=False,domain_delta_x_mm=1.6)
metadata = deepcopy(dict(plan.region.metadata))
entry = metadata["fixed_experiments"][p.point_id]
entry["physical_variables"].update(spacer_shape="disk",
    disk_spacer_diameter_mm=0.225,disk_profile="flat",disk_core_enabled=False)
entry["computational_variables"].pop("fishing_line_diameter_mm",None)
entry["computational_variables"]["domain_delta_x_mm"] = 1.6
metadata["description"] = "RPC-032 in-memory equal projected-width flat disk audit variant"
policy = numerical_policy_from_config(cfg,dimension="2D")
variant = replace(plan,region=replace(plan.region,points=(disk,),metadata=metadata),
    fixed_experiment_parameters=coords,numerical_policy=policy)
print(json.dumps({"prior":str(prior),"point":p.point_id,"parameters":q,
    "cfg":cfg,"schedule":str(plan.operation_schedule),
    "stop":str(plan.stop_policy)},default=str),flush=True)
result = execute_proposal_to_store(variant,root,recording_policy=variant.recording_policy)
assert result.completed
print("common_analysis",derive_proposal_run_outputs(root),flush=True)
```

Save as "$run_root/disk.py" outside Git. Invoke once:
```bash
timeout 360s "$PY" "$run_root/disk.py" "$run_root/disk/run" >"$run_root/disk.log" 2>&1
# Record actual exit status immediately.
```

Execution handover: the flat disk has rasterized area `0.05625 mm²` versus `0.03984375 mm²` for the circular filament. In external gas windows at 99 s, area-weighted means were `11.999995` and `12.021968 MV/m`; near-side p99 values were about `12.0000` and `16.3130 MV/m`, respectively. The disk has no gas overlap in either contact rectangle. Full numerical evidence, integrity hashes and limitations are in [docs/audit/RPC-032.md](docs/audit/RPC-032.md). The comparison changes cross-section and contact geometry along with shape; it is not a 3D spacer equivalence or a gain/breakdown prediction. No merge to main.


## RPC-033: reconcile inconsistent regional maxima before spacer-pitch study
RPC-032 evidence reviewed at 9db402aa47d32e0df820232de70be6206bd674c7; only CONTINUATION.md and docs/audit/RPC-032.md changed since tested checkpoint 9c3c8a0. Source CI 47880709727/47880730896 successful; evidence CI 47883490010: completed/success, 47883507199: completed/success. Corrected preflight passed all geometry, raster and material assertions; observed oblique_slice of box at theta=b=0. One disk simulation and common analysis completed, no solver failure. Disk 12019 nodes, 931 accepted steps, stop 114.302 s; filament 13029 nodes, 847 steps, stop 114 s. Zero irradiation/deposition. Both raw payloads and reconstructed mesh arrays matched, digest bac2af6bf383fe66e35426111f73012a06e476aaa21838e0148c59f418b0e8bf. Disk represented area 0.05625 mm2 vs filament 0.03984375 mm2, upper/lower contact gas windows absent in disk. Reported external means disk 11.999995 vs filament 12.021968 MV/m; near-side p99 disk ~12 vs filament ~16.313 MV/m. However filament combined external max 16.517243 MV/m is LESS than near-side max ~17.0503 MV/m. Near-side region is subset of combined external region, so maxima computed from the same field array and positive-overlap mask must be monotonic. Report also gives external gas areas 0.18875 vs 0.18806818 mm2. Investigate actual temporary paired.py and external.py scripts and their JSON results, rather than assume cause (different masks, center vs overlap, different windows or other bug). No source defect established. Do not silently accept contradictory maxima, invent corrections or overwrite RPC-032 report. Independently recompute from stored 99 s snapshots and document corrected values, explicit reason for discrepancy if identifiable, and residual uncertainty. No new evolution necessary. Defer pitch, active deposition, 3D and equal-area runs until reconciled.

## Historical local execution packet RPC-033
Status: EXECUTED (2026-12-08). Starting/tested commit `49d92bada0c4fc2ee58906f9f1fc63d77af9c8ff`; owner CHATGPT. Read-only reconstruction and diagnostic reconciliation completed in under 10 seconds. No simulation or common analysis was rerun; only `docs/audit/RPC-033.md` and this handover changed.

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short --branch
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor 9db402aa47d32e0df820232de70be6206bd674c7 "$head_sha"
git diff --name-only 9db402aa47d32e0df820232de70be6206bd674c7 "$head_sha"
# Only CONTINUATION.md allowed beyond evidence checkpoint.
PY="$PWD/.venv/bin/python"
test -x "$PY"
audit_dir=$(mktemp -d)
run_root=$(mktemp -d)
git worktree add --detach --no-checkout "$audit_dir" "$head_sha"
git -C "$audit_dir" sparse-checkout set --cone software configs data docs/audit
git -C "$audit_dir" checkout --detach "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
export MPLBACKEND=Agg
```

Save as "$run_root/reconcile.py" outside Git. Uses source-verified _spec_from_manifest and primitive_spatial_arrays. Independent region selection uses exact coordinate overlap, not center inclusion. For maxima exclude purely numerical near-zero overlaps by also report sensitivity to overlap length/area; primary raw strictly positive overlaps, if sub-cell rounding causes differences report them explicitly rather than suppress. Common gas intersection uses union of cell boundaries and assigns each subrectangle to parent cell by midpoint; both fields restricted to gas in both reconstructed maps. No interpolation of point fields, no solution transfer.

```python
from pathlib import Path
import json
import numpy as np
from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.shared.payload_integrity import verify_point_payloads
from mrpc_sim.storage.timing_log import simulation_code_digest
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d_geometry import REGION_GAS
from mrpc_analysis.shared.derived_point import _spec_from_manifest, _evaluate_state
from mrpc_analysis.shared.operating_state import restore_scales

ID = "local_domain_25um_clearance__p0001"
roots = {
    "filament": Path("/tmp/rpc-eqs-rpc030-runs/wide/run/points") / ID,
    "disk": Path("/tmp/rpc-eqs-rpc032-runs/disk/run/points") / ID,
}
windows = {
    "external": [(0.25,0.6375,0.35,0.60),(0.8625,1.25,0.35,0.60)],
    "near_left": [(0.5875,0.6375,0.35,0.60)],
    "near_right": [(0.8625,0.9125,0.35,0.60)],
    "away": [(0.25,0.45,0.35,0.60),(1.05,1.25,0.35,0.60)],
    "upper": [(0.725,0.775,0.575,0.60)],
    "lower": [(0.70,0.80,0.35,0.375)],
}
windows["near"] = windows["near_left"] + windows["near_right"]

def load(d):
    m = json.loads((d/"manifest.json").read_text())
    verify_point_payloads(d,m)
    assert m["execution"]["completed"]
    assert simulation_code_digest() == m["simulation_input_digest"]
    spec = _spec_from_manifest(m)
    model = build_model(spec)
    with np.load(d/"final_state.npz",allow_pickle=False) as raw:
        for name,value in backend_for_dimension("2D").primitive_spatial_arrays(model).items():
            np.testing.assert_array_equal(raw[name],value)
    with np.load(d/"snapshots.npz",allow_pickle=False) as raw:
        idx = np.flatnonzero(raw["time_s"] == 99.)
        assert idx.size == 1
        V = raw["potential_V"][idx[0]]
        # Earlier RPC-032 used ordinary potential state; if split fields
        # are actually present, inspect and use authoritative split state
        # according to existing reconstruction contract rather than rounding.
        print("snapshot_keys",d.name,raw.files,flush=True)
    restore_scales(model,(1.,0.))
    assert np.isfinite(V).all()
    np.testing.assert_allclose(V[model.fixed_idx],model.fixed_V,rtol=0.,atol=1e-8)
    state,_ = _evaluate_state(model,V,"2D")
    E = state["element_E_magnitude_V_m"] / 1e6
    gas = model.region_elem == REGION_GAS
    assert E.shape == gas.shape and np.isfinite(E).all()
    return model.x.copy(),model.z.copy(),gas,E

def interval_overlap(a,lo,hi):
    return np.maximum(0.,np.minimum(a[1:],hi*1e-3)-np.maximum(a[:-1],lo*1e-3))

def weights(x,z,rects):
    w = np.zeros((len(z)-1,len(x)-1))
    for x0,x1,z0,z1 in rects:
        w += np.outer(interval_overlap(z,z0,z1),interval_overlap(x,x0,x1))
    return w

def stats(E,w,x,z):
    sel = w > 0.
    if not sel.any():
        return {"area_mm2":0.,"mean":None,"max":None}
    vals,area = E[sel],w[sel]
    order = np.argsort(vals)
    c = np.cumsum(area[order])
    quantiles = vals[order][np.searchsorted(c,c[-1]*np.array([.5,.9,.99]))]
    k = np.unravel_index(np.argmax(np.where(sel,E,-np.inf)),E.shape)
    j,i = k
    robust = w > 1e-12*np.max(w)
    return {"area_mm2":float(area.sum()*1e6),"cells":int(sel.sum()),
        "mean":float(np.dot(vals,area)/area.sum()),
        "p50_p90_p99":quantiles.tolist(),"max":float(E[k]),
        "max_cell_center_mm":[float((x[i]+x[i+1])*500),float((z[j]+z[j+1])*500)],
        "max_cell_bounds_mm":[float(v*1e3) for v in (x[i],x[i+1],z[j],z[j+1])],
        "max_cell_overlap_mm2":float(w[k]*1e6),
        "max_without_tiny_weights":float(E[robust].max())}

data = {name:load(d) for name,d in roots.items()}
out = {}
for name,(x,z,gas,E) in data.items():
    w = {k:weights(x,z,r)*gas for k,r in windows.items()}
    for k in ("near_left","near_right","near","away"):
        assert not np.any((w[k]>0)&(w["external"]==0))
        assert np.all(w[k] <= w["external"] + 1e-22)
    s = {k:stats(E,a,x,z) for k,a in w.items()}
    s["full"] = stats(E,np.outer(np.diff(z),np.diff(x))*gas,x,z)
    for k in ("near_left","near_right","near","away"):
        assert s[k]["max"] <= s["external"]["max"]
    out[name]=s

# Restrict comparison further to the intersection of rasterized gas masks.
# Common grid is used only for quadrature of piecewise constant cell fields.
xf,zf,gf,Ef=data["filament"]
xd,zd,gd,Ed=data["disk"]
x=np.unique(np.r_[xf,xd])
z=np.unique(np.r_[zf,zd])
xc=(x[:-1]+x[1:])/2.
zc=(z[:-1]+z[1:])/2.
def map_to_common(a,b,g,E):
    i=np.searchsorted(a,xc,side="right")-1
    j=np.searchsorted(b,zc,side="right")-1
    vi=(i>=0)&(i<len(a)-1)
    vj=(j>=0)&(j<len(b)-1)
    i=np.clip(i,0,len(a)-2)
    j=np.clip(j,0,len(b)-2)
    return g[np.ix_(j,i)] & np.outer(vj,vi),E[np.ix_(j,i)]
g1,e1=map_to_common(xf,zf,gf,Ef)
g2,e2=map_to_common(xd,zd,gd,Ed)
out["common_gas"]={}
for k in ("external","near_left","near_right","near","away"):
    w=weights(x,z,windows[k])
    a=w*g1*g2
    out["common_gas"][k]={"filament":stats(e1,a,x,z),"disk":stats(e2,a,x,z),
        "only_filament_gas_mm2":float((w*g1*~g2).sum()*1e6),
        "only_disk_gas_mm2":float((w*g2*~g1).sum()*1e6)}
print(json.dumps(out,indent=2,allow_nan=False),flush=True)
```

```bash
timeout 120s "$PY" "$run_root/reconcile.py" >"$run_root/reconcile.log" 2>&1
# Record actual exit status. Total read-only budget includes any ancillary inspection.
```

Execution handover: the corrected exact-overlap method gives matching external-window gas areas of `0.19375 mm²`; the previous combined summary used `external.py`'s cell-center inclusion mask, truncating partially intersecting cells and understating the overlap areas. The corrected external mean fields are `12.021401 MV/m` (filament) and `11.999995 MV/m` (disk); near-side p99 values are `16.313002` and `11.999997 MV/m`. Payloads, rebuilt maps, ordinary snapshot representation, and matched provenance were verified. A discrete full-domain p90 differs by one quantile-selected cell value due to cumulative-weight normalization and is documented. See [docs/audit/RPC-033.md](docs/audit/RPC-033.md). No simulation, source or prior artifacts were changed. No merge to main.


## RPC-034: native active disk-spacer production benchmark
RPC-033 evidence reviewed at 5e40c0468d0f77b6c73fbe19239d6f76937fbb89; only CONTINUATION.md and docs/audit/RPC-033.md changed since tested checkpoint 49d92bad. Source CI 47884009689/47884026751 successful; evidence CI 48042745819: completed/success, 48042756518: completed/success. Both prior raw stores and producing digest verified, ordinary snapshots, exact rebuilt maps. Actual paired.py uses overlap weights while external.py used center inclusion and whole-cell area, truncating boundary cells. Corrected external gas overlap area 0.19375 mm2 in each, common intersection exactly agrees; filament/disk means 12.02140085/11.99999548 MV/m, p99 15.035614/12.004906, maxima 16.517243/12.009807, near-side p99 16.313002/11.9999972, near-side max 16.517243/12.0000012; subset inequalities satisfied. Prior near-side max 17.0503 is superseded; exact reason for that particular value not separately demonstrated by report, do not claim more than corrected consistent selection. Full-domain p90 12.501618 vs prior 12.502305 filament differs by one discrete quantile crossing due to floating-point cumulative normalization; means/extrema agree. Disk has zero gas area in contact rectangles, not zero gas field. Close bounded passive equal-width comparison, retain limitations (raster/peak convergence, contact/area differences, 2D not 3D equivalence, no gain/efficiency/breakdown). No new passive refinement or pitch sweep now. Prefer established production active benchmark per AGENTS.md; pitch remains queued and should be treated as separate physical parameter study, not inferred from passive single-spacer comparison.

Native proposal disk_spacer_active_solver_assessment, abstract experiment disk_spacers_direct, 2D only (theta=0,b=0). Actual config inspected: 3x3 finite disks in 3D WORLD with centers x=5,10,15 mm and y=-5,0,5 mm; selected 2D plane should intersect central row of three, verify actual. Disk diameter 0.2 mm, gas gap 0.2 mm, glass 1 mm, rho=2.1e10 ohm cm, 2000 V/gap, rate 1000 Hz/cm2, Lippmann-Riegler q(E,P,g) LUT at 1013 mbar. Insulated finite side HV feed inherited, no override; preserve native zero initial HV/flux, abrupt events 10/100/1000/10000 s, fixed target 11000 s, native per-launch wall limit 180 s. Computational settings direct Newton and capacitance solve, tol 1e-7 V, dt_min=dt_initial=0.002 s, dt_max=500 s, unchanged. Native gas z mesh 0.05 mm (four nominal cells across gap), this is production-operability benchmark not field peak convergence. No measurement comparison or empirical closure tuning. The prior Abbrescia finite-feed difficulty motivates checking this distinct actual active use case, not assuming failure or copper equivalence. Specific analyzer analyze.py reads stored snapshot in active interval if present, otherwise final state/current scales, and timing rows; may analyze incomplete stores, which must be explicitly labeled. Inspect source and actual persisted state, do not call common derive on incomplete store (requires completed). Native 180 s wall stop is expected resumable result, not automatically a solver failure; no resume authorized in this packet. A 240 s outer timeout accommodates native limit, persistence and specific analysis, not a guarantee. A completion, clean wall stop, solver exception or analyzer failure are distinct outcomes.

## Historical local execution packet RPC-034
Status: BLOCKED (2026-12-08). Starting/tested commit `ee6774c6d6a6f192fe8da437be32f537a8cd2ad3`; owner CHATGPT. Runner syntax compilation passed, but the resolved plan failed the required `WallClockStop` type assertion before simulation. No output store was created; no retry or plan change was attempted. See [docs/audit/RPC-034.md](docs/audit/RPC-034.md).

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short --branch
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor 5e40c0468d0f77b6c73fbe19239d6f76937fbb89 "$head_sha"
git diff --name-only 5e40c0468d0f77b6c73fbe19239d6f76937fbb89 "$head_sha"
# Only CONTINUATION.md allowed beyond evidence checkpoint.
PY="$PWD/.venv/bin/python"
test -x "$PY"
df -h /tmp "$PWD"
audit_dir=$(mktemp -d)
run_root=$(mktemp -d)
git worktree add --detach --no-checkout "$audit_dir" "$head_sha"
git -C "$audit_dir" sparse-checkout set --cone software configs data docs/audit
git -C "$audit_dir" checkout --detach "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
export MPLBACKEND=Agg
```

Save "$run_root/active.py" outside Git. Verify native stop policy and physical point before execution. Report resolved material/feed/mesh and actual source warnings. No changes to native plan, no seed. The analyzer is called only if a point manifest exists; a native wall-clock stop can persist an incomplete point and is not an error by itself. Use the actual script as CLI via subprocess with same interpreter and inherited environment. Preserve output even if analyzer fails; no retry.

```python
from pathlib import Path
import json
import subprocess
import sys
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_sim.shared.run_contracts import WallClockStop
root = Path(sys.argv[1]).resolve()
assert not root.exists()
plan = build_proposal_plan(Path("configs/specific/proposals"),
    "disk_spacer_active_solver_assessment",
    abstract_experiment_ids={"disk_spacers_direct"}, dimensions={"2D"})
assert len(plan.region.points) == 1
p = plan.region.points[0]
assert p.dimension == "2D" and p.spacer_shape == "disk"
assert p.rate_hz_cm2 == 1000. and p.rho_ohm_cm == 2.1e10
assert p.cfg["hv_feed"] is not None
assert p.cfg["geometry"]["gap_mm"] == 0.2
assert p.cfg["geometry"]["glass_thickness_mm"] == 1.
assert p.cfg["geometry3d"]["disk_spacer_diameter_mm"] == 0.2
assert p.cfg["electrical"]["voltage_per_gap_V"] == 2000.
assert p.cfg["rate_loading"]["deposited_charge_model"] == "lippmann_riegler_qEg_lut"
assert isinstance(plan.stop_policy,WallClockStop)
assert plan.stop_policy.max_wall_time_s == 180.
print(json.dumps({"point":p.point_id,"cfg":p.cfg,
    "parameters":dict(plan.fixed_experiment_parameters[p.point_id]),
    "stop":str(plan.stop_policy),"schedule":str(plan.operation_schedule),
    "recording":str(plan.recording_policy)},default=str),flush=True)
result = execute_proposal_to_store(plan,root,recording_policy=plan.recording_policy)
print("production_completed",result.completed,flush=True)
point = root/"points"/p.point_id
assert (point/"manifest.json").is_file()
m = json.loads((point/"manifest.json").read_text())
print("point_execution",json.dumps(m["execution"],default=str),flush=True)
subprocess.run([sys.executable,
    "software/src/mrpc_analysis/specific/disk_spacer_active_solver_assessment/analyze.py",
    str(root)],check=True)
```

```bash
"$PY" -m py_compile "$run_root/active.py"
timeout 240s "$PY" "$run_root/active.py" "$run_root/active/run" >"$run_root/active.log" 2>&1
# Record actual exit status immediately; inspect preserved partial results on failure.
```

Report actual resolved point ID, physical WORLD/DOMAIN, mesh nodes/free/fixed, gas/spacer count and coordinates, feed conductivity and terminal geometry, material sigma/epsilon, closure identity and scope warnings, physical schedule/recording and stop policy. Verify manifest and payload hashes if present (including checkpoint when incomplete), source digest and rebuilt primitive spatial arrays; distinguish raw complete/incomplete and exact stop reason, simulated time, applied events, available snapshots, timing rows, rejected statuses, min/median/max dt, iteration and residual fields, active phase time/cost, memory, final finite potential and applied electrode values. If solver failure before persistence, inspect timing CSV and log only, report last accepted time as start+dt where valid; do not infer missing state or completion. If native wall stop, report checkpoint metadata and whether active interval reached, no resume. If completed, verify fixed target 11000 and four events, expected snapshots; no demand if incomplete. Specific analyzer may reconstruct using current plan and rounded ordinary potentials; independently verify its selected time/scales and point config against stored state, distinguish actual from planned flux window; if split state present use authoritative SplitVoltageState reconstruction contract and report potential diagnostic precision limits. For stored active snapshot or final active state, report nonzero deposition, total positive/negative/net nodal current, gap current-density distribution including blocked columns separately, active-area weighted field/gap voltage and current if supported by model; verify sign/units/source conservation only where physical closure supports it. No fabricated zero-flux/active data or assumption stationary DC balance in transient; if stationary comparison warranted report actual state timing and free-node G V-I residual explicitly as DC residual, not dynamic conservation. Analyzer output paths and hashes; if analyzer fails distinguish simulation from analysis, no repair. No extra solver invocations or repeats, no changes to thresholds. Read-only inspection max 120 s, no common analysis rerun. Next ChatGPT decision depends on actual progress and bottleneck; preserve simplicity. Do not start pitch sweep or 3D until reviewed.

Execution handover: RPC-034 did not reach simulation. The runner's explicit preflight expected `WallClockStop` but the resolved plan used a different stop-policy type, triggering an assertion. Evidence is in [docs/audit/RPC-034.md](docs/audit/RPC-034.md). ChatGPT should review the policy mismatch before authorizing another launch. No merge to main.


## RPC-035: honor declared 2D runtime limit in canonical CLI
Reviewed RPC-034 evidence 7a4ce9d9c38228e4bc5bfe91b216d8d84b9ad5c6; only CONTINUATION.md and docs/audit/RPC-034.md changed since ee6774c6. Source CI 48047565187/48047574526 and evidence CI 48049403300/48049417531 all passed. Syntax compile passed, runner exited 1 before execute_proposal_to_store at isinstance(plan.stop_policy,WallClockStop). No output or evolution. Root cause: plan.py stop_policy_from_definition returns FixedTimeStop(11000) for end_time_s; runtime is orchestration concern, not physical stop definition. Actual run_proposal.py previously applied runtime.wall_clock_limit_s_by_dimension only if any 3D point selected, ignoring declared 2D 180 s budget. Correct canonical CLI to use explicit 2D budget when 2D-only selection, preserve existing 3D default and mixed-plan 3D precedence (single plan-wide stop policy; no new per-point architecture), preserve explicit CLI step/wall overrides, reject nonpositive/nonfinite/non-numeric/bool configured selected budgets. No automatic wall limit for 2D without explicit config. Direct Python planner remains physical FixedTimeStop; do not move orchestration policy into solver. Add four CLI plan-only regressions covering actual declared 2D limit, explicit wall override, explicit step override, and preserved native 3D budget. Existing tests remain. No production config or solver change. The new implementation has not been locally executed by ChatGPT; verify CI and tests before launch. Expected suite 471 tests if unchanged collection.

## Historical local execution packet RPC-035
Status: BLOCKED (2026-12-08). Starting/tested commit `bcf97a9327cfbda10f2132a135503a5a546738bd`; owner CHATGPT. Compilation, 7 focused tests and plan-only verification passed. The one native CLI launch failed in the first point with a 2D Newton line-search exception (`residual_inf_A=1.264082e-04`) before point persistence. No retry or resume. See [docs/audit/RPC-035.md](docs/audit/RPC-035.md).

```bash
"$PY" -m py_compile software/orchestration/run_proposal.py software/tests/test_phase_space_cli_planning.py
timeout 120s "$PY" -m pytest -q software/tests/test_phase_space_cli_planning.py
# Stop on test failure or known CI failure.
timeout 60s "$PY" software/orchestration/run_proposal.py --proposal disk_spacer_active_solver_assessment --abstract-experiment disk_spacers_direct --dimension 2D --plan-only --output "$run_root/active/run" >"$run_root/plan.log" 2>&1
# Verify one 2D point, wall-clock 180 s, physical fixed target 11000 s,
# correct parameters and no output root exists. Stop on mismatch.
timeout 240s bash -c '
  "$1" software/orchestration/run_proposal.py --proposal disk_spacer_active_solver_assessment --abstract-experiment disk_spacers_direct --dimension 2D --yes --output "$2" 
  rc=$?
  printf "\\nPRODUCTION_CLI_EXIT=%s\\n" "$rc"
  if [ -f "$2/region_manifest.json" ] && find "$2/points" -mindepth 2 -maxdepth 2 -name manifest.json -print -quit 2>/dev/null | grep -q .; then
    "$1" software/src/mrpc_analysis/specific/disk_spacer_active_solver_assessment/analyze.py "$2"
    ar=$?
    printf "\\nSPECIFIC_ANALYZER_EXIT=%s\\n" "$ar"
    if [ "$rc" -eq 0 ]; then exit "$ar"; fi
  fi
  exit "$rc"
' _ "$PY" "$run_root/active/run" >"$run_root/active.log" 2>&1
# Record actual exit status immediately; inspect preserved partial artifacts.
```

Execution handover: the canonical CLI honored the configured 180 s 2D wall budget, but the solver raised a Newton line-search exception before persisting a point. The region manifest records zero completed points and the exact failure. No timing/checkpoint or active-state metrics were available; no analyzer ran. Rebuilt setup facts and artifact hashes are in [docs/audit/RPC-035.md](docs/audit/RPC-035.md). No source, tests, production configuration or prior result stores were changed during local execution. ChatGPT should review the active Newton failure before authorizing further work. No merge to main.


## RPC-036: diagnose active ordinary Newton failure, no speculative solver changes
Reviewed RPC-035 evidence ea117801f74468b0a99bada6a39fd9f5c9b66464; only CONTINUATION.md and docs/audit/RPC-035.md changed since bcf97a9. Source CI 48049892461/48049902910 and evidence CI 48052458846/48052471127 success; actual latest PR job 147429429875 log 471 passed, 4 warnings in 31.74 s. Compile and 7 focused tests passed; native CLI plan-only 180 s wall budget with FixedTimeStop(11000) target, one disk_spacers_direct__p0001. Close tested 2D CLI runtime correction. Single production run exit 1: RuntimeError: 2D nonlinear EQS Newton line search failed: residual_inf_A=1.264082e-04. No persisted point/checkpoint or analyzer. Region manifest failed. Rebuilt 4680 nodes (104x45), 4678 free/2 fixed, three 0.2 mm boxes centered x=5,10,15 mm, gas/spacer area 3.68/0.12 mm2. Native sigma feed 5.8e7 S/m, gas 1e-17, spacer 1e-16, glass rho 2.1e10 ohm cm. Exact failure time not reported. Source spatial_model_2d_linear_solver.py::implicit_step branches passive when no local_flux_Hz_cm2 and returns before Newton; exact exception is reachable only when local flux nonzero. This narrows failure mechanism to active branch, not necessarily first irradiation step. Do not infer accepted active steps or exact time. Source run.py:299 writes timing_log_path=root.parent/"metadata"/"execution_timing.csv"; context manager in run.py:363 writes model/attempt/error/summary rows and timing_log.py::__exit__ flushes even on exception. Prior report's "no timing CSV" must be independently checked at exact sibling path /tmp/rpc-eqs-rpc035-runs/active/metadata/execution_timing.csv (not under active/run); if absent state actual filesystem inventory. No evidence yet that logging itself is broken.

Actual ordinary residual F=(Cff/dt+Gff)vf - (Cff vold/dt-Gfb Vb) - I_dep,f. Line search accepts only raw infinity norm nonincrease, except existing converged_without_descent path requires small UNDAMPED delta and newton_current_balanced local backward-error predicate. Current allowance is 1e-12 A + 1e-8 abs(I_i) + 32 eps*(abs(base)@abs(vf)+abs(rhs)+abs(I_i)). Extreme copper-to-gas conductivity contrast 5.8e24 is not a matrix condition-number estimate. Assembled products can cancel large terms; independent edge balance is distinct, may still fail physically. Prior RPC-017 native Abbrescia showed substantial edge imbalance despite passing ordinary backward allowance, split mode then failed earlier at HV stage; no general proof split or ramp solves this different benchmark. Do not loosen tolerances, reduce copper conductivity, disable feed, add solver machinery or claim residual is rounding without evidence. Need actual failing iteration, stage, dt, raw/edge balances and line-search response. One identical native physical/numerical plan diagnostic launch justified ONLY to capture ephemeral exception-frame evidence, not retry for success. No source/config change, no extra split trial or sweep. Keep raw existing failure outputs intact. 

## Historical local execution packet RPC-036
Status: EXECUTED. Code checkpoint ea117801f74468b0a99bada6a39fd9f5c9b66464; tested code commit 6b0c4af5b1f07d87e56e316f5c08f976d23c9f08; owner CHATGPT. The one authorized exception-capture evolution reproduced the 100.0 s, dt=0.002 s active Newton line-search failure after 1,044 accepted steps; failed-iterate, graph-edge and eight line-search trial diagnostics were extracted. The physical run did not complete. Details and artifact hashes are in [docs/audit/RPC-036.md](docs/audit/RPC-036.md). No source, test, physical input, solver control, or production configuration changes. Do not repeat, repair, resume, or extend this packet; ChatGPT owns review and any next authorization.

Prior evidence: use read-only ls/find within /tmp/rpc-eqs-rpc035-runs, verify prior active.log, plan.log, region_manifest hashes as RPC-035, specifically check /tmp/rpc-eqs-rpc035-runs/active/metadata/execution_timing.csv. If present summarize exact run/point/revision/digest, valid rows, model_build, operation_update, solver_attempt (accepted/rejected/solver_error) and point_failed/profile summary, start+dt of last accepted, failure time, dt, nested stage and error details; no inferred state. If absent record exact paths and directory inventory. Preserve old files. New launch still warranted because timing alone lacks failed iterate arrays; if prior evidence already contains all required failed-iterate diagnostics, skip launch and report that evidence instead.

Use native build_proposal_plan plus limit_proposal_plan_wall_clock with declared 2D runtime read from actual proposal JSON; this is exactly canonical CLI behavior corrected in RPC-035. Print and assert actual native plan before launch. Exception handler traverses traceback frames after failure (no solver mutation while evolving); compute independent full graph edge current from off-diagonal entries using longdouble, subtract temporal increments at nodes before spatial differences. The previous/current state have same fixed potentials during each implicit advance; assert this. Record edge balance against same discrete matrices, not independent spatial discretization. If expected exception absent, report actual outcome; if different failure, do not fabricate local variables. Save JSON to stdout and full trace. Code below is temporary diagnostic, not new production solver.

```python
from pathlib import Path
import json
import sys
import traceback
import numpy as np
from scipy.sparse import triu
from mrpc_sim.proposal.plan import build_proposal_plan, limit_proposal_plan_wall_clock
from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import newton_current_balanced

root = Path(sys.argv[1]).resolve()
assert not root.exists()
catalog = Path("configs/specific/proposals")
proposal = "disk_spacer_active_solver_assessment"
definition = json.loads((catalog/proposal/"proposal.json").read_text())
plan = build_proposal_plan(catalog,proposal,
    abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
assert len(plan.region.points)==1
p=plan.region.points[0]
assert p.point_id=="disk_spacers_direct__p0001"
assert p.dimension=="2D" and p.spacer_shape=="disk"
assert p.rate_hz_cm2==1000. and p.rho_ohm_cm==2.1e10
assert p.cfg["hv_feed"] is not None
assert plan.stop_policy==FixedTimeStop(11000.)
budget=definition["runtime"]["wall_clock_limit_s_by_dimension"]["2D"]
assert budget==180.
plan=limit_proposal_plan_wall_clock(plan,budget)
assert plan.stop_policy==WallClockStop(180.,11000.,FixedTimeStop(11000.))
print(json.dumps({"point":p.point_id,"cfg":p.cfg,"stop":str(plan.stop_policy),
    "schedule":str(plan.operation_schedule),"recording":str(plan.recording_policy)},
    default=str),flush=True)

def edge(A,v):
    a=triu(A,k=1,format="coo")
    q=-a.data.astype(np.longdouble)*(v[a.row]-v[a.col])
    result=np.zeros(len(v),dtype=np.longdouble)
    np.add.at(result,a.row,q)
    np.add.at(result,a.col,-q)
    return result

def diagnose(loc,outer):
    m=loc["self"]
    V=np.asarray(loc["V"])
    Vold=np.asarray(loc["Vold"])
    vf=loc["vf"]; F=loc["F"]; I=loc["I"]
    base=loc["base"]; rhs=loc["rhs_const"]; delta=loc["delta"]
    dt=float(loc["dt"]); free=m.free_idx
    assert np.array_equal(V[m.fixed_idx],Vold[m.fixed_idx])
    assert np.array_equal(V[m.fixed_idx],m.fixed_V)
    scale=abs(base)@np.abs(vf)+np.abs(rhs)+np.abs(I[free])
    allowance=32*np.finfo(float).eps*scale
    limit=1e-12+1e-8*np.abs(I[free])+allowance
    def physical(v,current):
        vld=v.astype(np.longdouble)
        return edge(m.G,vld)+edge(m.C,vld-Vold.astype(np.longdouble))/dt-current
    R=physical(V,I)
    def worst(x):
        k=int(np.argmax(np.abs(x)))
        i=int(free[k])
        return {"node":i,"x_mm":float(m.x[i%m.nx]*1e3),
            "z_mm":float(m.z[i//m.nx]*1e3),"raw_A":float(F[k]),
            "edge_A":float(R[i]),"G_diag_S":float(m.G[i,i]),
            "C_diag_F":float(m.C[i,i]),"V":float(V[i]),"Vold":float(Vold[i]),
            "delta_V":float(delta[k]),"row_scale_A":float(scale[k]),
            "roundoff_allowance_A":float(allowance[k]),"limit_A":float(limit[k]),
            "source_A":float(I[i])}
    fields=m.gap_effective_fields(V)
    trials=[]
    for j in range(8):
        lam=2.**(-j)
        v=V.copy()
        v[free]=vf+lam*delta
        it,_=m.source_vector(v)
        raw=base@v[free]-rhs-it[free]
        rr=physical(v,it)
        trials.append({"lambda":lam,"raw_inf_A":float(np.max(np.abs(raw))),
            "edge_inf_A":float(np.max(np.abs(rr[free]))),
            "source_change_inf_A":float(np.max(np.abs(it-I))),
            "changed_field_sign_count":int(np.count_nonzero(
                np.sign(fields)!=np.sign(m.gap_effective_fields(v)))),
            "changed_free_nodes":int(np.count_nonzero(v[free]!=vf))})
    report={"driver":{k:str(outer.get(k)) for k in
        ("t","dt_try","accepted_steps","attempt_index","operation_hv_scale","operation_flux_scale")},
        "implicit_dt_s":dt,"newton_iteration":int(loc["nonlinear_iterations"]),
        "delta_inf_V":float(np.max(np.abs(delta))),"tol_V":float(loc["tol"]),
        "raw_inf_A":float(np.max(np.abs(F))),
        "edge_inf_A":float(np.max(np.abs(R[free]))),
        "raw_balance_predicate":newton_current_balanced(base,vf,rhs,I[free],F),
        "raw_worst":worst(F),"edge_worst":worst(R[free]),
        "source_inf_A":float(np.max(np.abs(I))),
        "source_positive_A":float(I[I>0].sum()),"source_negative_A":float(I[I<0].sum()),
        "source_net_A":float(I.sum()),"active_local_flux_count":int(np.count_nonzero(m.local_flux_Hz_cm2)),
        "trial_diagnostics":trials}
    print("FAILED_ITERATE_JSON",json.dumps(report,indent=2,allow_nan=False),flush=True)

try:
    result=execute_proposal_to_store(plan,root,recording_policy=plan.recording_policy)
    print("DIAGNOSTIC_COMPLETED",result.completed,flush=True)
except Exception as error:
    tb=error.__traceback__
    frames=[]
    while tb is not None:
        frames.append((tb.tb_frame.f_code.co_name,tb.tb_frame.f_locals))
        tb=tb.tb_next
    print("TRACE_FRAMES",[name for name,_ in frames],flush=True)
    loc=next((v for n,v in reversed(frames) if n=="implicit_step"),None)
    outer=next((v for n,v in reversed(frames) if n=="run_transient"),{})
    if "2D nonlinear EQS Newton line search failed" in str(error) and loc is not None:
        try:
            diagnose(loc,outer)
        except Exception:
            print("DIAGNOSTIC_EXTRACTION_FAILED",flush=True)
            traceback.print_exc()
    raise
```

Save as "$run_root/trace_active.py". Compile temporary script, then
```bash
"$PY" -m py_compile "$run_root/trace_active.py"
timeout 240s "$PY" "$run_root/trace_active.py" "$run_root/trace/run" >"$run_root/trace.log" 2>&1
# Record actual exit status; sibling timing path is "$run_root/trace/metadata/execution_timing.csv".
```

Report traceback stage (advance frame stage if available from log/timing), simulated time and accepted progress, dt, raw and edge worst-node coordinates/material adjacency (inspect actual rebuilt geometry if needed), diagonal scale, undamped delta vs tol, balance predicate, eight trial norms, source changes and field sign changes; distinguish active vs blocked columns if field sign changes. Compare same failure with RPC-035 and earlier RPC-017 only where metrics comparable. Source neutrality alone does not certify local balance. Physical edge residual computed using representable ordinary V and same discrete edge weights, cannot recover lost sub-ULP differences; no proof root exists or does not exist. If trial computation fails record exact exception, do not modify solver. If native clean wall stop/completion or different exception, retain actual manifest/payload/timing evidence, no second run. If trace reproduces failure and diagnostic extracted, mark EXECUTED (diagnostic objective), not physical benchmark completion. If missing/failed diagnostic, BLOCKED. No split retry or ramp, no source changes or broader studies. Before publication verify remote unchanged, commit only docs/audit/RPC-036.md and CONTINUATION.md, update owner CHATGPT/status, normal fast-forward push, verify remote and observed CI. No redundant CI-only commit. Ask user to continue in ChatGPT. No merge to main.

## RPC-036 execution handover

- Starting, tested, and pre-push remote head: `6b0c4af5b1f07d87e56e316f5c08f976d23c9f08`; no remote advance observed before publication.
- Temporary capture script syntax check passed. The one native run exited 1 with the expected Newton exception; post-run timing CSV and failed region manifest were present. Full diagnostics, exact command, residual comparisons, trial data, limitations, and SHA-256 values are recorded in [docs/audit/RPC-036.md](docs/audit/RPC-036.md).
- RPC-036 status: **EXECUTED** as a diagnostic packet, not as a completed physical benchmark. No source changes and no additional run authorized.
- Next responsible agent: **CHATGPT**. Review the evidence and issue the next packet if further local validation is needed. No merge to `main`.


## RPC-037: isolate precision at actual irradiation onset using existing split solver
Reviewed RPC-036 evidence c01fd4baccec785d085c1ccb6459587d09708bab; only CONTINUATION.md and docs/audit/RPC-036.md changed since tested 6b0c4af5. Source CI 48053597431/48053605369 and evidence CI 48056453095/48056463048 success. Native ordinary run reproduced failure at 100.0 s, full implicit stage dt=0.002 s, first attempt of superstep 1045 after 1044 accepted steps. Timing 2099 rows; failed point profile 27.5003 s; no persisted physical state. Prior RPC-035 timing recovery not separately hashed in report; new trace independently establishes event/time. At Newton iteration 5, max undamped correction 0.0152612 V >> 1e-7 V, whole-vector balance predicate false. Raw infinity residual 1.26408213e-4 A and edge infinity residual 2.22871673e-4 A both node 3778 at (0,3.2) mm, Gii=3.016e8 S, Cii=1.93375e-10 F, V=1999.9999999972667 V, Vold=1999.999999998948 V, node delta=-4.42936e-10 V, I=0, row scale 1.2064e12 A, local roundoff allowance 8.57199e-3 A. Max source 4.48912e-9 A, +/-6.50526e-8 A, net 0. All eight damped trials increase raw norm, one reduces edge norm slightly, no field polarity changes, source changes <=6.27945e-13 A. Thus source discontinuity not supported at captured iterate; actual physical residual is far above source scale and other rows fail existing criterion. Float64 spacing at ~2000 V is 2.2737367544323206e-13 V; Gii*spacing ~6.86e-5 A (scale estimate, not rigorous bound on residual), comparable to observed residual. No proof this alone explains all failing rows or that an acceptable root exists. Cannot accept by relaxing raw norm or tolerance. Prior RPC-017 full split startup failed earlier at HV-on in different Abbrescia geometry; avoid repeating an entire split HV cycle without new justification.

Use existing equipotential_reference_state and SplitEQSSolver on actual passive-started state at 100 s, where ordinary path failed. Reproduce only 1044 previously accepted supersteps with exact native schedule, recording and integration; stop immediately after flux-on event before any active implicit advance. Source simulation.py:1044 onward applies scheduled event and saves due snapshots before StepCountStop break. Set WallClockStop(180,11000,StepCountStop(1044,11000)) directly, do not use limit_proposal_plan_steps because it clears snapshot times and could change trajectory. Retain all original snapshot times (future snapshots not reached); this is a bounded diagnostic seed, not a completed native 11000 s run. One seed evolution and exactly one split implicit step at dt=0.002 s; no adaptive step-doubling or further trajectory. Preserve finite copper and all physical parameters. Select 1 S graph edge threshold as explicitly chosen coordinate grouping for highly conductive connections, not a physical conductivity change; report actual edge count/separation and components, verify flat reference on selected edges and original state reconstruction including extended precision sum, fixed values, unchanged source fields and edge drops to precision of original float64 state. Threshold does not remove any finite conductance or constrain solution; no threshold sweep. Use actual existing split defaults resolved from native solver settings, report controls (different existing split tolerances from ordinary; not tuned). If success, one-step physical current certificate and exact separate correction fields, independent residual and rounding effect; no claim complete trajectory or physically certified passive seed. If fails, extract actual failed normalized residual, local worst rows, edge scale, correction and merit, no retry. If seed does not reproduce time/step/event, stop. No production/source/config edits. This is narrower than attempting full split HV startup and isolates representability at observed failure point.

## Historical local execution packet RPC-037
Status: EXECUTED. Source checkpoint c01fd4baccec785d085c1ccb6459587d09708bab; starting remote head 499b10cacf420d70780724e09ef981de7ca2e276; owner CHATGPT. The bounded seed reached the scheduled flux-on state at 100 s after 1,044 accepted supersteps; exactly one split implicit step at dt=0.002 s converged in 3 iterations and passed its local and terminal current certificates. The rounded companion's same-mesh current residual did not meet those certificates. Full evidence, limitations and artifact hashes are in [docs/audit/RPC-037.md](docs/audit/RPC-037.md). No source, test, production configuration, physical parameter, or prior result changed. No further run or source change is authorized by this packet; return to ChatGPT.

```python
from pathlib import Path
import json
import sys
import traceback
import numpy as np
from scipy.sparse import triu, coo_matrix
from scipy.sparse.csgraph import connected_components
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.run_contracts import FixedTimeStop, StepCountStop, WallClockStop
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import execute_point
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitEQSSolver, equipotential_reference_state, split_newton_controls,
)
from mrpc_sim.storage.result_store import save_point_result
from mrpc_sim.storage.timing_log import ExecutionTimingLog, simulation_code_digest
from mrpc_sim.shared.payload_integrity import verify_point_payloads
from mrpc_sim.shared.execution_environment import git_revision

root=Path(sys.argv[1]).resolve()
assert not root.exists()
root.mkdir(parents=True)
plan=build_proposal_plan(Path("configs/specific/proposals"),
    "disk_spacer_active_solver_assessment",
    abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
assert len(plan.region.points)==1 and plan.stop_policy==FixedTimeStop(11000.)
p=plan.region.points[0]
assert p.point_id=="disk_spacers_direct__p0001" and p.dimension=="2D"
assert p.spacer_shape=="disk" and p.rate_hz_cm2==1000. and p.rho_ohm_cm==2.1e10
assert p.cfg["hv_feed"] is not None
assert p.cfg["temporal2d"]["newton"].get("potential_representation","absolute")=="absolute"
stop=WallClockStop(180.,11000.,StepCountStop(1044,11000.))
print("seed_stop",stop,"native_schedule",plan.operation_schedule,
      "recording",plan.recording_policy,flush=True)
with ExecutionTimingLog(root/"seed_timing.csv",{
    "proposal_id":plan.proposal_id,"run_id":"rpc037_seed",
    "point_id":p.point_id,"dimension":"2D",
    "code_revision":git_revision(),"code_digest":simulation_code_digest(),
}) as timing:
    result=execute_point(p,stop,recording_policy=plan.recording_policy,
        operation_schedule=plan.operation_schedule,timing_callback=timing.write)
print("seed",result.completed,result.stop_reason,result.end_time_s,
      result.supersteps,result.applied_operation_events,flush=True)
point=save_point_result(result,root/"seed_point")
manifest=json.loads((point/"manifest.json").read_text())
verify_point_payloads(point,manifest)
assert result.completed and result.stop_reason=="step_count_reached"
assert result.end_time_s==100. and result.supersteps==1044
assert result.potential_reference_V is None
assert [e["time_s"] for e in result.applied_operation_events]==[10.,100.]
assert result.applied_operation_events[-1]["hv_scale"]==1.
assert result.applied_operation_events[-1]["flux_scale"]==1.
m=result.model
V=result.final_potential_V.copy()
assert m.N==4680 and len(m.fixed_idx)==2
assert np.isfinite(V).all() and np.array_equal(V[m.fixed_idx],m.fixed_V)
assert np.count_nonzero(m.local_flux_Hz_cm2)==60
assert np.array_equal(result.snapshots[100.],V)
edges=triu(m.G,k=1,format="coo")
keep=-edges.data>=1.
assert keep.any() and np.any((edges.data<0)&~keep)
graph=coo_matrix((np.ones(int(keep.sum())),(edges.row[keep],edges.col[keep])),shape=edges.shape)
_,labels=connected_components(graph,directed=False)
state=equipotential_reference_state(m,V,1.)
assert np.array_equal(state.rounded_potential_V(),V)
np.testing.assert_array_equal(state.reference_V.astype(np.longdouble)+
    state.correction_V.astype(np.longdouble),V.astype(np.longdouble))
assert np.array_equal(state.reference_V[edges.row[keep]],state.reference_V[edges.col[keep]])
print("reference",json.dumps({"selected_edges":int(keep.sum()),
    "min_selected_S":float((-edges.data[keep]).min()),
    "max_unselected_positive_S":float((-edges.data[(edges.data<0)&~keep]).max()),
    "component_sizes":sorted(np.bincount(labels).tolist(),reverse=True)[:20],
    "terminal_components":labels[m.fixed_idx].tolist(),
    "correction_inf_V":float(np.max(np.abs(state.correction_V)))},indent=2),flush=True)
solver=SplitEQSSolver(m)
controls=split_newton_controls(p.cfg["temporal2d"]["newton"])
print("split_controls",controls,flush=True)
dep=m.deposition_result(V)
split_dep=m.deposition_from_gap_fields(solver.fields(state))
print("seed_source_diff_inf_A",float(np.max(np.abs(dep.current_A-split_dep.current_A))),
      "seed_field_diff_inf_V_m",float(np.max(np.abs(m.gap_effective_fields(V).reshape(-1)-solver.fields(state).reshape(-1)))),
      "seed_dc_edge_residual_A",solver.stationary_residual_inf_A(state),flush=True)
np.savez(root/"seed_split_coordinates.npz",reference_V=state.reference_V,
    correction_V=state.correction_V,ordinary_V=V)
# One existing split advance, no second attempt or tolerance change.
try:
    report=solver.step(state,0.002,**controls)
except Exception as error:
    tb=error.__traceback__
    loc=None
    while tb is not None:
        if tb.tb_frame.f_code.co_name=="_solve":
            loc=tb.tb_frame.f_locals
        tb=tb.tb_next
    if loc is not None:
        try:
            s=loc["state"]
            d,curr,disp,R,err=loc["evaluate"](s)
            _,scale=solver.g.balance(solver.g.drops(s))
            change=s.correction_V.astype(np.longdouble)-state.correction_V.astype(np.longdouble)
            _,cs=solver.c.balance((change[solver.c.u]-change[solver.c.v])/0.002)
            scale+=cs+np.abs(d.current_A)
            limits=controls["current_atol_A"]+controls["current_rtol"]*scale[m.free_idx]
            norm=np.abs(R[m.free_idx])/limits
            i=int(m.free_idx[np.argmax(norm)])
            print("FAILED_SPLIT",json.dumps({"iteration":str(loc.get("iteration")),
                "error":float(err),"raw_edge_inf_A":float(np.max(np.abs(R[m.free_idx]))),
                "worst_normalized_node":i,"x_mm":float(m.x[i%m.nx]*1e3),
                "z_mm":float(m.z[i//m.nx]*1e3),"G_diag_S":float(m.G[i,i]),
                "C_diag_F":float(m.C[i,i]),"residual_A":float(R[i]),
                "conductive_A":float(curr[i]),"displacement_A":float(disp[i]),
                "deposition_A":float(d.current_A[i]),"scale_A":float(scale[i]),
                "reference_V":float(s.reference_V[i]),"correction_V":float(s.correction_V[i]),
                "delta_inf_V":float(np.max(np.abs(loc["delta"]))) if "delta" in loc else None,
                "merit":str(loc.get("merit")),"last_trial_merit":str(loc.get("trial_merit")),
                "normalized_free_max":float(norm.max())},indent=2),flush=True)
            np.savez(root/"failed_split_iterate.npz",reference_V=s.reference_V,
                correction_V=s.correction_V,residual_A=R,incident_scale_A=scale)
        except Exception:
            print("EXTRACTION_FAILED",flush=True)
            traceback.print_exc()
    raise
print("SPLIT_STEP",json.dumps({"iterations":report.iterations,
    "residual_inf_A":report.free_residual_inf_A,
    "normalized_current_error":report.max_normalized_current_error,
    "source_positive_A":float(report.deposition_current_A[report.deposition_current_A>0].sum()),
    "source_negative_A":float(report.deposition_current_A[report.deposition_current_A<0].sum()),
    "source_net_A":float(report.deposition_current_A.sum()),
    "terminal_reaction_net_A":float(report.reaction_A[m.fixed_idx].sum()),
    "correction_change_inf_V":float(np.max(np.abs(report.state.correction_V-state.correction_V)))},indent=2),flush=True)
assert report.max_normalized_current_error<=1.
np.savez(root/"split_step.npz",reference_V=report.state.reference_V,
    correction_V=report.state.correction_V,conductive_A=report.conductive_current_A,
    displacement_A=report.displacement_current_A,deposition_A=report.deposition_current_A,
    reaction_A=report.reaction_A)
```

Save outside Git as "$run_root/seed_split.py", compile and run once:
```bash
"$PY" -m py_compile "$run_root/seed_split.py"
timeout 240s "$PY" "$run_root/seed_split.py" "$run_root/seed_split" >"$run_root/seed_split.log" 2>&1
# Record actual exit status immediately.
```

Read-only inspection: verify saved seed manifest/hash, exact native config, event order/time, timing counts, digest, snapshot equality, actual feed grouping (material adjacency if possible), original state field/source comparison. For successful step, recompute independent edge balance from reference and correction differences separately and displacement from correction temporal increments, report local/terminal certification and compare rounded companion edge residual; same discrete graph, not new spatial validation. For failure, distinguish seed/representation gate vs split solver exception, report actual error and extracted worst row including correction magnitude/ULP, scale, global terminal error if applicable, and whether source response significant. No extra solve after failure. Record timings and artifact hashes; if seed reaches desired state and one split attempt outcome captured, EXECUTED diagnostic even on split failure; if setup/extraction fails BLOCKED. No claim production success or complete active superstep; no controller acceptance or error estimation in this one implicit advance. Prior results untouched. Before publication verify remote unchanged, commit only docs/audit/RPC-037.md and CONTINUATION.md, update owner CHATGPT/status, normal fast-forward push, verify remote and observed CI. No redundant CI-only commit. Ask user to continue in ChatGPT. No merge to main.

## RPC-037 execution handover

- Starting/tested branch head: `499b10cacf420d70780724e09ef981de7ca2e276`; source tree matches packet code checkpoint `c01fd4baccec785d085c1ccb6459587d09708bab` (documentation-only commit in between). Starting-head push and pull-request CI runs `48066852502` and `48066862010` passed.
- Temporary execution script compiled; bounded seed and one split advance exited 0. Static model reconstruction and independent current checks exited 0. Seed timing: 2,098 rows, 1,044 accepted steps, zero rejected attempts, 28.3651 s point-profile elapsed time. No full active trajectory or controller acceptance was tested.
- Detailed evidence and retained artifact checksums: [docs/audit/RPC-037.md](docs/audit/RPC-037.md). RPC-037 status: **EXECUTED**. Next responsible agent: **CHATGPT**; no further execution authorized. No merge to `main`.


## RPC-038: seeded split active adaptive evolution, physical 100 to 101 s
Reviewed RPC-037 evidence b3206b290bb2fed87c141163167668dc2885248c; only CONTINUATION.md and docs/audit/RPC-037.md changed since tested 499b10ca. Starting CI 48066852502/48066862010 and evidence CI 48074840800/48074854839 success. Seed exactly 100 s, 1044 accepted steps, zero rejects, two events (10 s HV on,100 s flux on), snapshot=final, 4680 nodes/4678 free/2 fixed. Seed not certified passive equilibrium (conductive edge residual 1.80671e-4 A as reported). Coordinate grouping 1 S selected 277 edges, min selected 5.8e6 S vs max unselected 2.38e-8 S, fixed terminal components 96 and 88 nodes, no conductance removed. Exact ordinary seed reconstruction; source difference 9.93e-24 A, field difference 1.86e-9 V/m. Existing split step dt=0.002 s converged in 3 iterations, independently reconstructed currents match, conduction/displacement/deposition infinity norms 2.18665e-9/4.35418e-9/4.48849e-9 A, free edge residual 1.51001e-22 A, normalized local/global errors 6.72999e-6/2.11732e-9, net terminal -9.47138e-26 A. Rounded companion residual 1.11744e-9 A, normalized local/global errors 9.17861e7/9.56263e7, own field/source. Clear evidence split representation necessary for this certificate and viable at one active step; no full trajectory/controller or passive-startup certification. No new algorithm or tolerance change needed yet. Prior RPC-037 single-step state is NOT an adaptive accepted state, so do not start from it.

Use existing adaptive driver in split mode, initial seed = RPC-037 saved exact split coordinates at physical 100 s (before first active advance), constant nominal HV/flux, local elapsed time 0..1 s corresponds physical 100..101 s. First adaptive attempt dt_initial=0.002 s, unchanged native time controls; existing split defaults. Physical target 101 s selected because it is the next native recorded snapshot after flux activation. Native operations after 101 s are outside segment, no events within interval. Explicit local schedule initial HV=flux=1, no events, no equilibrium policies. This is a separate in-memory diagnostic segment, not a native production proposal, full cycle, formal resume or equivalent restart history. Full physical native plan remains 11000 s. No passive repeat or use of rounded step output. Preserve native mesh, materials, closure, feed; change only numerical potential_representation to split in copied config. Record only initial/final snapshots, ordinary snapshot arrays are lossy; authoritative final split reference/correction and checkpoint if incomplete. No analyzer that reads rounded snapshots as authoritative. Keep existing accepted step control including actual potential/field temporal error, no tolerances changed. Use 180 s wall budget and 240 s outer timeout; if clean wall stop retain valid partial result, no resume. If failure record stage, timing and split solver exception, no retry. Prior report's "passive conductive residual" is a DC graph diagnostic, not dynamic balance. No claim passive stage physically certified.

## Historical local execution packet RPC-038
Status: EXECUTED. Source checkpoint b3206b290bb2fed87c141163167668dc2885248c; starting remote head e3cd606ea4329258b4adb757913ea590f6212ba7; owner CHATGPT. The bounded split adaptive segment completed physical 100–101 s in 23 accepted supersteps with no rejects/errors. Active patch observables and DC diagnostics were reconstructed from authoritative split states; limitations and artifacts are in [docs/audit/RPC-038.md](docs/audit/RPC-038.md). No source, configuration, seed, or prior result changed. This does not certify the full native cycle. No further run or source change is authorized by this packet; return to ChatGPT.

The following temporary runner uses actual SlowRPCSimulation, run_transient, SplitVoltageState, save_point_result APIs. Check exact retained hashes and code digest, build once and verify primitive arrays before evolution. Native config equality checked before numerical variant. Use explicit initial schedule; no ideal voltage jump at local t=0. Preserve provenance and map local time to physical time in report. Save final/partial point in isolated directory, not prior native store.

```python
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import sys
import numpy as np
from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.backends.serialization import jsonable
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
from mrpc_sim.shared.operations import OperationSchedule
from mrpc_sim.shared.execution_environment import git_revision
from mrpc_sim.shared.payload_integrity import verify_point_payloads, sha256_file
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, SplitEQSSolver
from mrpc_sim.storage.result_store import save_point_result
from mrpc_sim.storage.timing_log import ExecutionTimingLog, simulation_code_digest

root=Path(sys.argv[1]).resolve()
assert not root.exists()
root.mkdir(parents=True)
prior=Path("/tmp/rpc-eqs-rpc037-runs/seed_split")
seed_dir=prior/"seed_point"
checks={
    "seed_point/manifest.json":"9dc22d59ce03c5a6874bd537aeff6f61b681e2a25dae1c29587b9c00bfbf8e49",
    "seed_point/final_state.npz":"bdd795f02b62cada4dc4b6bdff626c7b36eed6551e68ffa43ceef2150a3a3ead",
    "seed_point/snapshots.npz":"2fbade173842136a8cb877dbc27959a017bb976acf0eb212bb0e54274345331b",
    "seed_split_coordinates.npz":"8fca95a3927179cab8c20200c4047d95a92c08534893f54d96c627cb69b23ce9",
}
for name,digest in checks.items():
    assert sha256_file(prior/name)==digest,name
manifest=json.loads((seed_dir/"manifest.json").read_text())
verify_point_payloads(seed_dir,manifest)
assert simulation_code_digest()==manifest["simulation_input_digest"]
assert manifest["execution"]["completed"]
assert manifest["execution"]["stop_reason"]=="step_count_reached"
assert manifest["execution"]["end_time_s"]==100.
plan=build_proposal_plan(Path("configs/specific/proposals"),
    "disk_spacer_active_solver_assessment",
    abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
assert len(plan.region.points)==1 and plan.stop_policy==FixedTimeStop(11000.)
p=plan.region.points[0]
assert p.point_id=="disk_spacers_direct__p0001" and p.dimension=="2D"
assert jsonable(p.cfg)==manifest["point"]["cfg"]
cfg=deepcopy(p.cfg)
assert cfg["temporal2d"]["newton"].get("potential_representation","absolute")=="absolute"
cfg["temporal2d"]["newton"]["potential_representation"]="split"
variant=replace(p,cfg=cfg)
simulation=SlowRPCSimulation(variant)
m=simulation.model
with np.load(seed_dir/"final_state.npz",allow_pickle=False) as raw:
    for name,value in backend_for_dimension("2D").primitive_spatial_arrays(m).items():
        np.testing.assert_array_equal(raw[name],value)
    old=raw["potential_V"].copy()
with np.load(prior/"seed_split_coordinates.npz",allow_pickle=False) as raw:
    np.testing.assert_array_equal(raw["ordinary_V"],old)
    state=SplitVoltageState(raw["reference_V"],raw["correction_V"])
np.testing.assert_array_equal(state.rounded_potential_V(),old)
np.testing.assert_array_equal(state.reference_V.astype(np.longdouble)+
    state.correction_V.astype(np.longdouble),old.astype(np.longdouble))
assert m.N==4680 and len(m.fixed_idx)==2
m.apply_operations(hv_scale=1.,flux_scale=1.,potential_V=None)
assert np.array_equal(state.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(state.correction_V[m.fixed_idx])
assert np.count_nonzero(m.local_flux_Hz_cm2)==60
schedule=OperationSchedule(events=(),initial_hv_scale=1.,initial_flux_scale=1.)
recording=replace(plan.recording_policy,snapshot_times_s=(0.,1.))
stop=WallClockStop(180.,1.,FixedTimeStop(1.))
provenance={"method":"RPC-037 exact ordinary seed in verified split coordinates",
    "source_point":str(seed_dir),"source_hashes":checks,
    "physical_time_offset_s":100.,"source_end_time_s":100.,
    "reference_grouping_threshold_S":1.}
print("seeded_segment",json.dumps({"point":variant.point_id,
    "cfg":cfg,"schedule":schedule.as_dict(),"stop":str(stop),
    "recording":str(recording),"provenance":provenance},default=str),flush=True)
with ExecutionTimingLog(root/"execution_timing.csv",{
    "proposal_id":plan.proposal_id,"run_id":"rpc038_seeded_segment",
    "point_id":p.point_id,"dimension":"2D","code_revision":git_revision(),
    "code_digest":simulation_code_digest(),
}) as timing:
    result=simulation.run_transient(stop_policy=stop,recording_policy=recording,
        operation_schedule=schedule,initial_potential_V=state,
        initial_state_source="provided",initial_seed_provenance=provenance,
        timing_callback=timing.write)
point=save_point_result(result,root/"segment_point")
out=json.loads((point/"manifest.json").read_text())
verify_point_payloads(point,out)
assert result.potential_reference_V is not None
assert result.potential_correction_V is not None
final=SplitVoltageState(result.potential_reference_V,result.potential_correction_V)
np.testing.assert_array_equal(final.reference_V,state.reference_V)
np.testing.assert_array_equal(final.rounded_potential_V(),result.final_potential_V)
np.testing.assert_array_equal(result.snapshots[0.],old)
assert not result.applied_operation_events
assert np.array_equal(final.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(final.correction_V[m.fixed_idx])
solver=SplitEQSSolver(m)
def metrics(s):
    f=solver.fields(s)
    dep=m.deposition_from_gap_fields(f)
    return {"field_shape":f.shape,"field_min_V_m":float(np.min(f)),
        "field_max_V_m":float(np.max(f)),"source_inf_A":float(np.max(np.abs(dep.current_A))),
        "source_positive_A":float(dep.current_A[dep.current_A>0].sum()),
        "source_negative_A":float(dep.current_A[dep.current_A<0].sum()),
        "source_net_A":float(dep.current_A.sum()),
        "dc_edge_residual_A":solver.stationary_residual_inf_A(s)}
print("SEGMENT",json.dumps({"completed":result.completed,"stop_reason":result.stop_reason,
    "elapsed_physical_s":result.end_time_s,"absolute_physical_end_s":100.+result.end_time_s,
    "supersteps":result.supersteps,"initial":metrics(state),"final":metrics(final),
    "correction_change_inf_V":float(np.max(np.abs(final.correction_V-state.correction_V))),
    "snapshot_times_s":list(result.snapshots)},indent=2),flush=True)
if result.completed:
    assert result.end_time_s==1. and result.stop_reason=="fixed_time_reached"
    np.testing.assert_array_equal(result.snapshots[1.],result.final_potential_V)
else:
    assert result.stop_reason=="wall_clock_limit_reached"
    assert result.resume_checkpoint is not None
```

Save as "$run_root/segment.py" outside Git. Compile then invoke once:
```bash
"$PY" -m py_compile "$run_root/segment.py"
timeout 240s "$PY" "$run_root/segment.py" "$run_root/segment" >"$run_root/segment.log" 2>&1
# Record actual exit status immediately; inspect preserved artifacts even on exception.
```

Read-only inspection: verify original seed files unchanged, rebuilt primitive arrays, final split pair and rounded companion, provenance and actual times; timing rows and counts, first attempt full/first_half/second_half, accepted/rejected/solver_error statuses, max normalized potential/field errors and hard signed field-change limit, min/median/max dt, iteration data and wall/RSS. If solver fails before persistence, inspect exact log and timing (local physical time plus 100), no assumption final state available. If clean wall stop preserve verified checkpoint, no resume. For saved state report gas-active patch area-weighted gap field/voltage and current density, blocked patches separately, actual source balance and terminal values; reconstruct from authoritative split fields, compare rounded companion as diagnostic only. Report initial and final DC residual explicitly not dynamic certificate. Each split implicit advance returns existing local/global certificate when successful; timing does not store per-advance residual vectors; do not claim independent accepted-trajectory dynamic certification without retained half-step states. No new solver calls in inspection. If useful, read source to report actual split timing fields and limits, not fabricated summaries. Report artifact paths/hashes, and whether local clock shifted as planned. Successful segment or clean wall stop with usable evidence EXECUTED; unexpected failure or setup mismatch BLOCKED. No further run. Next ChatGPT decision depends on adaptive acceptance and cost; extend active segment only if justified; full split startup/event handling and precision-preserving snapshot analysis remain distinct work. Before publication verify remote unchanged, commit only docs/audit/RPC-038.md and CONTINUATION.md, update owner CHATGPT/status, normal fast-forward push, verify remote and observed CI. No redundant CI-only commit. Ask user to continue in ChatGPT. No merge to main.

## RPC-038 execution handover

- Starting/tested branch head: `e3cd606ea4329258b4adb757913ea590f6212ba7`; source code matches packet checkpoint `b3206b290bb2fed87c141163167668dc2885248c` (documentation-only commit in between). Starting-head push and pull-request CI runs `48097607918` and `48097624505` passed.
- The prescribed runner compiled and completed. One 1 s segment reached physical 101 s with 23 accepted supersteps, zero rejected attempts, and zero solver errors. Read-only payload and active-patch inspections passed; the original seed hashes still match. No full proposal, adaptive segment extension, or local test suite was run.
- Details, limitations, and artifact hashes are in [docs/audit/RPC-038.md](docs/audit/RPC-038.md). RPC-038 status: **EXECUTED**. Next responsible agent: **CHATGPT**. No further execution authorized; no merge to `main`.


## RPC-039: extended seeded active evolution, physical 101 to 500 s
Reviewed RPC-038 evidence 0e9ccc5eab6047e9b11556a30d2c0cfeb9bff4fe; only CONTINUATION.md and docs/audit/RPC-038.md changed since tested e3cd606e. Source CI 48097607918/48097624505 and evidence CI 48103849572/48103869819 completed/success. Native physical inputs retained; only copied cfg.temporal2d.newton.potential_representation="split". Segment local 0..1 s (physical 100..101 s) completed 23 accepted supersteps, no rejects or solver errors; 69 implicit solves, 2–3 Newton iterations; dt min/median/max 0.002/0.064/0.064 s, last 0.01 s. Profile solver-attempt elapsed 6.3160 s, peak RSS 89.73 MiB. Max normalized potential/temporal error 0.0332071, native potential atol 1 V/rtol 1e-3; gap-field temporal check disabled (atol unset), hard signed field-change check disabled, observed relative field magnitude change 8.10755e-5..1.87179e-3. Zero field-error timing values are not proof field accuracy. Initial/final split pairs verified, fixed [0,2000] V, unchanged reference. 50 active gas patches, total area 0.01739 m2; 54 inactive/blocked nominal area 0.00261 m2 (10 spacer,44 exterior). Local flux nonzero count 60 is not the active gas patch count. At 100/101 s mean signed field 9.9999572e6/9.8037608e6 V/m; mean gap voltage 1999.9914/1960.7522 V; mean j 3.74333e-10/2.94033e-10 A/cm2, +/- deposition 6.50965e-8/5.11324e-8 A, net zero. Source differences from RPC-037 failed iterate and single-step report need not match seed and adaptive endpoint; compare like states. DC free residual 1.80671e-4 -> 2.31273e-9 A, final terminal DC -/+2.39721e-8 A, net ~2.82e-16 A; rounded final DC residual 1.51033e-8 A, rounded terminal residual asymmetry. Not independent dynamic certificate or equilibrium. No measured detector data. Each successful split implicit advance passed existing solver checks; individual half-step states not stored. Close first adaptive-second objective.

Next test one extended segment from exact stored RPC-038 final split pair at physical 101 s to next native snapshot 500 s (local elapsed 399 s). Initial controller dt resets to native dt_initial, not a byte-identical restart; no new HV or flux events, constant nominal scales. Native physical controls unchanged, no reference rebasing, preserve separate arrays. No repeat of seed or earlier second. Use 180 s wall budget and 240 s outer timeout; actual progress not promised. A valid wall stop with usable persisted checkpoint is evidence, not completion; no resume in this packet. No attempt to claim plateau equilibrium from endpoint alone. Compare final DC residual and terminal reaction, active-area weighted voltage/current and field distribution against RPC-038 and nominal. If possible report near-spacer vs away columns with explicit masks and represented areas, no new geometry. No full cycle or 3D. Snapshot arrays remain lossy; authoritative final split pair is required for electrical metrics. Defer full split HV startup and later event handling, and split snapshot analysis changes until active plateau operability reviewed. No source modifications warranted by RPC-038.

## Historical local execution packet RPC-039
Status: BLOCKED. Code checkpoint 0e9ccc5eab6047e9b11556a30d2c0cfeb9bff4fe; owner CHATGPT. The exact persisted RPC-038 final split pair specified below is missing at `/tmp/rpc-eqs-rpc038-runs/segment/segment_point`; read-only searches under `/tmp` and the repository found no `segment_point` directory. Do not substitute rounded snapshots or RPC-037 state. No runner compilation, test, or evolution was performed. See [docs/audit/RPC-039.md](docs/audit/RPC-039.md) for commands and evidence. The packet remains blocked until CHATGPT restores the authoritative artifacts or provides a replacement packet. If unblocked, its original scope remains one adaptive split segment physical 101..500 s, no other evolution or tests; 240 s outer timeout including 180 s wall budget, 120 s total read-only inspection. Only evidence and CONTINUATION.md may be committed. Preserve the original checkout and all prior outputs. No source/config modifications, tolerance changes, ramp, passive rerun, resume, split threshold sweep or 3D.

Use actual persisted RPC-038 final pair, not rounded snapshot or RPC-037 single-step state. Verify previous manifest, payloads, native copied cfg and exact rebuilt arrays. The explicit local schedule is constant HV and flux, no events, final time 399 s. Retain only local 0/final target snapshots as in RPC-038. Persist final and/or incomplete checkpoint separately. Use existing split defaults. The original source physical offset and native plan are recorded; no claim exact native controller continuation.

```python
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import sys
import numpy as np
from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.backends.serialization import jsonable
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
from mrpc_sim.shared.operations import OperationSchedule
from mrpc_sim.shared.execution_environment import git_revision
from mrpc_sim.shared.payload_integrity import verify_point_payloads, sha256_file
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, SplitEQSSolver
from mrpc_sim.storage.result_store import save_point_result
from mrpc_sim.storage.timing_log import ExecutionTimingLog, simulation_code_digest

root=Path(sys.argv[1]).resolve()
assert not root.exists()
root.mkdir(parents=True)
prior=Path("/tmp/rpc-eqs-rpc038-runs/segment/segment_point")
checks={
    "manifest.json":"bfa3c0131648c29e0ba3122d336dd9bb1420eac26bbe141975ad58541ce6e65f",
    "final_state.npz":"7de1d357283233d6066847066023fef4f486337819d7a1ad88bfdca5d0fcdada",
    "snapshots.npz":"87d12c20d40a12731c3e0210748a47e5d14b7b4c3e898c8558c03f11ea496945",
    "diagnostics.npz":"8558c664a48117e847d80dc6df592d1a2609715bc3dddf38e4d9e63bebd1eaa9",
}
for name,digest in checks.items():
    assert sha256_file(prior/name)==digest,name
manifest=json.loads((prior/"manifest.json").read_text())
verify_point_payloads(prior,manifest)
assert simulation_code_digest()==manifest["simulation_input_digest"]
ex=manifest["execution"]
assert ex["completed"] and ex["stop_reason"]=="fixed_time_reached"
assert ex["end_time_s"]==1.
assert ex["initial_seed_provenance"]["physical_time_offset_s"]==100.
assert not ex["applied_operation_events"]
schedule=OperationSchedule(events=(),initial_hv_scale=1.,initial_flux_scale=1.)
assert ex["operation_schedule"]==schedule.as_dict()
plan=build_proposal_plan(Path("configs/specific/proposals"),
    "disk_spacer_active_solver_assessment",
    abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
assert len(plan.region.points)==1 and plan.stop_policy==FixedTimeStop(11000.)
p=plan.region.points[0]
assert p.point_id=="disk_spacers_direct__p0001" and p.dimension=="2D"
cfg=deepcopy(p.cfg)
assert cfg["temporal2d"]["newton"].get("potential_representation","absolute")=="absolute"
cfg["temporal2d"]["newton"]["potential_representation"]="split"
assert jsonable(cfg)==manifest["point"]["cfg"]
variant=replace(p,cfg=cfg)
simulation=SlowRPCSimulation(variant)
m=simulation.model
with np.load(prior/"final_state.npz",allow_pickle=False) as raw:
    for name,value in backend_for_dimension("2D").primitive_spatial_arrays(m).items():
        np.testing.assert_array_equal(raw[name],value)
    state=SplitVoltageState.from_stored(raw)
    assert state is not None
    old=raw["potential_V"].copy()
np.testing.assert_array_equal(state.rounded_potential_V(),old)
assert m.N==4680 and len(m.fixed_idx)==2
m.apply_operations(hv_scale=1.,flux_scale=1.,potential_V=None)
assert np.array_equal(state.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(state.correction_V[m.fixed_idx])
assert np.count_nonzero(m.local_flux_Hz_cm2)==60
recording=replace(plan.recording_policy,snapshot_times_s=(0.,399.))
stop=WallClockStop(180.,399.,FixedTimeStop(399.))
provenance={"method":"RPC-038 exact stored final split pair",
    "source_point":str(prior),"source_hashes":checks,
    "physical_time_offset_s":101.,"source_local_end_time_s":1.,
    "source_physical_end_time_s":101.,
    "controller_restart":"native dt_initial; not exact checkpoint resume"}
print("seeded_segment",json.dumps({"point":variant.point_id,
    "cfg":cfg,"schedule":schedule.as_dict(),"stop":str(stop),
    "recording":str(recording),"provenance":provenance},default=str),flush=True)
with ExecutionTimingLog(root/"execution_timing.csv",{
    "proposal_id":plan.proposal_id,"run_id":"rpc039_seeded_segment",
    "point_id":p.point_id,"dimension":"2D","code_revision":git_revision(),
    "code_digest":simulation_code_digest(),
}) as timing:
    result=simulation.run_transient(stop_policy=stop,recording_policy=recording,
        operation_schedule=schedule,initial_potential_V=state,
        initial_state_source="provided",initial_seed_provenance=provenance,
        timing_callback=timing.write)
point=save_point_result(result,root/"segment_point")
out=json.loads((point/"manifest.json").read_text())
verify_point_payloads(point,out)
assert result.potential_reference_V is not None
assert result.potential_correction_V is not None
final=SplitVoltageState(result.potential_reference_V,result.potential_correction_V)
np.testing.assert_array_equal(final.reference_V,state.reference_V)
np.testing.assert_array_equal(final.rounded_potential_V(),result.final_potential_V)
np.testing.assert_array_equal(result.snapshots[0.],old)
assert not result.applied_operation_events
assert np.array_equal(final.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(final.correction_V[m.fixed_idx])
solver=SplitEQSSolver(m)
def metrics(s):
    f=solver.fields(s)
    dep=m.deposition_from_gap_fields(f)
    return {"field_shape":f.shape,"field_min_V_m":float(np.min(f)),
        "field_max_V_m":float(np.max(f)),"source_inf_A":float(np.max(np.abs(dep.current_A))),
        "source_positive_A":float(dep.current_A[dep.current_A>0].sum()),
        "source_negative_A":float(dep.current_A[dep.current_A<0].sum()),
        "source_net_A":float(dep.current_A.sum()),
        "dc_edge_residual_A":solver.stationary_residual_inf_A(s)}
print("SEGMENT",json.dumps({"completed":result.completed,"stop_reason":result.stop_reason,
    "elapsed_physical_s":result.end_time_s,"absolute_physical_end_s":101.+result.end_time_s,
    "supersteps":result.supersteps,"initial":metrics(state),"final":metrics(final),
    "correction_change_inf_V":float(np.max(np.abs(final.correction_V-state.correction_V))),
    "snapshot_times_s":list(result.snapshots)},indent=2),flush=True)
if result.completed:
    assert result.end_time_s==399. and result.stop_reason=="fixed_time_reached"
    np.testing.assert_array_equal(result.snapshots[399.],result.final_potential_V)
else:
    assert result.stop_reason=="wall_clock_limit_reached"
    assert result.resume_checkpoint is not None
```

Save as "$run_root/segment.py" outside Git. Compile then invoke once:
```bash
"$PY" -m py_compile "$run_root/segment.py"
timeout 240s "$PY" "$run_root/segment.py" "$run_root/segment" >"$run_root/segment.log" 2>&1
# Record actual exit status immediately; inspect preserved artifacts even on exception.
```

Read-only inspection <=120 s total: reuse/adapt existing RPC-038 postcheck.py and timing_summary.py outside Git (inspect actual code, do not overwrite originals). Use RPC-038 final split pair as initial, no ordinary reconstitution, report exact point/provenance/hash and unchanged source files, actual physical endpoint (101+local), timing counts, full/half implicit iteration counts, min/median/max dt, normalized error range, active/disabled controller checks, signed limiter status, timing/RSS, actual rejected/error stage. If failure before persistence use timing/log only, no fabricated final state, no retry. If completed or clean wall stop, compare initial and final authoritative fields and source: active gas patch areas, blocked/exterior classification, active-area weighted gap voltage/current density, field ranges, positive/negative/net deposition, free and fixed DC edge residuals, terminal values; rounded companion comparison separately. Confirm initial values reproduce RPC-038 final within reported precision. If possible report near-spacer vs away areas and metrics using explicit physical regions and positive overlap (not required if masks unavailable); distinguish 2D nominal depth and local charge closure from experiment. Do not equate DC residual with dynamic conservation or stationary convergence; no independent dynamic certification without retained half steps. Report all retained hashes, exact actual result and limitations. No common or specific analyzer based on rounded intermediate snapshots. Successful segment or usable clean wall stop EXECUTED, unexpected failure/setup mismatch BLOCKED. No further run or resume. Before publication verify remote unchanged, commit only docs/audit/RPC-039.md and CONTINUATION.md, update owner CHATGPT/status, normal fast-forward push, verify remote and observed CI. No redundant CI-only commit. Ask user to continue in ChatGPT. No merge to main.

## RPC-039 execution handover

- Starting and tested branch head: `f326a6b96798dc06da5ab7c8971bc691b6dc96f8`; audit branch stayed unchanged during execution. Origin is `https://github.com/csoneira/rpc-electroquasistatic-simulation.git`.
- The exact RPC-038 seed directory and all expected payloads were absent. `ls -la` reported no `/tmp/rpc-eqs-rpc038-runs` path; `find` under `/tmp` and the repository found no `segment_point` directory.
- No syntax check, tests, simulation, or post-run inspection was performed because the required authoritative split pair could not be verified. No substitute seed was used. Existing virtual environment and source tree are present.
- Details are in [docs/audit/RPC-039.md](docs/audit/RPC-039.md). RPC-039 status: **BLOCKED**. Next responsible agent: **CHATGPT**, to restore the exact seed or issue a replacement packet. No source/config changes or merge to `main`.


## RPC-040: durable artifact recovery and bounded extended active evolution
Reviewed RPC-039 evidence 89457ab4cbe4eed3c847a5d87f6bb22e4b16bb26; only CONTINUATION.md and docs/audit/RPC-039.md changed since tested f326a6b9. Source CI 48109321274/48109334920 and evidence CI 48259312126/48259324465 completed/success. RPC-039 BLOCKED before compilation/evolution: /tmp/rpc-eqs-rpc038-runs absent; targeted searches under /tmp and repository found no segment_point. Not a new solver failure. Cause of disappearance not established (do not claim reboot/cleanup proven). RPC-037/038 verified numerical evidence remains valid, but earlier raw states cannot be assumed present. Temporary directory retention was an inadequate handover decision. From RPC-040 onward all continuation-critical raw states, scripts, logs, manifests, checksums and inspection reports must be retained in a dedicated durable local directory outside the repository and outside /tmp, e.g. $HOME/rpc-eqs-audit-artifacts, unique run subdirectory. Never commit large raw artifacts. If this path is unsuitable (quota, permissions, ephemeral home), stop before expensive run and report actual storage constraint. Do not delete or overwrite old stores. Durable local storage is not a backup guarantee; check source paths and hashes at each handover, record absolute path and SHA-256. Prefer existing exact original state if recovered. If not, use exact RPC-037 100 s seed if found, or regenerate bounded native ordinary passive prefix once from unchanged inputs. A regenerated seed is new evidence, not hash-identical recovery. Do not try to infer small corrections from a rounded active snapshot. For 100 s seed, original ordinary state is specifically authorized as the physical initial condition, convert with the same verified 1 S grouping; no active rounded export used. Do not repeat RPC-037 isolated split step or RPC-038 as separate evolutions. If starting at 100 s, one adaptive segment includes the 101 s snapshot and extends to physical 500 s; 101 s rounded snapshot is only a comparison for ordinary gap fields, not authoritative electrical state. If exact RPC-038 seed recovered, segment starts 101 s. Both use same physical model, native time controls, existing split tolerances, no production changes; controller starts at native dt_initial. These are seeded diagnostic segments, not formal native restart or full cycle. Preserve newly prepared seed even if extension fails. No speculative solver modifications.

## Historical local execution packet RPC-040
Status: EXECUTED. Code checkpoint 89457ab4cbe4eed3c847a5d87f6bb22e4b16bb26; owner CHATGPT. One regenerated 100 s ordinary seed and one split adaptive segment to physical 500 s completed; no further evolution or tests authorized. Evidence and full retained artifact paths/hashes are in [docs/audit/RPC-040.md](docs/audit/RPC-040.md). Preserve the dirty checkout, both stashes and all prior outputs. Only the evidence report and this handover may be committed. No source/config changes, resume, ramp, 3D or merge to main.

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short --branch
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor 89457ab4cbe4eed3c847a5d87f6bb22e4b16bb26 "$head_sha"
git diff --name-only 89457ab4cbe4eed3c847a5d87f6bb22e4b16bb26 "$head_sha"
PY="$PWD/.venv/bin/python"
test -x "$PY"
# Check prior commands' exit statuses, expected diff and CI before proceeding.
umask 077
artifact_root="$HOME/rpc-eqs-audit-artifacts"
mkdir -p "$artifact_root"
df -h "$artifact_root" "$PWD"
# Verify writable persistent destination and sufficient free space (at least 1 GiB).
run_root=$(mktemp -d "$artifact_root/rpc040-XXXXXXXX")
audit_dir=$(mktemp -d)
git worktree add --detach --no-checkout "$audit_dir" "$head_sha"
git -C "$audit_dir" sparse-checkout set --cone software configs data docs/audit
git -C "$audit_dir" checkout --detach "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
export MPLBACKEND=Agg
printf 'DURABLE_ARTIFACT_ROOT=%s\n' "$run_root"
```

Search bounded known prior locations /tmp/rpc-eqs-rpc038-runs/segment/segment_point, /tmp/rpc-eqs-rpc037-runs/seed_split, and if existing, the dedicated artifact root for alternate copies. No broad personal filesystem search or destructive operations. Record actual inventory. Choose one mode:
- rpc038: complete exact original 101 s split point available, verify four hashes from RPC-038 below and all manifest payload checksums. Copy the full point directory to "$run_root/recovered101" without overwrite, verify copy. No seed evolution.
- rpc037: exact original 100 s seed_point plus seed_split_coordinates.npz available, verify four hashes from RPC-037 below and all payloads. Copy entire seed_point and coordinates to "$run_root/recovered100" without overwrite. No seed evolution.
- regenerated: if neither exact source is available, use seed_prepare.py below, derived verbatim from successful RPC-037 runner with final isolated split advance removed and source digest assertion added. Save outputs at "$run_root/prepared100". Original files absent/inaccessible and recovery choice recorded. If candidate exists but fails checksum, document mismatch, do not use or overwrite it; if no independently valid alternative and integrity cannot be established, stop rather than silently substitute. A newly generated seed must satisfy the exact event/time/step-count and geometry checks and reproduce reported 100 s seed field/current to relative 1e-5 (diagnostic reproducibility guard, not experimental or solver tolerance). Do not require old byte hashes on regenerated arrays, record new hashes and distinguish provenance.

Save only if regeneration needed as "$run_root/seed_prepare.py":
```python
from pathlib import Path
import json
import sys
import traceback
import numpy as np
from scipy.sparse import triu, coo_matrix
from scipy.sparse.csgraph import connected_components
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.run_contracts import FixedTimeStop, StepCountStop, WallClockStop
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import execute_point
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitEQSSolver, equipotential_reference_state, split_newton_controls,
)
from mrpc_sim.storage.result_store import save_point_result
from mrpc_sim.storage.timing_log import ExecutionTimingLog, simulation_code_digest
from mrpc_sim.shared.payload_integrity import verify_point_payloads
from mrpc_sim.shared.execution_environment import git_revision

root=Path(sys.argv[1]).resolve()
assert not root.exists()
root.mkdir(parents=True)
assert simulation_code_digest()=="bac2af6bf383fe66e35426111f73012a06e476aaa21838e0148c59f418b0e8bf"
plan=build_proposal_plan(Path("configs/specific/proposals"),
    "disk_spacer_active_solver_assessment",
    abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
assert len(plan.region.points)==1 and plan.stop_policy==FixedTimeStop(11000.)
p=plan.region.points[0]
assert p.point_id=="disk_spacers_direct__p0001" and p.dimension=="2D"
assert p.spacer_shape=="disk" and p.rate_hz_cm2==1000. and p.rho_ohm_cm==2.1e10
assert p.cfg["hv_feed"] is not None
assert p.cfg["temporal2d"]["newton"].get("potential_representation","absolute")=="absolute"
stop=WallClockStop(180.,11000.,StepCountStop(1044,11000.))
print("seed_stop",stop,"native_schedule",plan.operation_schedule,
      "recording",plan.recording_policy,flush=True)
with ExecutionTimingLog(root/"seed_timing.csv",{
    "proposal_id":plan.proposal_id,"run_id":"rpc037_seed",
    "point_id":p.point_id,"dimension":"2D",
    "code_revision":git_revision(),"code_digest":simulation_code_digest(),
}) as timing:
    result=execute_point(p,stop,recording_policy=plan.recording_policy,
        operation_schedule=plan.operation_schedule,timing_callback=timing.write)
print("seed",result.completed,result.stop_reason,result.end_time_s,
      result.supersteps,result.applied_operation_events,flush=True)
point=save_point_result(result,root/"seed_point")
manifest=json.loads((point/"manifest.json").read_text())
verify_point_payloads(point,manifest)
assert result.completed and result.stop_reason=="step_count_reached"
assert result.end_time_s==100. and result.supersteps==1044
assert result.potential_reference_V is None
assert [e["time_s"] for e in result.applied_operation_events]==[10.,100.]
assert result.applied_operation_events[-1]["hv_scale"]==1.
assert result.applied_operation_events[-1]["flux_scale"]==1.
m=result.model
V=result.final_potential_V.copy()
assert m.N==4680 and len(m.fixed_idx)==2
assert np.isfinite(V).all() and np.array_equal(V[m.fixed_idx],m.fixed_V)
assert np.count_nonzero(m.local_flux_Hz_cm2)==60
assert np.array_equal(result.snapshots[100.],V)
edges=triu(m.G,k=1,format="coo")
keep=-edges.data>=1.
assert keep.any() and np.any((edges.data<0)&~keep)
graph=coo_matrix((np.ones(int(keep.sum())),(edges.row[keep],edges.col[keep])),shape=edges.shape)
_,labels=connected_components(graph,directed=False)
state=equipotential_reference_state(m,V,1.)
assert np.array_equal(state.rounded_potential_V(),V)
np.testing.assert_array_equal(state.reference_V.astype(np.longdouble)+
    state.correction_V.astype(np.longdouble),V.astype(np.longdouble))
assert np.array_equal(state.reference_V[edges.row[keep]],state.reference_V[edges.col[keep]])
print("reference",json.dumps({"selected_edges":int(keep.sum()),
    "min_selected_S":float((-edges.data[keep]).min()),
    "max_unselected_positive_S":float((-edges.data[(edges.data<0)&~keep]).max()),
    "component_sizes":sorted(np.bincount(labels).tolist(),reverse=True)[:20],
    "terminal_components":labels[m.fixed_idx].tolist(),
    "correction_inf_V":float(np.max(np.abs(state.correction_V)))},indent=2),flush=True)
solver=SplitEQSSolver(m)
controls=split_newton_controls(p.cfg["temporal2d"]["newton"])
print("split_controls",controls,flush=True)
dep=m.deposition_result(V)
split_dep=m.deposition_from_gap_fields(solver.fields(state))
print("seed_source_diff_inf_A",float(np.max(np.abs(dep.current_A-split_dep.current_A))),
      "seed_field_diff_inf_V_m",float(np.max(np.abs(m.gap_effective_fields(V).reshape(-1)-solver.fields(state).reshape(-1)))),
      "seed_dc_edge_residual_A",solver.stationary_residual_inf_A(state),flush=True)
np.savez(root/"seed_split_coordinates.npz",reference_V=state.reference_V,
    correction_V=state.correction_V,ordinary_V=V)

print("REGENERATED_SEED_READY",flush=True)
```

```bash
# Only for regenerated mode; stop on nonzero exit.
"$PY" -m py_compile "$run_root/seed_prepare.py"
timeout 240s "$PY" "$run_root/seed_prepare.py" "$run_root/prepared100" >"$run_root/seed_prepare.log" 2>&1
# Record actual exit status. Never launch extension if preparation fails.
```

Save "$run_root/active_segment.py" below. Argument 1 = fresh output segment path, 2 = mode (rpc038/rpc037/regenerated), 3 = copied durable source directory (recovered101 or recovered100 or prepared100). It verifies original hashes for recovered modes and actual new seed payloads for regeneration, then executes exactly one bounded active segment. It checks same producing digest and config, exact spatial arrays, actual operations and split pair, compares weighted seed field and source sum to prior report; relative 1e-5 guard applies to all modes. Record actual mode and provenance. Seed DC residual may not reproduce exactly on a different numerical environment, report rather than claim physical certification. Geometry active area uses positive patch area and nonblocked mask. Total positive assembled nodal source / active area converts A/m2 to A/cm2 by 1e-4; for this local closure and neutral opposing plate deposition, compare prior mean gap current density, explicitly report as area-normalized positive source (not a general nonlocal closure observable).

```python
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import sys
import numpy as np
from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.backends.serialization import jsonable
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
from mrpc_sim.shared.operations import OperationSchedule
from mrpc_sim.shared.execution_environment import git_revision
from mrpc_sim.shared.payload_integrity import verify_point_payloads, sha256_file
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, SplitEQSSolver
from mrpc_sim.storage.result_store import save_point_result
from mrpc_sim.storage.timing_log import ExecutionTimingLog, simulation_code_digest

root=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
prior=Path(sys.argv[3]).resolve()
assert mode in {"rpc038","rpc037","regenerated"}
assert not root.exists()
root.mkdir(parents=True)
digest="bac2af6bf383fe66e35426111f73012a06e476aaa21838e0148c59f418b0e8bf"
assert simulation_code_digest()==digest
if mode=="rpc038":
    source=prior
    known={
        "manifest.json":"bfa3c0131648c29e0ba3122d336dd9bb1420eac26bbe141975ad58541ce6e65f",
        "final_state.npz":"7de1d357283233d6066847066023fef4f486337819d7a1ad88bfdca5d0fcdada",
        "snapshots.npz":"87d12c20d40a12731c3e0210748a47e5d14b7b4c3e898c8558c03f11ea496945",
        "diagnostics.npz":"8558c664a48117e847d80dc6df592d1a2609715bc3dddf38e4d9e63bebd1eaa9",
    }
    names=list(known)
    offset=101.
else:
    source=prior/"seed_point"
    known={
        "seed_point/manifest.json":"9dc22d59ce03c5a6874bd537aeff6f61b681e2a25dae1c29587b9c00bfbf8e49",
        "seed_point/final_state.npz":"bdd795f02b62cada4dc4b6bdff626c7b36eed6551e68ffa43ceef2150a3a3ead",
        "seed_point/snapshots.npz":"2fbade173842136a8cb877dbc27959a017bb976acf0eb212bb0e54274345331b",
        "seed_split_coordinates.npz":"8fca95a3927179cab8c20200c4047d95a92c08534893f54d96c627cb69b23ce9",
    }
    names=list(known)+["seed_point/diagnostics.npz"]
    offset=100.
checks={name:sha256_file(prior/name) for name in names}
if mode!="regenerated":
    assert all(checks[k]==v for k,v in known.items())
manifest=json.loads((source/"manifest.json").read_text())
verify_point_payloads(source,manifest)
assert manifest["simulation_input_digest"]==digest
ex=manifest["execution"]
assert ex["completed"]
schedule=OperationSchedule(events=(),initial_hv_scale=1.,initial_flux_scale=1.)
if mode=="rpc038":
    assert ex["stop_reason"]=="fixed_time_reached" and ex["end_time_s"]==1.
    assert ex["initial_seed_provenance"]["physical_time_offset_s"]==100.
    assert ex["operation_schedule"]==schedule.as_dict() and not ex["applied_operation_events"]
else:
    assert ex["stop_reason"]=="step_count_reached" and ex["end_time_s"]==100.
    assert ex["supersteps"]==1044
    assert [e["time_s"] for e in ex["applied_operation_events"]]==[10.,100.]
    assert ex["applied_operation_events"][-1]["hv_scale"]==1.
    assert ex["applied_operation_events"][-1]["flux_scale"]==1.
plan=build_proposal_plan(Path("configs/specific/proposals"),
    "disk_spacer_active_solver_assessment",
    abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
assert len(plan.region.points)==1 and plan.stop_policy==FixedTimeStop(11000.)
p=plan.region.points[0]
assert p.point_id=="disk_spacers_direct__p0001" and p.dimension=="2D"
assert p.cfg["hv_feed"] is not None
cfg=deepcopy(p.cfg)
assert cfg["temporal2d"]["newton"].get("potential_representation","absolute")=="absolute"
if mode!="rpc038":
    assert jsonable(cfg)==manifest["point"]["cfg"]
cfg["temporal2d"]["newton"]["potential_representation"]="split"
if mode=="rpc038":
    assert jsonable(cfg)==manifest["point"]["cfg"]
variant=replace(p,cfg=cfg)
simulation=SlowRPCSimulation(variant)
m=simulation.model
with np.load(source/"final_state.npz",allow_pickle=False) as raw:
    for name,value in backend_for_dimension("2D").primitive_spatial_arrays(m).items():
        np.testing.assert_array_equal(raw[name],value)
    old=raw["potential_V"].copy()
    if mode=="rpc038":
        state=SplitVoltageState.from_stored(raw)
        assert state is not None
    else:
        assert SplitVoltageState.from_stored(raw) is None
        with np.load(prior/"seed_split_coordinates.npz",allow_pickle=False) as coords:
            np.testing.assert_array_equal(coords["ordinary_V"],old)
            state=SplitVoltageState(coords["reference_V"],coords["correction_V"])
        np.testing.assert_array_equal(state.reference_V.astype(np.longdouble)+
            state.correction_V.astype(np.longdouble),old.astype(np.longdouble))
np.testing.assert_array_equal(state.rounded_potential_V(),old)
assert m.N==4680 and len(m.fixed_idx)==2
m.apply_operations(hv_scale=1.,flux_scale=1.,potential_V=None)
assert np.array_equal(state.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(state.correction_V[m.fixed_idx])
assert np.count_nonzero(m.local_flux_Hz_cm2)==60
solver=SplitEQSSolver(m)
g=solver.geometry
area=np.asarray(g.patch_area_m2)
active=(area>0)&~np.asarray(g.blocked_columns,dtype=bool)
assert np.count_nonzero(active)==50
A=float(area[active].sum())
np.testing.assert_allclose(A,0.01739,rtol=0.,atol=1e-12)

def metrics(s):
    f=np.asarray(solver.fields(s)).reshape(area.shape)
    dep=m.deposition_from_gap_fields(f)
    positive=float(dep.current_A[dep.current_A>0].sum())
    negative=float(dep.current_A[dep.current_A<0].sum())
    mean=float(np.sum(f[active]*area[active])/A)
    return {"active_area_m2":A,"active_patches":int(active.sum()),
        "mean_field_V_m":mean,"mean_gap_voltage_V":mean*m.gap,
        "active_field_min_V_m":float(f[active].min()),"active_field_max_V_m":float(f[active].max()),
        "source_positive_A":positive,"source_negative_A":negative,
        "source_net_A":float(dep.current_A.sum()),
        "area_normalized_positive_source_A_cm2":positive/A*1e-4,
        "dc_edge_residual_A":solver.stationary_residual_inf_A(s)}
initial=metrics(state)
expected=(9.8037608e6,5.11324e-8) if mode=="rpc038" else (9.9999572e6,6.50965e-8)
print("SEED_METRICS",json.dumps(initial,indent=2),flush=True)
np.testing.assert_allclose([initial["mean_field_V_m"],initial["source_positive_A"]],expected,rtol=1e-5,atol=0.)
duration=500.-offset
snapshots=(0.,duration) if mode=="rpc038" else (0.,1.,duration)
recording=replace(plan.recording_policy,snapshot_times_s=snapshots)
stop=WallClockStop(180.,duration,FixedTimeStop(duration))
provenance={"method":mode,"source_point":str(source),"source_hashes":checks,
    "physical_time_offset_s":offset,"source_physical_end_time_s":offset,
    "controller_restart":"native dt_initial; not exact checkpoint resume"}
print("seeded_segment",json.dumps({"point":variant.point_id,
    "cfg":cfg,"schedule":schedule.as_dict(),"stop":str(stop),
    "recording":str(recording),"provenance":provenance},default=str),flush=True)
with ExecutionTimingLog(root/"execution_timing.csv",{
    "proposal_id":plan.proposal_id,"run_id":"rpc040_seeded_segment",
    "point_id":p.point_id,"dimension":"2D","code_revision":git_revision(),
    "code_digest":digest,
}) as timing:
    result=simulation.run_transient(stop_policy=stop,recording_policy=recording,
        operation_schedule=schedule,initial_potential_V=state,
        initial_state_source="provided",initial_seed_provenance=provenance,
        timing_callback=timing.write)
point=save_point_result(result,root/"segment_point")
out=json.loads((point/"manifest.json").read_text())
verify_point_payloads(point,out)
assert result.potential_reference_V is not None and result.potential_correction_V is not None
final=SplitVoltageState(result.potential_reference_V,result.potential_correction_V)
np.testing.assert_array_equal(final.reference_V,state.reference_V)
np.testing.assert_array_equal(final.rounded_potential_V(),result.final_potential_V)
np.testing.assert_array_equal(result.snapshots[0.],old)
assert not result.applied_operation_events
assert np.array_equal(final.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(final.correction_V[m.fixed_idx])
assert all(sha256_file(prior/k)==v for k,v in checks.items())
print("SEGMENT",json.dumps({"completed":result.completed,"stop_reason":result.stop_reason,
    "elapsed_physical_s":result.end_time_s,"absolute_physical_end_s":offset+result.end_time_s,
    "supersteps":result.supersteps,"initial":initial,"final":metrics(final),
    "correction_change_inf_V":float(np.max(np.abs(final.correction_V-state.correction_V))),
    "snapshot_times_s":list(result.snapshots)},indent=2),flush=True)
if result.completed:
    assert result.end_time_s==duration and result.stop_reason=="fixed_time_reached"
    np.testing.assert_array_equal(result.snapshots[duration],result.final_potential_V)
else:
    assert result.stop_reason=="wall_clock_limit_reached"
    assert result.resume_checkpoint is not None
```

```bash
# Set mode and source ONLY after the corresponding recovery/preparation succeeded.
# mode=rpc038; source="$run_root/recovered101"
# mode=rpc037; source="$run_root/recovered100"
# mode=regenerated; source="$run_root/prepared100"
"$PY" -m py_compile "$run_root/active_segment.py"
timeout 240s "$PY" "$run_root/active_segment.py" "$run_root/segment" "$mode" "$source" >"$run_root/active_segment.log" 2>&1
# Record exact exit status; no retries.
```

Read-only postcheck (<=120 s total): follow RPC-039 diagnostics, using actual source mode and time offset. Verify newly persisted point hashes and primitive arrays, authoritative final split arrays (not rounded), seed copy or regenerated seed hashes, initial/terminal values and timing, source balances, free and fixed DC residual and rounded companion separately, actual physical endpoint, temporal-error criteria enabled/disabled, full/half iteration counts, min/median/max dt, rejected attempts, elapsed and RSS. If 100 s start, 101 s snapshot is lossy; do not treat as split certificate. Do not equate DC balance with independently verified dynamic residual or measured equilibrium. If clean wall stop retain exact checkpoint and all payloads, no resume. If failure record exact stage and retained seed, no repeat. Report absolute durable directory, full source and final manifests and SHA-256 of critical payloads, scripts/logs and inspection report, free space/retention limitations, evidence of no previous modification. A new complete segment or clean usable wall stop EXECUTED; unexpected failure or preparation mismatch BLOCKED. If original artifacts recovered record exact paths and verified hashes; regenerated source is new result even if byte-identical hashes happen to match. Do not commit raw payloads or modify main checkout. Before publication verify remote unchanged, commit only docs/audit/RPC-040.md and CONTINUATION.md, update owner CHATGPT/status, normal fast-forward push, verify remote and observed CI. No redundant CI-only commit. Ask user to continue in ChatGPT. No merge to main.

## RPC-040 execution handover

- Starting head: `e52df500285c29c2a1a16d964533b510cfb80925`; packet code checkpoint: `89457ab4cbe4eed3c847a5d87f6bb22e4b16bb26`, with only `CONTINUATION.md` changed between them. The expected simulation input digest matched. Starting-head CI runs `48262052526` and `48262065653` passed; PR #34 remains open against `main`.
- Neither exact RPC-038 nor RPC-037 seed was present in the bounded locations. The authorized regenerated seed completed the 1,044-step prefix at 100 s and passed the relative `1e-5` observable guard. Its new hashes and regenerated provenance are recorded in the RPC-040 report.
- The single active split segment completed 400 local seconds from physical 100 to 500 s: 63 accepted attempts, zero rejects/errors. The read-only postcheck verified payloads, model arrays, state provenance, timing, field/source observables, DC diagnostics and rounded companion. Its first two verifier attempts failed on incorrect inspection assumptions; corrected inspection passed without another solver advance. See `docs/audit/RPC-040.md` and the durable artifact directory recorded there.
- No Python source, tests, production configuration, physical parameter, or main-checkout file was changed. RPC-040 status: **EXECUTED**. Next responsible agent: **CHATGPT**. No further run authorized.


## RPC-041: sustained active plateau, native flux-off transition and recovery
Reviewed RPC-040 evidence ce2d3542b06cf64f42f2a76f2c9f755a01f36be0; only CONTINUATION.md and docs/audit/RPC-040.md changed since tested e52df500. Source CI 48262052526/48262065653 and evidence CI 48263997356/48264008746 completed/success. Prior exact seeds absent, one permitted regenerated ordinary prefix reached 100 s/1044 steps in 27.7 s, same reported final-state/snapshot/split-coordinate SHA-256 as RPC-037 but new manifest (regeneration, not recovery). Observable guard passed. One split adaptive segment physical 100..500 s completed exit0 in 17.9 s, 63 accepted/0 rejected/0 solver errors, 189 implicit solves (2–3 Newton iterations), dt min/median/max .002/.08/163.84 s, profiled solver-attempt time 17.0226 s, peak RSS 91.45 MiB. Max normalized potential error .07836; gap-field temporal and hard signed-change checks disabled natively, relative magnitude change <=.001872. No independent per-half-step dynamic certificate retained. Final authoritative field 9.5756381e6 V/m (mean gap voltage 1915.1276 V), range 9.383907e6..9.956872e6 V/m, positive/negative source +/-3.7667256e-8 A, net 6.62e-24 A, area-normalized positive source 2.1660297e-10 A/cm2 over .01739 m2 (50 gas-active patches). Mean gap loss ~84.86 V from 100 s, not experimentally validated; 2D nominal depth and local charge closure. Final free DC residual 1.08e-14 A, terminal DC +/-3.7670662e-8 A; rounded companion free DC 2.41e-8 A, terminal asymmetry. Strong near-DC evidence, not independently established equilibrium. Two read-only verifier errors corrected after actual archive/graph API inspection; no extra solve or output mutation. All retained durable at /home/csoneira/rpc-eqs-audit-artifacts/rpc040-u9yQSApL. Do not regenerate again if missing; report blocker. 

Actual native proposal/physical setup inspected: snapshot times 999,1000,1001,9999,10000,10001,11000; native events HV on10, flux on100, flux off1000, HV off10000, nominal 2000 V/1000 Hz/cm2; equilibrium_hv_off explicitly null. Continue one segment from exact split pair physical 500..9999 s, local 0..9499 s, shifted native flux-off event at local500 s; retain native snapshots local499/500/501/9499 plus initial. This covers active plateau and recovery, deliberately excludes HV removal until reviewed. Initial controller restarts native dt_initial, not formal checkpoint resume; physical schedule otherwise identical in interval. No changed materials, mesh, finite feed, deposition model, solver/time controls, or production configs. Enable existing terminal reaction recording in copied recording policy (diagnostic output only); TerminalReactionRecorder integrates accepted two-half-step reactions, stores zero-duration event charge with NaN mean current. This is native discrete terminal accounting, not an independent free-node dynamic certificate. For flux-only event, prescribed voltage unchanged, no capacitive jump; require exact split reference/correction continuity and zero event charge, and actual deposition disappears. Observe model.apply_operations with temporary non-mutating wrapper in runner: invokes exact original bound method once; for scheduled flux-off only, records pre/post metrics and authoritative split state to durable external NPZ/JSON, no altered return or tolerance. Record before applying so pre-event state retained if transition fails. No monkeypatch of solver, no per-step additional solve. This instrumentation is diagnostic only. If fails before final persistence retain event evidence and timing; do not resume from it without review. If complete, compare 500 and pre-off1000 authoritative state field/source/DC residual and full correction difference to assess plateau temporal stability; distinguish endpoint agreement from proven continuous equilibrium. Independent current/charge sign and balance diagnostics, no claims of measured operation. Rounded intermediate snapshots only for gap voltage visualization. Need not repeat 101 s or derive rounded common analyzer. Full HV-off and full split startup remain separate.

## Active local execution packet RPC-041
Status: EXECUTED. Code checkpoint ce2d3542b06cf64f42f2a76f2c9f755a01f36be0; owner CHATGPT. One adaptive split segment reached physical 9999 s and applied the scheduled flux shutdown at 1000 s with exact split-state continuity and zero event charge. No further run or resume authorized. See [docs/audit/RPC-041.md](docs/audit/RPC-041.md) for numerical, terminal-accounting, timing, and artifact evidence. Preserve the original checkout, stashes, RPC-040 seed, and all prior outputs. Only evidence and CONTINUATION.md may be committed; no source/config/test changes or merge to main.

Save the following temporary runner as "$run_root/recovery.py". Source-verified actual OperationSchedule, OperationEvent, SlowRPCSimulation, SplitVoltageState, SplitEQSSolver, terminal recorder and store APIs. Verify exact prior final state and config, source digest, schedule, primitive spatial arrays and final split pair. Use fresh output directory under durable run_root. Capture only existing flux-off event in wrapper, no solver mutation or extra evolution.

```python
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import json
import sys
import numpy as np
from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.backends.serialization import jsonable
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
from mrpc_sim.shared.operations import OperationSchedule, OperationEvent
from mrpc_sim.shared.execution_environment import git_revision
from mrpc_sim.shared.payload_integrity import verify_point_payloads, sha256_file
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, SplitEQSSolver
from mrpc_sim.storage.result_store import save_point_result
from mrpc_sim.storage.timing_log import ExecutionTimingLog, simulation_code_digest

root=Path(sys.argv[1]).resolve()
assert not root.exists()
root.mkdir(parents=True)
prior=Path("/home/csoneira/rpc-eqs-audit-artifacts/rpc040-u9yQSApL/segment/segment_point")
checks={
    "manifest.json":"ce0d5a27f8773a95f748292d670b3476f5430098b14c8785e25ee897edfe0b00",
    "final_state.npz":"6bfaffd4e1130082e3ffc1c5fe1fe70a3291dc8cff2eebb865157b634516e1dd",
    "snapshots.npz":"d900236883903e5ff7a075a0423d0e413b124cbac39d8193c8c8e94678fad21c",
    "diagnostics.npz":"1f9953f8b48daa76e5b3dfb24f63f3b073cf4dad45105a417a4f059bdc07f1a8",
}
for name,digest in checks.items():
    assert sha256_file(prior/name)==digest,name
manifest=json.loads((prior/"manifest.json").read_text())
verify_point_payloads(prior,manifest)
digest="bac2af6bf383fe66e35426111f73012a06e476aaa21838e0148c59f418b0e8bf"
assert simulation_code_digest()==manifest["simulation_input_digest"]==digest
ex=manifest["execution"]
assert ex["completed"] and ex["stop_reason"]=="fixed_time_reached"
assert ex["end_time_s"]==400. and ex["supersteps"]==63
assert ex["initial_seed_provenance"]["physical_time_offset_s"]==100.
assert ex["operation_schedule"]==OperationSchedule(events=()).as_dict()
assert not ex["applied_operation_events"]
plan=build_proposal_plan(Path("configs/specific/proposals"),
    "disk_spacer_active_solver_assessment",
    abstract_experiment_ids={"disk_spacers_direct"},dimensions={"2D"})
assert len(plan.region.points)==1 and plan.stop_policy==FixedTimeStop(11000.)
p=plan.region.points[0]
assert p.point_id=="disk_spacers_direct__p0001" and p.dimension=="2D"
assert p.cfg["hv_feed"] is not None
native=plan.operation_schedule
assert isinstance(native,OperationSchedule)
assert native.initial_hv_scale==native.initial_flux_scale==0.
assert native.equilibrium_hv_off is None
assert [(e.time_s,e.hv_scale,e.flux_scale) for e in native.events]==[
    (10.,1.,None),(100.,None,1.),(1000.,None,0.),(10000.,0.,None)]
cfg=deepcopy(p.cfg)
assert cfg["temporal2d"]["newton"].get("potential_representation","absolute")=="absolute"
cfg["temporal2d"]["newton"]["potential_representation"]="split"
assert jsonable(cfg)==manifest["point"]["cfg"]
simulation=SlowRPCSimulation(replace(p,cfg=cfg))
m=simulation.model
with np.load(prior/"final_state.npz",allow_pickle=False) as raw:
    for name,value in backend_for_dimension("2D").primitive_spatial_arrays(m).items():
        np.testing.assert_array_equal(raw[name],value)
    state=SplitVoltageState.from_stored(raw)
    assert state is not None
    old=raw["potential_V"].copy()
assert m.N==4680 and len(m.fixed_idx)==2
m.apply_operations(hv_scale=1.,flux_scale=1.,potential_V=None)
assert np.array_equal(state.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(state.correction_V[m.fixed_idx])
assert np.count_nonzero(m.local_flux_Hz_cm2)==60
solver=SplitEQSSolver(m)
g=solver.geometry
area=np.asarray(g.patch_area_m2)
active=(area>0)&~np.asarray(g.blocked_columns,dtype=bool)
assert np.count_nonzero(active)==50
A=float(area[active].sum())
np.testing.assert_allclose(A,.01739,rtol=0.,atol=1e-12)

def metrics(s):
    f=np.asarray(solver.fields(s)).reshape(area.shape)
    dep=m.deposition_from_gap_fields(f)
    pos=float(dep.current_A[dep.current_A>0].sum())
    neg=float(dep.current_A[dep.current_A<0].sum())
    mean=float(np.sum(f[active]*area[active])/A)
    R,_=solver.g.balance(solver.g.drops(s))
    R-=dep.current_A
    return {"mean_field_V_m":mean,"mean_gap_voltage_V":mean*m.gap,
        "active_field_min_V_m":float(f[active].min()),"active_field_max_V_m":float(f[active].max()),
        "source_positive_A":pos,"source_negative_A":neg,
        "source_net_A":float(dep.current_A.sum()),
        "area_normalized_positive_source_A_cm2":pos/A*1e-4,
        "dc_free_inf_A":float(np.max(np.abs(R[m.free_idx]))),
        "dc_fixed_A":R[m.fixed_idx].astype(float).tolist()}
initial=metrics(state)
np.testing.assert_allclose([initial["mean_field_V_m"],initial["source_positive_A"]],
    [9.5756381e6,3.7667256e-8],rtol=1e-5,atol=0.)
print("INITIAL",json.dumps(initial,indent=2),flush=True)
original_apply=m.apply_operations
event={}
def observed_apply(*,hv_scale,flux_scale,potential_V=None):
    if potential_V is None:
        return original_apply(hv_scale=hv_scale,flux_scale=flux_scale,potential_V=None)
    assert isinstance(potential_V,SplitVoltageState)
    assert hv_scale==1. and flux_scale==0. and not event
    before=potential_V
    event["before"]=metrics(before)
    event["before"]["correction_change_from_500s_inf_V"]=float(np.max(
        np.abs(before.correction_V.astype(np.longdouble)-state.correction_V)))
    np.testing.assert_array_equal(before.reference_V,state.reference_V)
    np.savez(root/"flux_off_before.npz",potential_reference_V=before.reference_V,
        potential_correction_V=before.correction_V,potential_V=before.rounded_potential_V())
    print("FLUX_OFF_BEFORE",json.dumps(event["before"],indent=2),flush=True)
    after=original_apply(hv_scale=hv_scale,flux_scale=flux_scale,potential_V=before)
    assert isinstance(after,SplitVoltageState)
    np.testing.assert_array_equal(after.reference_V,before.reference_V)
    np.testing.assert_array_equal(after.correction_V,before.correction_V)
    assert not np.any(m.local_flux_Hz_cm2)
    event["after"]=metrics(after)
    assert event["after"]["source_positive_A"]==event["after"]["source_negative_A"]==0.
    np.savez(root/"flux_off_after.npz",potential_reference_V=after.reference_V,
        potential_correction_V=after.correction_V,potential_V=after.rounded_potential_V())
    (root/"flux_off_metrics.json").write_text(json.dumps(event,indent=2)+"\n")
    print("FLUX_OFF_AFTER",json.dumps(event["after"],indent=2),flush=True)
    return after
m.apply_operations=observed_apply
schedule=OperationSchedule(events=(OperationEvent(500.,flux_scale=0.),),
    initial_hv_scale=1.,initial_flux_scale=1.)
recording=replace(plan.recording_policy,snapshot_times_s=(0.,499.,500.,501.,9499.),
    record_terminal_reaction_history=True)
stop=WallClockStop(180.,9499.,FixedTimeStop(9499.))
provenance={"method":"RPC-040 exact stored final split pair","source_point":str(prior),
    "source_hashes":checks,"physical_time_offset_s":500.,"source_physical_end_time_s":500.,
    "controller_restart":"native dt_initial; not exact checkpoint resume"}
print("RECOVERY_PLAN",json.dumps({"point":p.point_id,"cfg":cfg,
    "native_schedule":native.as_dict(),"schedule":schedule.as_dict(),
    "stop":str(stop),"recording":str(recording),"provenance":provenance},
    default=str),flush=True)
try:
    with ExecutionTimingLog(root/"execution_timing.csv",{
        "proposal_id":plan.proposal_id,"run_id":"rpc041_recovery",
        "point_id":p.point_id,"dimension":"2D","code_revision":git_revision(),
        "code_digest":digest,
    }) as timing:
        result=simulation.run_transient(stop_policy=stop,recording_policy=recording,
            operation_schedule=schedule,initial_potential_V=state,
            initial_state_source="provided",initial_seed_provenance=provenance,
            timing_callback=timing.write)
finally:
    m.apply_operations=original_apply
point=save_point_result(result,root/"segment_point")
out=json.loads((point/"manifest.json").read_text())
verify_point_payloads(point,out)
assert result.potential_reference_V is not None and result.potential_correction_V is not None
final=SplitVoltageState(result.potential_reference_V,result.potential_correction_V)
np.testing.assert_array_equal(final.reference_V,state.reference_V)
np.testing.assert_array_equal(final.rounded_potential_V(),result.final_potential_V)
np.testing.assert_array_equal(result.snapshots[0.],old)
assert np.array_equal(final.reference_V[m.fixed_idx],m.fixed_V)
assert not np.any(final.correction_V[m.fixed_idx])
assert all(sha256_file(prior/k)==v for k,v in checks.items())
times=np.asarray(result.times_s)
dt=np.asarray(result.accepted_dt_s)
h=result.terminal_reaction_history
Q=np.asarray(h["terminal_charge_C"])
I=np.asarray(h["terminal_mean_current_A"])
positive=dt>0
assert Q.shape==I.shape==(len(dt),2)
assert np.isfinite(Q).all() and np.isnan(I[~positive]).all()
np.testing.assert_allclose(I[positive],Q[positive]/dt[positive,None],rtol=1e-12,atol=0.)
if result.applied_operation_events:
    assert len(result.applied_operation_events)==1
    e=result.applied_operation_events[0]
    assert (e["time_s"],e["hv_scale"],e["flux_scale"])==(500.,1.,0.)
    event_row=(times==500.)&~positive
    assert event_row.sum()==1 and np.all(Q[event_row]==0.)
    assert event and not np.any(m.local_flux_Hz_cm2)
else:
    assert result.end_time_s<500. and not event
def charge_summary(mask):
    return {"rows":int(mask.sum()),"duration_s":float(dt[mask].sum()),
        "integrated_terminal_charge_C":Q[mask].sum(axis=0).tolist(),
        "max_abs_row_terminal_charge_sum_C":float(np.max(np.abs(Q[mask].sum(axis=1)),initial=0.))}
print("SEGMENT",json.dumps({"completed":result.completed,"stop_reason":result.stop_reason,
    "local_end_s":result.end_time_s,"physical_end_s":500.+result.end_time_s,
    "supersteps":result.supersteps,"events":result.applied_operation_events,
    "initial":initial,"flux_event":event,"final":metrics(final),
    "terminal_nominal_voltage_V":h["terminal_nominal_voltage_V"].tolist(),
    "active_terminal_accounting":charge_summary(positive&(times<=500.)),
    "dark_terminal_accounting":charge_summary(positive&(times>500.)),
    "snapshots":list(result.snapshots)},indent=2),flush=True)
if result.completed:
    assert result.end_time_s==9499. and result.stop_reason=="fixed_time_reached"
    assert list(result.snapshots)==[0.,499.,500.,501.,9499.]
    np.testing.assert_array_equal(result.snapshots[9499.],result.final_potential_V)
else:
    assert result.stop_reason=="wall_clock_limit_reached"
    assert result.resume_checkpoint is not None
```

```bash
"$PY" -m py_compile "$run_root/recovery.py"
timeout 240s "$PY" "$run_root/recovery.py" "$run_root/segment" >"$run_root/recovery.log" 2>&1
# Record actual exit status immediately; no retry.
```

Read-only postcheck <=120 s: verify prior hashes unchanged, saved manifests/payloads, exact rebuilt primitive arrays, final split pair, native fixed values and actual scales, event pair exact equality and zero source after flux-off, event snapshot rounded companion equality, terminal charge/mean-current shape/units and NaNs at zero-duration rows, terminal identity and phase durations, compare active last interval mean reactions to pre-off DC values (not instantaneous equality), final dark terminal mean and DC values. Report max row terminal charge sum and phase integrated terminal sums relative to absolute charges; do not impose new acceptance tolerance or claim independent free-node dynamic certification. Recompute source/field/DC diagnostics using separate split arrays and actual scales, independent graph-edge evaluation as RPC-037/040; compare 500 and 1000 plateau field/current and correction difference, 9999 recovery relative to nominal and to active state; if incomplete use actual time. Rounded 999/1001 snapshots only ordinary gap-field estimates, not authoritative currents; no new solver advance or analyzer. If error before persistence preserve event pair/log/timing, report stage and last accepted time, no new run. Profile timing/attempt stats, enabled/disabled temporal tests, errors, dt range, Newton counts, RSS. If wall stop before event, report as partial with checkpoint. If event occurred, require exact split continuity and zero terminal impulse as stated; otherwise mark BLOCKED and explain. Retain all durable scripts/logs/point/event files and SHA-256s, preflight storage, previous artifacts intact. No broad personal filesystem search, no raw commits. Successful complete or clean usable wall stop EXECUTED; unexpected failure or mismatch BLOCKED. Before publication verify remote unchanged, commit only docs/audit/RPC-041.md and CONTINUATION.md, update owner CHATGPT/status, normal fast-forward push, verify remote and observed CI. No redundant CI-only commit. Ask user to continue in ChatGPT. No merge to main.

## RPC-041 execution handover

- Starting head: `ae1aa830dbf56f713930d160de9ca13b33dbb6cc`; packet code checkpoint: `ce2d3542b06cf64f42f2a76f2c9f755a01f36be0`, with only `CONTINUATION.md` changed between them. The expected input digest and all four RPC-040 source payload hashes matched. Starting-head CI runs `48264983270` and `48264991429` passed; PR #34 remains open against `main`.
- The single segment completed 9499 local seconds from physical 500 to 9999 s in 98 accepted attempts with no rejects/errors. The event at local 500 / physical 1000 s set flux to zero with HV fixed; captured split pairs before/after were exactly equal, event terminal charge was `[0,0] C`, and source terms after shutdown were zero.
- Read-only checks verified payloads, arrays, terminal history/charge accounting, field/source/DC diagnostics, rounded gap-field estimates, and timing. Exact paths and checksums are in `docs/audit/RPC-041.md`; raw evidence is retained under `/home/csoneira/rpc-eqs-audit-artifacts/rpc041-UZoM7OfN/`.
- No Python source, tests, production config, physical parameter, or main-checkout file was changed. RPC-041 status: **EXECUTED**. Next responsible agent: **CHATGPT**; no further run authorized.
