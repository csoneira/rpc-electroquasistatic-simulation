# RPC-063 local verification

## Checkpoint and environment

- Tested commit `e7bf091ba2a260cad2dcb01ed969afa57ef47e10`, parent `784a34eed4b42aeb7b2792d4486077d9567f749a`, branch `audit/scientific-transparency`, PR #35 (open, draft, mergeable). Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through validation. The diff from RPC-062 contains only `CONTINUATION.md`, RPC-063 packet, and the authorized regression-test migration. Validation used a new clean detached worktree at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc063`; previous worktrees, main checkout, and stashes were preserved.
- Existing venv Python 3.10.12. Both preflights confirmed `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside the worktree, with `MPLBACKEND=Agg`. There were 234 tracked config files and 37 tracked data/resource files. The simulation source digest was `661c32aa70ae0bb01c1701791234fd05c43ef9651482c917aaa27dc131f081b0`, unchanged as required.
- Compile exited 0. Focused suite exited 0: **138 passed in 12.57 s**. Conditional full suite exited 0: **523 passed, 4 warnings in 112.56 s**. Four warnings are `ChargeClosureDomainWarning` endpoint extensions for the 2 mm gap in Abbrescia direct-plateau test cases. No simulation ran and no local source, test, config, or data files were changed.
- Exact-checkpoint push run `48512764593` and PR run `48512777711` both succeeded. They reported **523 passed, 4 warnings** in 41.51 s and 62.30 s, respectively.

## Commands and outcomes

Executed in one shell after creating the new worktree. The `run_logged` wrapper used for each command was:

```bash
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg "$@" >"$ART/$name.log" 2>&1
rc=$?
printf '%s\n' "$rc" >"$ART/$name.exit"
cat "$ART/$name.log"
```

The commands passed to that wrapper were:

```bash
"$PY" -c 'import sys, os, mrpc_sim, mrpc_analysis; from mrpc_sim.shared.resources import project_configs_root; from mrpc_sim.storage.timing_log import simulation_code_digest; print(sys.executable, os.environ["PYTHONPATH"], os.environ["MPLBACKEND"], mrpc_sim.__file__, mrpc_analysis.__file__, project_configs_root(), simulation_code_digest(), sep="\n")'
"$PY" -m compileall -q software/src/mrpc_sim software/tests/test_boundary_state_report.py software/tests/test_split_capacitive_jump.py
timeout 180 "$PY" -m pytest -q software/tests/test_boundary_state_report.py software/tests/test_electrostatic_initialization.py software/tests/test_capacitive_jump_certificate.py software/tests/test_split_capacitive_jump.py software/tests/test_abbrescia_hv_startup.py software/tests/test_audit_correctness.py
timeout 600 "$PY" -m pytest -q software/tests
```

The preflight ran before compile and was repeated after the focused pass and an unchanged-remote check immediately before the full suite. All raw stdout/stderr and exit files were retained directly; no output was reconstructed and no retries were made.

## Retained artifacts

Artifacts are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc063-e7bf091ba2a260cad2dcb01ed969afa57ef47e10/`:

- `preflight.log` and `full_preflight.log` SHA-256 `e77e54465c8293b4a019fa5cef72ed421bbe7a28f113cbe5672049a45efbd947`; both exit `0`
- `compile.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; exit `0`
- `focused.log` SHA-256 `775664c9ac06b0c667bf986b675075396590789dbe687956e4001dfe920b6f98`; exit `0`
- `full.log` SHA-256 `07b899e4c6827175e0ed2c0b294cf5b26f88a6f57dd731999ff878a51f776819`; exit `0`
- Each corresponding `.exit` file SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review RPC-062/063 evidence and resume broader backend contract review.
