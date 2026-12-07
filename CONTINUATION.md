# RPC EQS audit continuation

## Checkpoint: RPC-001, 2026-12-07
- Repository: csoneira/rpc-electroquasistatic-simulation; branch: audit/rpc-eqs-scientific; draft PR #34 targeting main; no merge authorized.
- Initial main checkpoint: c91398a3f3bf2dc5fe909997a5750cc9742ee7a4 (split linear controls and stale diagnostic rejection).
- Latest substantive code/test checkpoint: 48c71fb601f24ca21b3ed1afd6a528f38d1a638c. Source commits 239fc88d3eb0d6e16d686202819aa16900b4d70b and bcb63fe15a135ea9e8067448d779f1e96dbbc0b6.
- Coordination docs follow the substantive checkpoint; remote branch HEAD is authoritative, not a self-referential hash.
- Next responsible agent: local Codex for RPC-001 validation only.

## Initial inspection and implemented correction
The production implementation already separates stage0 WORLD setup, step1 deposition, step2 EQS, step3 electromechanics, backends, storage and mrpc_analysis. Preserve this architecture. The prior baseline supports ordinary and split voltage states, explicit split Newton linear controls, and rejects stale rounded split diagnostics. Do not treat historical model descriptions as current specifications.

In ordinary-state displacement diagnostics, (V_i_new - V_j_new) - (V_i_old - V_j_old) can lose a small nodal temporal change when edge drops are large. Compute delta V at each node in extended precision first, then form edge differences. This preserves representable increments without changing the continuous model or discretization. Applied to TerminalReactionOperator._edge_sum (and therefore accepted terminal charge), backward_euler_reaction and the independent direct_boundary_flux_reaction. Split-state path remains unchanged; no claim that lost input precision can be recovered. The solver state, physical parameters, closure and mesh are unchanged. Persisted historical diagnostics are not rewritten; decide any migration only after checking provenance and consumers.

New regression: software/tests/test_displacement_current_precision.py. Synthetic vacuum capacitor graph with two columns, three rows, fixed terminal levels 0/9000 V, signed interior increments +/-1e-18 V, dt=1e-12 s. Both terminal charges are -EPS0*increment, both currents -EPS0*increment/dt, nodal displacement currents sum to zero. This imposed trajectory tests the diagnostic operator, not an EQS solution or experimental detector. Relative tolerance 1e-14 and no absolute floor.

## Verified evidence
- Baseline main push Actions: runs 47282735688 and 47282010944 completed successfully.
- Independent NumPy arithmetic reproduction (not a full repository run): 9000 V, 1e-18 V nodal increment, C=1e-12 F and dt=1e-9 s; old edge-drop subtraction gave 0 V, corrected -1e-18 V, current -1e-21 A.
- Code/test checkpoint 48c71fb: push run 47781666601 and PR run 47781701925 completed successfully. PR job 146501968465 installed editable package and executed python -m pytest -q software/tests: **324 passed, 1 warning in 18.38 s**. Warning: test_alice_250um_empirical_uses_shared_field_endpoint_rules requests a field above 112 kV/cm, closure uses endpoint extension. Not a new failure; review policy separately.
- Separate local compilation and manzanita validation not yet executed. No new full production simulation or experimental validation claimed. Documentation-only HEAD CI must be checked on handover/re-entry.

## Open scientific/architecture queue (not diagnosed defects unless noted)
1. Review remaining temporal-increment calculations, ordinary and split representations, ideal HV impulses, terminal charge integration and storage/analysis provenance; assess whether old diagnostic artifacts need versioned invalidation. Do not blindly change arithmetic in other paths.
2. Independently audit nonlinear deposition Jacobian against signed finite differences at zero field, polarity changes, closure knots and supported nonlocal spreading, including source neutrality and units. Review endpoint-extension warning and closure validity domains.
3. Audit C/G assembly, passive floating component charge constraints, material-interface effective coefficients and boundary treatment in both dimensions against planar layered dielectric benchmarks; verify initial conditions, terminal signs and conservation.
4. Audit adaptive time stepping and stop policies, temporal and spatial refinement against analytical relaxation and numerical references; assess mesh/contact sensitivity and computational cost.
5. Review spacer geometry and effective gas-field/deposition reconstruction, distinguishing 2D and 3D models and empirical assumptions. Review physical current/charge closure inputs, geometry provenance and supported rate programs.
6. Review code duplication and long numerical functions after correctness contracts are established. Prefer independently testable kernels, preserve package dependency direction, and separate refactors from scientific corrections. Profile before optimizing.

## Active local execution packet RPC-001
Status: READY. Code checkpoint: 48c71fb601f24ca21b3ed1afd6a528f38d1a638c; use latest audit HEAD containing that ancestor and only coordination docs beyond it. If unexpected substantive changes exist, stop BLOCKED. Objective: confirm local compatibility and run diagnostic/planar verification on manzanita; do not rerun expensive campaigns. No source, tests, production configuration or existing data modifications. Permitted committed changes: docs/audit/RPC-001.md (new evidence) and this file (status/evidence/next owner only).

Use a clean detached worktree, preserving original checkout and results. Execute in Bash, stop on a failed prerequisite, and use an existing compatible Python environment (record executable, versions; do not silently install/upgrade). If none is available, mark BLOCKED. Commands:

```bash
cd ~/REPOSITORIES/rpc-electroquasistatic-simulation
git remote -v
git status --short
git fetch origin
head_sha=$(git rev-parse origin/audit/rpc-eqs-scientific)
git merge-base --is-ancestor 48c71fb601f24ca21b3ed1afd6a528f38d1a638c "$head_sha"
git diff --name-only 48c71fb601f24ca21b3ed1afd6a528f38d1a638c "$head_sha"
# Inspect the above: only coordination docs permitted.
audit_dir=$(mktemp -d)
git worktree add --detach "$audit_dir" "$head_sha"
cd "$audit_dir"
# Use the known compatible local environment's python; PYTHONPATH selects this worktree.
export PYTHONPATH="$PWD/software/src"
python -c 'import sys, platform, numpy, scipy, pytest; print(sys.executable, sys.version, platform.platform(), numpy.__version__, scipy.__version__, pytest.__version__); print(numpy.finfo(numpy.longdouble))'
python -m py_compile software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/terminal_reactions.py software/src/mrpc_analysis/shared/electrode_currents.py software/tests/test_displacement_current_precision.py
python -m pytest -q software/tests/test_displacement_current_precision.py
python -m pytest -q software/tests/test_split_eqs.py
git status --short
```

Acceptance: compilation exit 0; both signed capacitor cases pass (relative tolerance 1e-14, zero absolute tolerance for nonzero currents/charges), global residual sum bounded by 1e-14 times absolute expected terminal current; existing split EQS tests pass, including planar comparisons and stored-state diagnostics. The complete pytest suite already passed on CI, so no duplicate full campaign is required. Collect actual command outputs, exit codes, test counts, platform, dependency versions, longdouble precision, checkout SHA and any warnings. Do not fabricate numeric outputs not emitted by tests. Stop on any failure, unexpected tracked file modification, missing dependency or mismatched checkpoint; do not fix locally. Record status EXECUTED on successful validation or BLOCKED with concrete evidence on failure; next owner ChatGPT.

Before publishing evidence, fetch again and verify origin/audit/rpc-eqs-scientific still equals head_sha. If changed, preserve evidence locally and stop without pushing. Otherwise stage only docs/audit/RPC-001.md and CONTINUATION.md, review staged diff, commit e.g. "Validate RPC-001 on manzanita", and push via git push origin HEAD:refs/heads/audit/rpc-eqs-scientific (normal fast-forward only). Verify remote HEAD with git ls-remote and record observed Actions status if available. Preserve worktree if needed for evidence; do not remove user data. ChatGPT must review evidence before further source modifications.
