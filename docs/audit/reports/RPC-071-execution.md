# RPC-071 local verification

## Checkpoint and environment

- Tested commit `4108722874be97e5134bc3fbf8bdb0c2e6f84b52`, parent `c6d35a2adf2ef61033a4bc170dc11e88f99a300d`, branch `audit/scientific-transparency`, PR #35 (open, draft, mergeable). Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through validation. Validation used a new clean detached worktree at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc071`; prior worktrees, main checkout, and stashes were preserved.
- Existing venv Python 3.10.12. Both preflights confirmed `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside the worktree, with `MPLBACKEND=Agg`. There were 234 tracked config files and 37 tracked data/resource files. New simulation source digest: `0bc6072c5a96d79f6c9ab4f85d20ed3f8b4880faed7bced4be2ba744d5f5ca90`; both preflights matched and it differs from RPC-070's digest as expected.
- Compile exited 0. Focused suite exited 0: **105 passed in 10.29 s**. Conditional full suite exited 0: **564 passed, 4 warnings in 103.78 s**. Four warnings are `ChargeClosureDomainWarning` endpoint extensions for the 2 mm gap in Abbrescia direct-plateau test cases. No simulation ran; no local source, test, config, or data files were changed.
- Exact-checkpoint push run `48546119280` and PR run `48546131058` both succeeded. They reported **564 passed, 4 warnings** in 32.89 s and 42.44 s, respectively.
- The packet identifies call-local capacitance refinement telemetry and configuration validation as separate deferred audits; this run makes no claim to validate them.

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
"$PY" -m compileall -q software/src/mrpc_sim software/tests/test_effective_capacitance_policy.py software/tests/test_effective_newton_policy.py
timeout 180 "$PY" -m pytest -q software/tests/test_effective_capacitance_policy.py software/tests/test_effective_newton_policy.py software/tests/test_capacitive_jump_certificate.py software/tests/test_electrostatic_initialization.py software/tests/test_split_capacitive_jump.py software/tests/test_boundary_state_report.py software/tests/test_cached_linear_contract.py software/tests/test_linear_solver.py software/tests/test_ordinary_step_report.py software/tests/test_proposal_execution_order.py software/tests/test_proposal_result_store.py
timeout 600 "$PY" -m pytest -q software/tests
```

The preflight ran before compile, then repeated after focused tests and an unchanged-remote check immediately before the full suite. No retries were made and no output was reconstructed.

## Retained artifacts

Artifacts are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc071-4108722874be97e5134bc3fbf8bdb0c2e6f84b52/`:

- `preflight.log` and `full_preflight.log` SHA-256 `14e9ba56d997d5608d19c9ce0c2c060a73e794965f363746453e70ee2318ae72`; both exit `0`
- `compile.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; exit `0`
- `focused.log` SHA-256 `e2468fff9467eb4786f15f61d2015b0ba0af99cec4fd1726b9376d52ed579638`; exit `0`
- `full.log` SHA-256 `0f2ab16ecd255aa7855785baadfd8be7387259971085fd374e5e5aa79d12a47c`; exit `0`
- Each corresponding `.exit` file SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review RPC-071 evidence, then audit call-local capacitance refinement reporting and configuration validation.
