# RPC-087 execution report

Date: 2026-12-11. Status: **EXECUTED**. Local verification stayed within the focused packet; no source, test, production configuration, scientific input or result was changed by this execution.

## Checkpoint and safeguards

- Starting local `main` was clean at `a35d7cbbb8e3a9df25bfdfb7f976c0615499b7ae`; after fetch, remote `main` was `df6e6aaf14d7d3a0d3ee2529dc132958ce5f5cd9` and a clean fast-forward brought the principal checkout to that head. The RPC-087 handover commit changes documentation only.
- Exact candidate: `fix/rpc-087-execution-identity` at `f8a8ee04891c0f74840da2b62bc6f209ce4e16a7`, open draft PR #37 against `main`. Candidate and current main diverge at `a35d7cbbb8e3a9df25bfdfb7f976c0615499b7ae`: main contains six RPC-087 handover documentation paths, while the candidate adds/changes seven implementation/test paths. The audited baseline is an ancestor of the candidate. The exact candidate was tested; this does not assert it includes current main’s later documentation commit or authorize a merge.
- Sole reusable worktree: `/home/csoneira/.local/state/rpc-eqs/audit-worktree`; switched by `git switch --detach f8a8ee04891c0f74840da2b62bc6f209ce4e16a7`. It was clean before switching and has no tracked/untracked changes afterward; ignored files are Python caches and `.pytest_cache`. Principal checkout was clean after synchronization. Two stashes and five tag refs match the RPC-086 preserved snapshot. The RPC-086 artifact checksum manifest remains present. New evidence is at `/home/csoneira/rpc-eqs-audit-artifacts/rpc087-f8a8ee04891c0f74840da2b62bc6f209ce4e16a7/`.
- Existing principal virtual environment, Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3. Actual process imported `mrpc_sim` and `mrpc_analysis` from the reusable candidate worktree; config/data roots resolved there. Environment was explicit absolute `PYTHONPATH`, `MPLBACKEND=Agg`, and one-thread OpenBLAS/OMP/MKL. Candidate simulation digest: `a0550c47473048d4db76e4e7c8a7033d044e4b293a40543a7188e6167167e41c`.

## Focused regression

Executed once, exit 0:

```text
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 /usr/bin/time -f 'elapsed_seconds=%e' -o "$ART/focused.time" timeout 120 "$PY" -m pytest -q software/tests/test_proposal_result_store.py software/tests/test_proposal_execution_order.py software/tests/test_analysis_store_integrity.py software/tests/test_configuration_provenance.py
```

Result: **37 passed in 6.46 s**; timed command elapsed **7.12 s**. Four added regressions were inspected in the candidate diff and passed:

- `test_resume_refuses_valid_point_from_different_stop`: rejects cross-stop point reuse and verifies the target store bytes remain unchanged.
- `test_numerical_policy_divergence_refused_before_mutation`: rejects mismatch between declared and actual point numerical policy before region mutation or directory creation.
- `test_wrong_campaign_member_refused_by_all_analysis_paths`: eager point/region, streaming and derived paths reject the wrong bound campaign member; no analysis directory is created.
- `test_matching_execution_identity_survives_resume`: matching resume completes while preserving proposal/point identities and point manifest bytes.

The existing execution-order mock fixture now exposes the result’s digest, recording policy and operation schedule and accepts the execution identity in the mocked saver; the updated helper uses the production region-manifest builder. Assertions for run order, compatible resume and execution identity are present. No full local suite, syntax-only pass, numerical equivalence, catalog snapshot, build or extra harness was run, per packet. Measured component durations were preflight 1.4 s and focused pytest 7.12 s; total preparation/report time was not captured as one timer and the 300 s budget was not exhausted.

## CI and retained logs

The candidate check was already complete at preflight; GitHub reported success for push CI [48786018642](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48786018642) and PR CI [48786067145](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48786067145). A second status read after the focused run reconfirmed success; there was no wait or polling loop. The synchronized main documentation checkpoint CI [48786335583](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48786335583) passed.

After the evidence handover was pushed to main, the single permitted status query found CI run [48788126325](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48788126325) `in_progress`. It was not polled; verification ownership returns to ChatGPT.

External preflight/focused logs, elapsed time and exit files are covered by that directory’s `SHA256SUMS`, which was verified. No large output or scientific artifact was generated. Local changes on main are documentation-only handover/interaction records. RPC-086 findings outside P01–P03 remain open as documented in its execution report.

## Handover

The focused P01–P03 correction regressions pass on the exact candidate. Next owner: **CHATGPT** to review this evidence and the exact-candidate CI before deciding whether further acceptance or integration is appropriate. This packet does not authorize merge, source repair or scientific simulation.
