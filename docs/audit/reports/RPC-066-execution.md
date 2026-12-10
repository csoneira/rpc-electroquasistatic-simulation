# RPC-066 local verification

## Checkpoint and environment

- Tested commit `66a79aad527c7aff7cf987195a19a20c382d0c34`, parent `74b198b46784ffe33163e5eb3c4667a02dc46de9`, branch `audit/scientific-transparency`, PR #35 (open, draft, mergeable). Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through validation. Validation used a new clean detached worktree at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc066`; prior worktrees, main checkout, and stashes were preserved.
- Existing venv Python 3.10.12. Both preflights confirmed `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside the worktree, with `MPLBACKEND=Agg`. There were 234 tracked config files and 37 tracked data/resource files. New simulation source digest: `fb138052a73a8804fb43afe7cb3334eb4bc4840b4b1d018d7934fb3f9190e227`; both preflights matched and it differs from RPC-065's digest as expected.
- Compile exited 0. Focused suite exited 0: **196 passed in 14.15 s**. Conditional full suite exited 0: **538 passed, 4 warnings in 114.95 s**. Four warnings are `ChargeClosureDomainWarning` endpoint extensions for the 2 mm gap in Abbrescia direct-plateau test cases. No simulation ran; no local source, test, config, or data files were changed.
- Exact-checkpoint push run `48521928032` and PR run `48521938722` both succeeded. They reported **538 passed, 4 warnings** in 61.36 s and 33.88 s, respectively.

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
"$PY" -m compileall -q software/src/mrpc_sim software/src/mrpc_analysis software/benchmarks/active_spacer_verification.py software/tests/test_deposition_current_contract.py
timeout 180 "$PY" -m pytest -q software/tests/test_deposition_current_contract.py software/tests/test_passive_dc_currents.py software/tests/test_terminal_identifiers.py software/tests/test_collective_floating_charge.py software/tests/test_displacement_current_precision.py software/tests/test_capacitive_jump_certificate.py software/tests/test_hv_reaction_currents.py software/tests/test_split_eqs.py software/tests/test_stationary_eqs_constraints.py software/tests/test_audit_correctness.py software/tests/test_floating_charge_and_hv_precision.py software/tests/test_linear_solver.py software/tests/test_irradiation_profiles.py
timeout 600 "$PY" -m pytest -q software/tests
```

The preflight ran before compile, then repeated after focused tests and an unchanged-remote check immediately before the full suite. No retries were made and no output was reconstructed.

## Retained artifacts

Artifacts are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc066-66a79aad527c7aff7cf987195a19a20c382d0c34/`:

- `preflight.log` and `full_preflight.log` SHA-256 `901402e91e8da016bd983104b8d64934e09ff06d24ad9a3bede703454647bfb5`; both exit `0`
- `compile.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; exit `0`
- `focused.log` SHA-256 `13e3f4b323ca43d9a82244689252ce624484bd957f63ecd0fa68b6cd65343de3`; exit `0`
- `full.log` SHA-256 `a9bb11da8136aa930d9d5838821ad8dd0f6e23f076b655e0dab83058af880caf`; exit `0`
- Each corresponding `.exit` file SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review evidence, then inspect the numerical residual Jacobian contract.
