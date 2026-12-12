# RPC-090 execution report

Date: 2026-12-11. Status: **EXECUTED**. Scope was limited to the authorized checkpoint-mesh preflight and focused tests. No source, tests, production configurations, scientific inputs or results were changed by this execution; no simulation or broad audit was run.

## Checkpoint and preflight

- Starting principal `main`: `64ce9b908e80622a4e0f6a7718b1b469ca8c09eb`, clean and synchronized with origin. Candidate branch `fix/rpc-087-execution-identity` resolved to `a927f625c9ef94887b5d9050a65a3155bbb02488` (draft PR #37); prior candidate `f6de364ba8685ac28eb8449ac8e932abf605c7ad` is an ancestor.
- The sole reusable worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree` was clean in tracked/untracked files, with ignored Python caches and `.pytest_cache`. It was detached at the exact candidate using `git switch --detach`; it remains clean there. Two stashes and five tags remain.
- Existing principal virtual environment: Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3. Actual process imports resolved from the reusable candidate worktree; config/data roots resolved there. Explicit absolute worktree `PYTHONPATH`, `MPLBACKEND=Agg`, and one-thread OpenBLAS/OMP/MKL were used. Candidate simulation digest: `62987a67488308425e2b8e7ced98881c402d8f29290d7d942bfced2fffb6082d`.
- Candidate CI was checked once: push run [48834632437](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48834632437) and PR run [48834643199](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48834643199) both reported completed/failure. No polling, logs or additional CI investigation were performed. ChatGPT owns failure triage.

## Focused tests

The packet’s command ran once, exit 0:

```text
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 /usr/bin/time -f 'elapsed_seconds=%e' -o "$ART/focused.time" timeout 120 "$PY" -m pytest -q software/tests/test_checkpoint_mesh_identity.py software/tests/test_split_stability_history.py software/tests/test_proposal_result_store.py
```

Result: **53 passed in 22.94 s**, timed command elapsed **24.39 s**. Preflight process took 2.3 s. Total preparation/reporting was not timed as one interval; the 300-second active budget was not exhausted. No other local test, snapshot, equivalence, build, harness, review or retry was run.

## Retained evidence and handover

Preflight output/exit, complete test output, elapsed time and exit are retained at `/home/csoneira/rpc-eqs-audit-artifacts/rpc090-a927f625c9ef94887b5d9050a65a3155bbb02488/`; the included `SHA256SUMS` verified. No generated numerical artifacts were created.

Only this report, a separate timestamped interaction record and the <2,000-character continuation are authorized on main. After publication, perform one main CI status read without waiting. If pending, record it and return ownership. Next owner: **CHATGPT** to review passing focused evidence and investigate candidate CI failures. No merge, branch deletion, production simulation or release publication is authorized.

Post-push verification: report and interaction record are remotely accessible; local/remote heads matched at evidence commit `725f0d453b8ad6aeb4aaa5849969fc7cc5bae360`. The single main CI query returned [48835548257](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48835548257) `in_progress`. It was not polled; verification ownership returns to ChatGPT.
