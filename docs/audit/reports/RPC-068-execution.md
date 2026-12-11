# RPC-068 local verification

## Checkpoint and environment

- Tested commit `a0e5f256eb6325c64858fadff1bf0c7142ba4795`, parent `0358bf6c195e96e142da74e1cb51af699640315e`, branch `audit/scientific-transparency`, PR #35 (open, draft, mergeable). Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through validation. Validation used a new clean detached worktree at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc068`; prior worktrees, main checkout, and stashes were preserved.
- Existing venv Python 3.10.12. Both preflights confirmed `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside the worktree, with `MPLBACKEND=Agg`. There were 234 tracked config files and 37 tracked data/resource files. New simulation source digest: `e54d13a5ee4ca2e75454fffd9e1b75671c58330cb78a690d67a936e00492630c`; both preflights matched and it differs from RPC-067's digest as expected.
- Compile exited 0. Focused suite exited 0: **82 passed in 11.19 s**. Conditional full suite exited 0: **550 passed, 4 warnings in 116.57 s**. Four warnings are `ChargeClosureDomainWarning` endpoint extensions for the 2 mm gap in Abbrescia direct-plateau test cases. No simulation ran; no local source, test, config, or data files were changed.
- Exact-checkpoint push run `48527769311` and PR run `48527785455` both succeeded. They reported **550 passed, 4 warnings** in 53.64 s and 54.93 s, respectively.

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
"$PY" -m compileall -q software/src/mrpc_sim software/tests/test_effective_newton_policy.py
timeout 180 "$PY" -m pytest -q software/tests/test_effective_newton_policy.py software/tests/test_newton_contract.py software/tests/test_split_eqs.py software/tests/test_proposal_result_store.py software/tests/test_proposal_execution_order.py software/tests/test_point_configuration_guard.py software/tests/test_linear_solver.py
timeout 600 "$PY" -m pytest -q software/tests
```

The preflight ran before compile, then repeated after focused tests and an unchanged-remote check immediately before the full suite. No retries were made and no output was reconstructed.

## Retained artifacts

Artifacts are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc068-a0e5f256eb6325c64858fadff1bf0c7142ba4795/`:

- `preflight.log` and `full_preflight.log` SHA-256 `67c0feff0aef4cd8fe3c10d6ceb6a45375a2d6a687194dafaf9d74a42a1b090f`; both exit `0`
- `compile.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; exit `0`
- `focused.log` SHA-256 `8ef33f540b95f6eb156c7b1fa295b714e405e131d73a4e13c142b80502f30e7f`; exit `0`
- `full.log` SHA-256 `e684eadceb143bb2ecedfd2d8f281ec3f6beee63ecc18672809a632f669f7a3e`; exit `0`
- Each corresponding `.exit` file SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review evidence, then audit ordinary linear/capacitance settings and configuration validation.
