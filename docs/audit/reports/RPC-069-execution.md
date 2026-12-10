# RPC-069 local verification

## Checkpoint and environment

- Tested commit `299071e9cb855ec7bc6763b6674b3a4ff1b6d728`, parent `5de389a2a8789b50e8154aa1ad18e744fda5a042`, branch `audit/scientific-transparency`, PR #35 (open, draft, mergeable). Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. A new clean detached worktree at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc069` was used; prior worktrees, main checkout, and stashes were preserved.
- Existing venv Python 3.10.12. Preflight confirmed `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside the worktree, with `MPLBACKEND=Agg`. There were 234 tracked config files and 37 tracked data/resource files. Source digest: `e404a393cc3312792bf089e8c384a781b30025d73cce3fac93587d472bd76c6b`, changed from RPC-068 as expected.
- Compile exited 0. Focused command exited 1: **53 passed, 15 failed in 9.10 s**. All failures arise from `NameError: name 'linear_method' is not defined` during 2D nonlinear-step diagnostic finalization at `software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/spatial_model_2d_linear_solver.py:257`. No retry or repair was made. The conditional full local suite and second preflight were not run after the focused failure.
- Exact-checkpoint push run `48532484866` and PR run `48532496204` both failed. Their full suites report **521 passed, 35 failed, 4 warnings** (44.98 s push; 38.64 s PR); failures include the same undefined `linear_method` exception across 2D ordinary active-step callers. Four warnings are the known `ChargeClosureDomainWarning` endpoint extensions for the 2 mm gap in Abbrescia direct-plateau test cases.
- No simulation ran; no local source, test, config, or data files were changed.

## Commands and outcomes

Executed in one shell in the isolated worktree. Each command used this logger, which redirected raw stdout and stderr, recorded the exit code, then displayed the saved log:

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
timeout 180 "$PY" -m pytest -q software/tests/test_effective_ordinary_linear_policy.py software/tests/test_effective_newton_policy.py software/tests/test_linear_solver.py software/tests/test_cached_linear_contract.py software/tests/test_ordinary_step_report.py software/tests/test_newton_contract.py software/tests/test_planar_eqs_verification.py software/tests/test_proposal_execution_order.py software/tests/test_proposal_result_store.py
```

No full-suite command was run because the focused command failed, as specified by the packet. No local fix or retry was attempted.

## Retained artifacts

Raw artifacts are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc069-299071e9cb855ec7bc6763b6674b3a4ff1b6d728/`:

- `preflight.log` SHA-256 `213556bd438fea17619b62a51145e6379c2cb616e7881a53bff0f0b423c592ec`; `preflight.exit` is `0`
- `compile.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; `compile.exit` is `0`
- `focused.log` SHA-256 `b42b3dcad902848ab4f4ca74a9a53955a1f2638da694c91c73b9a658f2cfcb71`; `focused.exit` is `1`
- Exit-file SHA-256: `preflight.exit` and `compile.exit` `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`; `focused.exit` `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review and fix the ordinary 2D telemetry defect, then issue the next authorized packet. Local Codex made no repairs.
