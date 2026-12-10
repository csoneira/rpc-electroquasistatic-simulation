# RPC-065 local verification

## Checkpoint and environment

- Tested commit `f9b5c617145f9c8c93c586a9f3ef55baf0e9c30b`, parent `98e1e8c20e413ec9dd50c70917105a4433b0726f`, branch `audit/scientific-transparency`, PR #35 (open, draft, mergeable). Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through validation. Validation used a new clean detached worktree at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc065`; prior worktrees, main checkout, and stashes were preserved.
- Existing venv Python 3.10.12. Both preflights confirmed `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside the worktree, with `MPLBACKEND=Agg`. There were 234 tracked config files and 37 tracked data/resource files. New simulation source digest: `d5ab5ee95c82b1b2528254ff5880393dbfd8f2b1e30b56622bf3e5d510e3d19b`; both preflights matched and it differs from RPC-064's digest as expected.
- Compile exited 0. Focused suite exited 0: **160 passed in 13.72 s**. Conditional full suite exited 0: **533 passed, 4 warnings in 115.15 s**. Four warnings are `ChargeClosureDomainWarning` endpoint extensions for the 2 mm gap in Abbrescia direct-plateau test cases. No simulation ran; no local source, test, config, or data files were changed.
- Exact-checkpoint push run `48519418520` and PR run `48519428021` both succeeded. They reported **533 passed, 4 warnings** in 61.14 s and 59.09 s, respectively.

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
"$PY" -m compileall -q software/src/mrpc_sim software/src/mrpc_analysis software/orchestration/run_hades_70.py software/benchmarks/active_spacer_verification.py software/tests/test_nominal_boundary_contract.py
timeout 180 "$PY" -m pytest -q software/tests/test_nominal_boundary_contract.py software/tests/test_terminal_identifiers.py software/tests/test_split_capacitive_jump.py software/tests/test_displacement_current_precision.py software/tests/test_split_boundary_flux.py software/tests/test_hv_reaction_currents.py software/tests/test_split_eqs.py software/tests/test_audit_correctness.py software/tests/test_split_stability_history.py software/tests/test_abbrescia_direct_proposal.py
timeout 600 "$PY" -m pytest -q software/tests
```

The preflight ran before compile, then repeated after focused tests and an unchanged-remote check immediately before the full suite. No retries were made and no output was reconstructed.

## Retained artifacts

Artifacts are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc065-f9b5c617145f9c8c93c586a9f3ef55baf0e9c30b/`:

- `preflight.log` and `full_preflight.log` SHA-256 `9bbd5af2a5b547574796ee012ab6f46b9218f86693dcd25f4db784ecc097b76e`; both exit `0`
- `compile.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; exit `0`
- `focused.log` SHA-256 `ac998c67c01d0aeb54367cf53b9defea67608351e29a3e4ad9ccdf8af0b7fce6`; exit `0`
- `full.log` SHA-256 `8ae89f84ed8e8ce1b4f2041c91092bec2bca7bb75d971101a050b27184b32b75`; exit `0`
- Each corresponding `.exit` file SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review evidence, then inspect flux/deposition current and source Jacobian contracts.
