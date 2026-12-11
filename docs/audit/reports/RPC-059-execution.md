# RPC-059 local verification

## Checkpoint and environment

- Tested commit: `90ef85ee9767512c93f064db6e687b5dda9447ac` on `audit/scientific-transparency`; parent evidence `420feba5be44254d92f067bcde978a37f627268a`; baseline main `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained at the tested commit through both test stages. PR #35 was open, draft and mergeable. The isolated worktree was clean before and after.
- Existing venv: Python 3.10.12 at `/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.venv/bin/python`. With explicit `PYTHONPATH=/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc059/software/src` and `MPLBACKEND=Agg`, `mrpc_sim` and `mrpc_analysis` imported from the tested worktree, and `project_configs_root()` resolved to its `configs/`. The source digest was `20016324c56d94df7f43c56cfb0b03ebb2f03c805cd32959cdf234da6d4f0563`, different from RPC-058 as expected. All 34 tracked data files were present.
- The checkpoint includes the authorized execution-configuration guard and focused regression test. The local execution made no source, test, config, or data edits and ran no simulation.

## Commands and results

Commands ran from `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc059`:

```bash
WT=/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc059
PY=/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.venv/bin/python
cd "$WT"
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg timeout 180s "$PY" -m pytest -q software/tests/test_point_configuration_guard.py software/tests/test_audit_correctness.py software/tests/test_proposal_result_store.py
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg timeout 600s "$PY" -m pytest -q software/tests
```

The focused command exited **0**: **102 passed in 9.21 s**. It passed, so the one conditional full-suite run proceeded and exited **0**: **504 passed, 4 warnings in 99.59 s**. The four warnings are the known `ChargeClosureDomainWarning` endpoint-extension warnings for the 2 mm gap in the Abbrescia direct-plateau test cases. No retries or repairs were made.

For commit `90ef85e`, GitHub Actions push run `48501358622` and PR run `48501365783` completed successfully. Push job `148996182236` reports **504 passed, 4 warnings in 52.87 s**; PR job `148996206819` reports **504 passed, 4 warnings in 32.98 s**.

## Retained artifacts

Logs and exit codes are retained outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc059-90ef85e-20261210/`:

- `preflight.log` SHA-256 `1a0d599c01def17d6be4bbed1fc5356ace348fd305a09fa69cb019f2998c1c63`
- `focused.log` SHA-256 `e4bcc34b7e1349ef4f8e91b0fe2fb30440d1c59d9c6cf911b58a74a2b06bced1`; `focused.exit` is `0`
- `full.log` SHA-256 `9abf5c71d9bc0d069a4f3851baaa732f177469e3f6ef3ba748bc3a08d966babb`; `full.exit` is `0`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review this evidence and continue the backend/diagnostic contract review.
