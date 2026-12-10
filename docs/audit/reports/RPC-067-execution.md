# RPC-067 local verification

## Checkpoint and environment

- Tested commit `b9047ae0ca2944faecb44df65b7effded6165cbd`, parent `1a01585bcf10a951325e69aed03c6d19760933b1`, branch `audit/scientific-transparency`, PR #35 (open, draft, mergeable). Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through validation. Validation used a new clean detached worktree at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc067`; prior worktrees, main checkout, and stashes were preserved.
- Existing venv Python 3.10.12. Both preflights confirmed `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside the worktree, with `MPLBACKEND=Agg`. There were 234 tracked config files and 37 tracked data/resource files. New simulation source digest: `c16e957923cd820a7bf3664ff4593f1f8b1f8675ed90728b3f73843858a73008`; both preflights matched and it differs from RPC-066's digest as expected.
- Compile exited 0. Focused suite exited 0: **101 passed in 12.89 s**. Conditional full suite exited 0: **544 passed, 4 warnings in 119.96 s**. Four warnings are `ChargeClosureDomainWarning` endpoint extensions for the 2 mm gap in Abbrescia direct-plateau test cases. No simulation ran; no local source, test, config, or data files were changed.
- Exact-checkpoint push run `48523795953` and PR run `48523806852` both succeeded. They reported **544 passed, 4 warnings** in 60.07 s and 54.66 s, respectively.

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
"$PY" -m compileall -q software/src/mrpc_sim software/tests/test_residual_jacobian_contract.py
timeout 180 "$PY" -m pytest -q software/tests/test_residual_jacobian_contract.py software/tests/test_newton_contract.py software/tests/test_split_eqs.py software/tests/test_collective_floating_charge.py software/tests/test_deposition_zero_field_jacobian.py software/tests/test_spacer_zero_charge_derivative.py software/tests/test_deposition_step1.py software/tests/test_stationary_eqs_constraints.py software/tests/test_linear_solver.py
timeout 600 "$PY" -m pytest -q software/tests
```

The preflight ran before compile, then repeated after focused tests and an unchanged-remote check immediately before the full suite. No retries were made and no output was reconstructed.

## Retained artifacts

Artifacts are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc067-b9047ae0ca2944faecb44df65b7effded6165cbd/`:

- `preflight.log` and `full_preflight.log` SHA-256 `311acccd80edd5a344df75f3f193109ed1ac146a4a4b850807b9a25ff5c0427d`; both exit `0`
- `compile.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; exit `0`
- `focused.log` SHA-256 `798f4345ea0dd15002d6b3ab36cd10b847ec74fa14d6292cee7fbb5dc661d01d`; exit `0`
- `full.log` SHA-256 `b184756a6b00ec69dc2b1c94a964ecb81178e69739126b48cc113ef698262377`; exit `0`
- Each corresponding `.exit` file SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review evidence, then audit effective numerical defaults and configuration validation.
