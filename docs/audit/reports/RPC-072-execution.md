# RPC-072 local verification

## Checkpoint and environment

- Tested commit `937bc9fedc4e7b35fd95516f5866ad4f85aed999`, parent `e5431fd7c7c0186f25bdd31ae7cdd15003f88a6f`, branch `audit/scientific-transparency`, PR #35 (open, draft, mergeable). Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained at the tested commit through local validation. A new clean detached worktree at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc072` was used; other worktrees, main checkout, and stashes were preserved.
- Existing venv Python 3.10.12. Both preflights confirmed `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside the worktree, with `MPLBACKEND=Agg`. There were 234 tracked config files and 37 tracked data/resource files. Both preflight digests matched: `12097fd7d01abda86fee95fe4a732825924c5772bfb89e5817afafc47d824c4c`; this differs from RPC-071's `0bc6072c5a96d79f6c9ab4f85d20ed3f8b4880faed7bced4be2ba744d5f5ca90` as expected.
- Compile exited 0. Focused suite exited 0: **108 passed in 8.59 s**. Conditional full suite exited 0: **567 passed, 4 warnings in 96.35 s**. The four `ChargeClosureDomainWarning`s are endpoint extensions for the 2 mm gap in the Abbrescia direct-plateau test cases. No simulation ran; no local source, test, config, or data files were changed.
- Exact-checkpoint push run `48549242614` and PR run `48549254365` both succeeded; each reported **567 passed, 4 warnings**, in 32.40 s and 61.53 s respectively. PR #35 remained open, draft, and mergeable at inspection.
- This packet validates operation-local capacitance refinement reporting. Configuration-key validation/inheritance and integrated equivalence remain deferred to the next audit.

## Commands and outcomes

Executed in one shell after creating the new worktree. Every logged command used explicit `PYTHONPATH="$WT/software/src"` and `MPLBACKEND=Agg`; stdout/stderr were redirected to durable logs, the exact exit code was written to a sibling `.exit` file, then the saved log was displayed. Commands passed to the logger:

```bash
"$PY" -c 'import sys, os, mrpc_sim, mrpc_analysis; from mrpc_sim.shared.resources import project_configs_root; from mrpc_sim.storage.timing_log import simulation_code_digest; print(sys.executable, os.environ["PYTHONPATH"], os.environ["MPLBACKEND"], mrpc_sim.__file__, mrpc_analysis.__file__, project_configs_root(), simulation_code_digest(), sep="\n")'
"$PY" -m compileall -q software/src/mrpc_sim software/tests/test_capacitance_reporting.py
timeout 180 "$PY" -m pytest -q software/tests/test_capacitance_reporting.py software/tests/test_effective_capacitance_policy.py software/tests/test_effective_newton_policy.py software/tests/test_capacitive_jump_certificate.py software/tests/test_electrostatic_initialization.py software/tests/test_split_capacitive_jump.py software/tests/test_boundary_state_report.py software/tests/test_cached_linear_contract.py software/tests/test_linear_solver.py software/tests/test_ordinary_step_report.py software/tests/test_proposal_execution_order.py software/tests/test_proposal_result_store.py
timeout 600 "$PY" -m pytest -q software/tests
```

The preflight ran before compile, then repeated after focused tests and an unchanged-remote check immediately before the full suite. All five command exit files contain `0`; no retries were made and no output was reconstructed.

## Retained artifacts

Artifacts are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc072-937bc9fedc4e7b35fd95516f5866ad4f85aed999/`:

| Artifact | SHA-256 |
| --- | --- |
| `preflight.log`, `full_preflight.log` (identical) | `81532b6bdb39f4d0341d8f694adf814d24ae558537f27ca583d504f199c91d9b` |
| `compile.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `focused.log` | `5cfa5304420ad75fdf1cdb6a8588ca4f2e30eccf615da3d7bdec104e4f257ee6` |
| `full.log` | `868e8d1f17119efd510658976dd02b700b4ff3d29b27af4de6719ced9e540767` |

Each of `preflight.exit`, `compile.exit`, `focused.exit`, `full_preflight.exit`, and `full.exit` contains `0` and has SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`.

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review RPC-072 evidence, then audit configuration-key validation/inheritance and plan preservation.
