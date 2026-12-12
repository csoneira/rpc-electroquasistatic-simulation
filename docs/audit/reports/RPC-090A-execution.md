# RPC-090A execution report

Date: 2026-12-12. Status: **EXECUTED**. Scope was limited to the authorized in-memory checkpoint preflight and focused tests. No source, tests, production configurations, scientific inputs or results were changed by this execution; no simulation or broad audit was run.

## Checkpoint and preflight

- Starting principal `main`: `46aae7338a2c334980bd3a093bb5217e5012a317`, clean and synchronized with origin. Candidate branch `fix/rpc-087-execution-identity` resolved to `4506e03ebf2d658f502eb7e750c4b476e5f2d397` (draft PR #37); previous candidate `a927f625c9ef94887b5d9050a65a3155bbb02488` is an ancestor.
- The sole reusable worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree` was clean in tracked/untracked files, with ignored Python caches and `.pytest_cache`. It was detached at the exact candidate using `git switch --detach`; it remains clean there. Two stashes and five tags remain.
- Existing principal virtual environment: Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3. Actual process imports resolved from the reusable candidate worktree; config/data roots resolved there. Explicit absolute worktree `PYTHONPATH`, `MPLBACKEND=Agg`, and one-thread OpenBLAS/OMP/MKL were used. Candidate simulation digest: `2ddf590e5acea55987fac8b0f7bc4a089944ced9bfcf38c7ae384173b332926c`.
- Candidate CI was checked once: push run [48942346357](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48942346357) and PR run [48942352718](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48942352718) were complete/success. No polling was done.

## Focused tests

The packet’s command ran once, exit 0:

```text
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 /usr/bin/time -f 'elapsed_seconds=%e' -o "$ART/focused.time" timeout 120 "$PY" -m pytest -q software/tests/test_audit_correctness.py software/tests/test_checkpoint_mesh_identity.py
```

Result: **86 passed in 11.08 s**, timed command elapsed **11.85 s**. Preflight process took 4.9 s. Total preparation/reporting was not timed as one interval; the 300-second active budget was not exhausted. No other local test, snapshot, equivalence, build, harness, review or retry was run.

## Retained evidence and handover

Preflight output/exit, complete test output, elapsed time and exit are retained at `/home/csoneira/rpc-eqs-audit-artifacts/rpc090a-4506e03ebf2d658f502eb7e750c4b476e5f2d397/`; the included `SHA256SUMS` verified. No generated numerical artifacts were created.

Only this report, a separate timestamped interaction record and the <2,000-character continuation are authorized on main. After publication, perform one main CI status read without waiting. If pending, record it and return ownership. Next owner: **CHATGPT** to review focused checkpoint API evidence and verify exact-candidate full CI before accepting P04. No merge, branch deletion, production simulation or release publication is authorized.

Post-push verification: report and interaction record are remotely accessible; local/remote heads matched at evidence commit `ca7abf5dd33f58d7373925cba4641bef188e9d15`. The single main CI query returned [48943882478](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48943882478) `in_progress`. It was not polled; verification ownership returns to ChatGPT.
