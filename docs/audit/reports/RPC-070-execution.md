# RPC-070 local verification

## Checkpoint and environment

- Tested commit `4a3ad26a8950d929e718a43281423bbc7e922e86`, parent `ebdd7ec1fa064cae5a5d0fc3be68a7309757c1d7`, branch `audit/scientific-transparency`, PR #35 (open, draft, mergeable). Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through validation. Validation used a new clean detached worktree at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc070`; previous worktrees, main checkout, and stashes were preserved.
- Existing venv Python 3.10.12. Both preflights confirmed `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside the worktree, with `MPLBACKEND=Agg`. There were 234 tracked config files and 37 tracked data/resource files. New simulation source digest: `be395d41ea9c1906419f6a335008b08adea7fff057da75ce932f81096f8ecbc0`; both preflights matched and it differs from RPC-069's digest as expected.
- Compile exited 0. Expanded focused suite exited 0: **214 passed, 4 warnings in 85.81 s**. Conditional full suite exited 0: **558 passed, 4 warnings in 103.61 s**. Four warnings are `ChargeClosureDomainWarning` endpoint extensions for the 2 mm gap in Abbrescia direct-plateau test cases. No simulation ran; no local source, test, config, or data files were changed.
- Exact-checkpoint push run `48541692076` and PR run `48541712130` both succeeded. They reported **558 passed, 4 warnings** in 57.17 s and 49.17 s, respectively.
- RPC-069's tested implementation still has its separately documented failure. RPC-070's local and CI results verify the scoped 2D diagnostics correction; ChatGPT retains responsibility for jointly accepting the checkpoints.

## Commands and outcomes

Executed in one shell after creating the new worktree. Each command used the following logger, which redirected raw stdout and stderr, recorded its exit status, and displayed the saved log:

```bash
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg "$@" >"$ART/$name.log" 2>&1
rc=$?
printf '%s\n' "$rc" >"$ART/$name.exit"
cat "$ART/$name.log"
```

The commands passed to the logger were:

```bash
"$PY" -c 'import sys, os, mrpc_sim, mrpc_analysis; from mrpc_sim.shared.resources import project_configs_root; from mrpc_sim.storage.timing_log import simulation_code_digest; print(sys.executable, os.environ["PYTHONPATH"], os.environ["MPLBACKEND"], mrpc_sim.__file__, mrpc_analysis.__file__, project_configs_root(), simulation_code_digest(), sep="\n")'
"$PY" -m compileall -q software/src/mrpc_sim software/tests/test_effective_ordinary_linear_policy.py software/tests/test_effective_newton_policy.py
timeout 300 "$PY" -m pytest -q software/tests/test_effective_ordinary_linear_policy.py software/tests/test_effective_newton_policy.py software/tests/test_linear_solver.py software/tests/test_cached_linear_contract.py software/tests/test_ordinary_step_report.py software/tests/test_newton_contract.py software/tests/test_planar_eqs_verification.py software/tests/test_proposal_execution_order.py software/tests/test_proposal_result_store.py software/tests/test_abbrescia_direct_plateau.py software/tests/test_active_transient_convergence.py software/tests/test_adaptive_time_accuracy.py software/tests/test_audit_correctness.py software/tests/test_hv_reaction_currents.py software/tests/test_persisted_deposition_receivers.py software/tests/test_phase_space_execution.py software/tests/test_simulation_analysis_architecture.py software/tests/test_split_eqs.py
timeout 600 "$PY" -m pytest -q software/tests
```

The preflight ran before compile, then repeated after focused tests and an unchanged-remote check immediately before the full suite. No retries were made and no output was reconstructed.

## Retained artifacts

Artifacts are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc070-4a3ad26a8950d929e718a43281423bbc7e922e86/`:

- `preflight.log` and `full_preflight.log` SHA-256 `f16488a13903978fdbb7dc723d249ac9e5f88d780a351f2935846c5b94205f52`; both exit `0`
- `compile.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; exit `0`
- `focused.log` SHA-256 `9bbf1bb9649c559cb6aefd7e900d190915bcbaa3e049e4ceb58dbc91ba3db741`; exit `0`
- `full.log` SHA-256 `736d432569d940f33d57763afa5127765f1163b83a5aff71a472874235658453`; exit `0`
- Each corresponding `.exit` file SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review RPC-069/070 evidence jointly, then resolve capacitance policy.
