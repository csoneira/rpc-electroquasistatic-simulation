# RPC-060 local verification

## Checkpoint and environment

- Tested commit: `05f639267362e1490d78c1c62b56ab931f7cd332` on `audit/scientific-transparency`; parent evidence `45b5fc6514cddb89f41f58ae3e354120b2ef0424`; baseline main `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through validation. PR #35 was open, draft and mergeable. The isolated worktree was clean before and after.
- Existing venv: Python 3.10.12 at `/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.venv/bin/python`. With explicit `PYTHONPATH=/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc060/software/src` and `MPLBACKEND=Agg`, `mrpc_sim` and `mrpc_analysis` imported from the tested worktree, and `project_configs_root()` resolved to its `configs/`. The source digest was `c11f371faef6e7c90ba4e15cde29d5fe675a768dc10fd65074c2e18b4cac20c6`. All 34 tracked data files were present.
- The checkpoint includes the authorized split-diagnostic source and regression changes. This local execution made no source, test, config, or data edits and ran no simulation.

## Commands and results

Commands ran from `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc060`:

```bash
WT=/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc060
PY=/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.venv/bin/python
cd "$WT"
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg timeout 180s "$PY" -m pytest -q software/tests/test_split_execution_diagnostics.py software/tests/test_split_eqs.py software/tests/test_split_adaptive_field_excursions.py software/tests/test_split_stability_history.py software/tests/test_execution_timing_log.py software/tests/test_active_solver_analysis_state.py
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg timeout 600s "$PY" -m pytest -q software/tests
```

The focused command exited **0**: **62 passed in 6.89 s**. It passed, so the one conditional full-suite run proceeded and exited **0**: **507 passed, 4 warnings in 116.96 s**. The four warnings are the known `ChargeClosureDomainWarning` endpoint-extension warnings for the 2 mm gap in the Abbrescia direct-plateau test cases. No retries or repairs were made.

For commit `05f6392`, GitHub Actions push run `48503667315` and PR run `48503679923` completed successfully. Push job `149003987335` reports **507 passed, 4 warnings in 52.81 s**; PR job `149004029529` reports **507 passed, 4 warnings in 30.97 s**.

## Retained artifacts

Logs and exit codes are retained outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc060-05f6392-20261210/`:

- `preflight.log` SHA-256 `47a61eb45e0f84536efcb9533b95554282dea196dc1f8108000ef7d0a075dae0`
- `focused.log` SHA-256 `07d04ec5f6a0c41ecbd7e0437a27905c4e8ae83284ff2954626a6cb7d86c9368`; `focused.exit` is `0`
- `full.log` SHA-256 `4a106c6d4bcad2cdd602f26019ff913f5299d689e7b8ebaae1b38f798f5faa70`; `full.exit` is `0`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review this evidence and continue the ordinary backend/diagnostic contract review.
