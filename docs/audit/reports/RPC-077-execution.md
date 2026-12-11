# RPC-077 local execution

## Checkpoint and environment

- Starting authorized audit head: `39eb3dccd3c31a5238971a4d903712885751d9d7`; preserved main baseline: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. The tested simulation checkout was the baseline; candidate capture was not reached. Exact-checkpoint push CI `48735127077` and PR CI `48735134070` had already succeeded; PR #35 remained open, draft, and mergeable at packet inspection.
- Used the sole registered reusable worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`. Tracked/untracked status was clean before and after the failed capture. Ignored paths were `.pytest_cache/` and Python `__pycache__/` directories. No user checkout, stash, source, configuration, or simulation output was changed. The evidence directory is external to Git.
- Main baseline preflight passed. Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3; imports and config root resolved inside the reusable worktree; `PYTHONPATH` was its absolute `software/src`, `MPLBACKEND=Agg`, and BLAS/OpenMP thread counts were each 1. Baseline code digest matched `0185b187428cfd2cbb613b09abcac4905de626b256134dd6dc34d2817bb77b74`.

## Checks and outcome

- Verified the retained RPC-076 catalog snapshot and harness inputs by SHA-256. Compiled the unchanged external harness and snapshot utility successfully (`py_compile`, exit 0). The main plan snapshot matched RPC-076 byte-for-byte: 2,998,205 bytes, SHA-256 `542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7`; 29 proposals, 337 2D and 208 3D points. Plan comparison exited 0.
- Baseline capture command exited 1 in its first case, `planar-2D-absolute-passive`, at `assert result.completed and result.end_time_s == horizon` (`integrated_equivalence.py:102`). No completion, endpoint, node/step/attempt metrics, operator or trajectory comparison can be claimed. The capture created only `before/environment.json`; no candidate capture or comparison was run. Following the packet, no retry or repair was attempted.
- A declared modeling-assumption warning preceded the failure: the Abbrescia direct-electrode closure extends a 0.25 mm single-gap table anchor to a 2 mm gap. The harness failure was the subsequent incomplete planar run, not this warning.
- Read-only checkout checks confirmed 234 tracked config files, no diff in `software/tests/test_planar_eqs_verification.py` from main, and no implementation/config/orchestration diff from the RPC-076 evidence checkpoint. No automated test suite was run locally in this packet.
- No evidence supports integrated numerical equivalence. The software capture failure is returned to ChatGPT for diagnosis; no scientific acceptance or scope expansion is inferred.

## Commands

All Python invocations used the existing `.venv/bin/python` and the explicit environment above; stdout/stderr and exit status were retained per command. Successful commands included the accepted-snapshot hash assertions, `python -m py_compile` on the copied harness and plan utility, `timeout 180` for plan capture, and the 29/545 byte comparison. The first simulation command was:

```bash
timeout 300 "$PY" "$ART/integrated_equivalence.py" capture "$WT" "$ART/before" "$BASE_DIGEST"
```

It stopped with exit 1. Afterward, the worktree was checked for tracked/untracked changes and origin refs were fetched and confirmed unchanged (`audit/scientific-transparency` at `39eb3dcc…`, `main` at `3b7fdd6…`). The worktree was returned to the authorized audit branch by fast-forwarding its stale local branch to the remote head before recording this handover.

## Retained artifacts and packet status

Partial artifacts are at `/home/csoneira/rpc-eqs-audit-artifacts/rpc077-39eb3dccd3c31a5238971a4d903712885751d9d7/`. `baseline_capture.log` SHA-256 `6d19ce1e244ad3ae91c03c6e79c4bf56fe2acc5d76c9680d672fe0e1e6e5b321`; `baseline_plan.log` SHA-256 `542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7`; copied `integrated_equivalence.py` SHA-256 `38549266f3fdbe261c8625103f88fffaff994982aa6f9806ce829f42d61bb2fa`; `before/environment.json` SHA-256 `70df8d4efb1dbf09c9cc959ab0ed82c8ec17f183fd71ffe701e1eca237cda493`. Full partial-artifact inventory is `SHA256SUMS`, whose SHA-256 is `e72f27bde427fd50dacceba00b6a49efcd30abf08f89394fc0061fea4e271610`.

Packet status: **BLOCKED** by the baseline capture assertion. Next owner: **CHATGPT** to inspect the failed completion condition and define any follow-up packet. No local source changes or retries.
