# RPC-058 local verification

## Checkpoint and environment

- Tested commit: `27fcb8e75642afb5df4706cb0bd8d5e4ace8e347` on `audit/scientific-transparency`; baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through the tests. The worktree was clean before and after execution.
- The existing `/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.venv/bin/python` is Python 3.10.12. With explicit `PYTHONPATH=/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc058/software/src` and `MPLBACKEND=Agg`, both `mrpc_sim` and `mrpc_analysis` imported from the tested worktree, `project_configs_root()` resolved to its `configs/`, and the simulation input digest was `0185b187428cfd2cbb613b09abcac4905de626b256134dd6dc34d2817bb77b74`. All 34 tracked data files were present.
- No production source, test, configuration, data, simulation output, or pre-production tag was changed by this execution. The architecture regression modification was already present at the authorized checkpoint. No simulation was run.

## Commands and results

Commands were run from `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc058` with the environment above.

```bash
WT=/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc058
PY=/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.venv/bin/python
cd "$WT"
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg timeout 180s "$PY" -m pytest -q software/tests/test_simulation_analysis_architecture.py
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg timeout 600s "$PY" -m pytest -q software/tests
```

The focused command exited **0**: **12 passed in 3.47 s**. Because it passed, the single full-suite command ran and exited **0**: **492 passed, 4 warnings in 101.24 s**. The four warnings are the known `ChargeClosureDomainWarning` endpoint-extension warnings for the 2 mm gap in the Abbrescia direct-plateau test cases. No retries or assertion changes were made.

For commit `27fcb8e`, GitHub Actions push run `48498681033` and PR run `48498721331` both completed successfully. The PR job `148987393144` reports **492 passed, 4 warnings in 53.82 s**.

## Retained artifacts

Logs and exit codes are retained outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc058-27fcb8e-20261210/`:

- `preflight.log` SHA-256 `5e9dbf6e01bc8df079deaee20bb96dfe8c09b33d1e384be346174fd154929cb2`
- `focused.log` SHA-256 `a3a293e1d24e528140cdb8c4cd8006d314d72692397cfc56016a59f127ec780a`; `focused.exit` is `0`
- `full.log` SHA-256 `e539d876778fceffb3d7c843cbc5fe0c333be22c6164be1986979bc6589e85f5`; `full.exit` is `0`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review the bounded verification and remaining transparency findings before proposing any source changes.
