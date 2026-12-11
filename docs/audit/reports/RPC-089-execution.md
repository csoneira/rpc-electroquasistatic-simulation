# RPC-089 execution report

Date: 2026-12-11. Status: **EXECUTED**. Local work was limited to the authorized preflight and focused tests. No source, tests, production configuration, scientific inputs or results were changed by this execution; no simulation or broad audit was run.

## Checkpoint and preflight

- Starting principal `main`: `266864107f4d93afeb35b771053ae69d9f3befff`, clean and synchronized with origin. Candidate branch `fix/rpc-087-execution-identity` resolved to `f6de364ba8685ac28eb8449ac8e932abf605c7ad` (open draft PR #37); previous candidate `a85ac1c059dd89d2927d4190cc586a578deb8bb5` is an ancestor.
- The sole reusable worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree` was clean in tracked/untracked files, with ignored Python caches and `.pytest_cache`. It was detached at the exact candidate using `git switch --detach`; it remains clean there. Two stashes and five tags remain.
- Existing principal virtual environment: Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3. Actual process imports resolved from the reusable candidate worktree; config/data roots resolved there. Explicit absolute worktree `PYTHONPATH`, `MPLBACKEND=Agg`, and one-thread OpenBLAS/OMP/MKL were used. Candidate simulation digest: `2ce4dc40f0dd24d787d442005568afb999c0e76d38ae21af03955ab0ad0e422b`.
- Candidate CI was checked once: push run [48812991965](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48812991965) and PR run [48813001838](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48813001838) were complete/success. No CI polling was done.

## Focused tests

The packet’s command ran once, exit 0:

```text
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 /usr/bin/time -f 'elapsed_seconds=%e' -o "$ART/focused.time" timeout 120 "$PY" -m pytest -q software/tests/test_proposal_result_store.py software/tests/test_proposal_execution_order.py
```

Result: **39 passed in 6.08 s**, timed command elapsed **6.63 s**. Preflight process took 1.3 s. Total preparation/reporting was not timed as one interval; the 300-second active budget was not exhausted. No other local test, snapshot, equivalence, build, harness, review or retry was run.

## Retained evidence and handover

Preflight output/exit, complete test output, elapsed time and exit are retained at `/home/csoneira/rpc-eqs-audit-artifacts/rpc089-f6de364ba8685ac28eb8449ac8e932abf605c7ad/`; the included `SHA256SUMS` verified. No generated numerical artifacts were created.

Only this report, a separate timestamped interaction record and the <2,000-character continuation are authorized on main. After publication, perform one CI status read without waiting. If pending, record it and return ownership. Next owner: **CHATGPT** to review RPC-089 evidence and decide the next bounded checkpoint. No merge, branch deletion, production simulation or release publication is authorized.

Post-push verification: report and interaction record are remotely accessible; local/remote heads matched at evidence commit `c0a337d627544c1595e6caa6ab188dee3fb714d2`. The single main CI query returned [48816517421](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48816517421) `in_progress`. It was not polled; verification ownership returns to ChatGPT.
