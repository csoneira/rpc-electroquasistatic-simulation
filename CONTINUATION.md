# RPC EQS audit continuation

## Checkpoint: RPC-002, 2026-12-07
- Repository: csoneira/rpc-electroquasistatic-simulation; branch: audit/rpc-eqs-scientific; draft PR #34 targeting main; no merge authorized.
- Initial main checkpoint: c91398a3f3bf2dc5fe909997a5750cc9742ee7a4.
- RPC-001: EXECUTED and reviewed by ChatGPT; evidence docs/audit/RPC-001.md at 95d0424fb50fda59523c086d74caa6a6d4f93f23.
- Latest substantive code/test checkpoint: 3008c993c380de12a2bdaf8396c009e991fcaadd.
- Next responsible agent: local Codex (RPC-002 only, after successful source-checkpoint CI).
- Remote HEAD is authoritative; this coordination commit follows the source checkpoint.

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

## Open scientific/architecture queue (not diagnosed defects unless noted)
1. Continue remaining temporal-increment calculations: adaptive signed field excursion currently differences rounded field values (simulation.py), despite computing the split step-doubling error from correction increments. Investigate limiter and stop-policy semantics, test controlled increments before changing. Also review ideal HV impulses and storage/analysis provenance; assess whether old diagnostic artifacts need versioned invalidation. RPC-001 ordinary terminal precision and RPC-002 independent split boundary diagnostic are addressed.
2. Independently audit nonlinear deposition Jacobian against signed finite differences at zero field, polarity changes, closure knots and supported nonlocal spreading, including source neutrality and units. Review endpoint-extension warning and closure validity domains.
3. Audit C/G assembly, passive floating component charge constraints, material-interface effective coefficients and boundary treatment in both dimensions against planar layered dielectric benchmarks; verify initial conditions, terminal signs and conservation.
4. Audit adaptive time stepping and stop policies, temporal and spatial refinement against analytical relaxation and numerical references; assess mesh/contact sensitivity and computational cost.
5. Review spacer geometry and effective gas-field/deposition reconstruction, distinguishing 2D and 3D models and empirical assumptions. Review physical current/charge closure inputs, geometry provenance and supported rate programs.
6. Review code duplication and long numerical functions after correctness contracts are established. Prefer independently testable kernels, preserve package dependency direction, and separate refactors from scientific corrections. Profile before optimizing.

## Active local execution packet RPC-002
Status: EXECUTED. Code checkpoint: 3008c993c380de12a2bdaf8396c009e991fcaadd. Use latest audit HEAD containing that ancestor and only CONTINUATION.md changes beyond it. Do not begin if source-checkpoint CI is pending or failed; report pending or failed checks, no source changes. Objective: confirm local compatibility and validate split boundary-flux diagnostic, including ordinary regression and production planar checks. No full simulation campaigns. Permitted committed changes: docs/audit/RPC-002.md and CONTINUATION.md (status/evidence/next owner only). Do not modify source, tests, production configurations, existing data or environment.

Use the verified repository .venv interpreter from RPC-001, not the command python. Do not install or upgrade. Preserve original checkout, stashes, previous worktrees and results. Run commands separately, stop on failed prerequisite or test, but publish evidence including failures if safe.

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor 3008c993c380de12a2bdaf8396c009e991fcaadd "$head_sha"
git diff --name-only 3008c993c380de12a2bdaf8396c009e991fcaadd "$head_sha"
# Only CONTINUATION.md permitted beyond source checkpoint; inspect actual diff.
PY="$PWD/.venv/bin/python"
test -x "$PY"
audit_dir=$(mktemp -d)
git worktree add --detach "$audit_dir" "$head_sha"
cd "$audit_dir"
export PYTHONPATH="$PWD/software/src"
"$PY" -c 'import sys, platform, numpy, scipy, pytest; print(sys.executable, sys.version, platform.platform(), numpy.__version__, scipy.__version__, pytest.__version__); print(numpy.finfo(numpy.longdouble))'
"$PY" -m py_compile software/src/mrpc_analysis/shared/electrode_currents.py software/tests/test_split_boundary_flux.py
"$PY" -m pytest -q software/tests/test_split_boundary_flux.py software/tests/test_displacement_current_precision.py
"$PY" -m pytest -q software/tests/test_planar_eqs_verification.py
git status --short
```

Acceptance: compilation exit 0; all four new cases and two existing signed precision cases pass; all existing planar verification cases pass. Record actual test counts, exits, timing, warnings, environment, exact checkout SHA and CI status. Do not change tolerances or repair failures. No raw production data required. Record EXECUTED or BLOCKED and return ownership to ChatGPT, even if an environment prerequisite or test fails.

Before publishing, fetch again and verify remote audit HEAD still equals head_sha. If advanced unexpectedly, preserve evidence locally, stop without pushing. Otherwise stage only docs/audit/RPC-002.md and CONTINUATION.md, review staged diff, commit "Validate RPC-002 on manzanita", and push via git push origin HEAD:refs/heads/audit/rpc-eqs-scientific (normal fast-forward only). Verify remote HEAD with git ls-remote; record observed CI if available. ChatGPT must review evidence before further source modifications.


### RPC-002 execution handover (2026-12-07)
Status: EXECUTED. Evidence report: docs/audit/RPC-002.md. At audit HEAD 0cc189d, compilation passed; split boundary-flux and ordinary precision tests: 6 passed; planar EQS verification: 8 passed. Source-checkpoint CI was recorded successful (PR 47790316448, push 47790301615). No source or data changes and no production simulation. Next responsible agent: ChatGPT to review evidence and determine the next packet.
