# RPC-084 execution report

Date: 2026-12-11. Status: **EXECUTED**. Starting documentation handover: `1f013752bb81af01fada86ea39b8fbcd02864fc0`; tested candidate: `1de4e1a457a7c7b380fe77bb60f914abadb8a76a` (`fix/rpc-084-execution-contracts`). Candidate source digest: `5a4b6c91588bc1365a3b94d15f9a1e10bd321736c6eca2fa3bcdc8460203522e`; baseline b3 digest: `3f15854dffafd679b963c76f264ef877344cd9a5597ad846fe90a7b56ad89719`. Main and candidate refs remained unchanged during validation. Documentation handover `0edd717fa301ddfe8ff657e01f45512995aec894` was pushed to main; its full regression CI run 48774756686 passed. Candidate refs remain unchanged; PR #36 is open/draft at the exact candidate. Candidate CI runs 48772271261 and 48772174746 passed; starting-main CI 48772575904 and RPC-083 evidence CI 48767743015 passed.

All validation used the sole registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, using the existing `/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.venv/bin/python`. It started at b3, was switched to the exact candidate for regressions, briefly to b3 and back for the paired numerical captures, and was left clean at the candidate. Registration is unchanged. The only ignored worktree entries are 23 Python/pytest cache paths. Both stashes, all five tag refs, and the principal checkout are unchanged. No source correction, new test, config/data edit, result modification, branch, worktree, install, or production run was made.

## Candidate gates and environment

The candidate is exactly one commit ahead of RPC-083 evidence main `b4da524ddb4f07130c717408bef552c788f0dd8f`. The nine changed paths are `Makefile`, `software/orchestration/run_proposal.py`, `software/src/mrpc_sim/proposal/{plan.py,run.py}`, `software/src/mrpc_sim/shared/{operations.py,run_contracts.py}`, and `software/tests/{test_execution_contract_invariants.py,test_phase_space_cli_planning.py,test_proposal_result_store.py}`: 246 insertions, 13 deletions. No configuration, scientific input, or solver-algorithm path changed. The pinned plan snapshot and integrated-equivalence scripts were copied from candidate Git and byte-compared with b3 versions; both scripts are unchanged.

Preflight passed in the tested process: Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3; both packages import from the reusable worktree; config and data roots resolve to its `configs/` and `data/`; explicit `PYTHONPATH`, `MPLBACKEND=Agg`, and `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=1` were verified. `simulation_code_digest()` equaled the explicit worktree digest on repeated preflight and differed from baseline. Python compilation of all eight changed Python files and both pinned scripts passed (`py_compile`, exit 0).

## Contract and preservation evidence

Focused command, exit 0: `timeout 180 "$PY" -m pytest -q software/tests/test_execution_contract_invariants.py software/tests/test_proposal_result_store.py software/tests/test_proposal_execution_order.py software/tests/test_phase_space_cli_planning.py software/tests/test_stored_point_reuse.py` — **42 passed in 8.80 s**.

The extra isolated harnesses used only small disposable stores under the external artifact directory:

- **A — recording policy:** a two-point run with a rich declared policy and a light override only for p0001 persisted p0001 as light and p0002 as inherited rich. Same-policy resume was accepted; changed effective policy was rejected before manifest or timing-log mutation. The focused tests also verify explicit overrides and single-point resume matching/rejection.
- **B — seeded resume:** complete region-marked, region-marked with its point missing, and point-marked with no region seed field were all rejected. In each case the executor was not called, every run file remained byte-identical, and the adjacent timing log remained byte-identical (12,837 bytes). The focused regression also verifies surviving point provenance and store-byte preservation.
- **C — resume identity:** missing root and orphan payload rejection (orphan retained), missing explicit CLI/Makefile target rejection, and compatible manifest with missing-point recovery passed the focused/full regressions. An additional incompatible numerical-policy manifest was rejected with run manifest and timing log unchanged. Compatible policy resume and timing-log preservation also passed in the two-point harness. Existing wall-clock checkpoint continuation regressions passed in the full suite, including disk-history continuation and audit-correctness restart cases.
- **D — stop definitions:** malformed positive-count values and unknown mode keys were rejected by the focused parameterized regressions.
- **E — operation schedules:** HV-only, flux-only and combined serialized schedules round-tripped with null unchanged setpoints; equilibrium criteria were retained and a no-op event rejected.
- **F — supported execution:** exact 545-point snapshot and paired integrated trajectory equivalence passed; no broader physical-validity claim is made.

The regenerated plan snapshot was byte-identical to retained RPC-083 `plan_after.log`: 29 proposal records, 545 fixed experiments (337 2D and 208 3D), 2,998,205 bytes, SHA-256 `542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7`. This confirms all 545 experiment definitions remain unchanged.

Full suite ran once with exit 0: `timeout 600 "$PY" -m pytest -q "$WT/software/tests"` — **630 passed, 4 known `ChargeClosureDomainWarning` warnings in 113.41 s**. No retry or warning suppression.

## Paired numerical equivalence

Using the exact pinned, unchanged harness and the same environment, captured b3 first and candidate second (each `timeout 300`). Both captures exited 0. All 12 cases completed with `fixed_time_reached`; each had 45 accepted supersteps and 46 total attempts. The maximum endpoint error in either capture was `5.421010862427522e-20 s`. Exact comparison exited 0: **572 arrays, zero metadata/array mismatches**, including endpoints/completion, schedules/events, operator matrices, raw and derived payload arrays, reactions, and certificates. Existing closure-domain warnings appeared for the native 2D direct anchor in both captures.

## Durable evidence and handover

Complete logs, exit codes, pinned scripts, disposable fixtures, before/after raw and derived arrays, comparison JSON, and state snapshots are retained at `/home/csoneira/rpc-eqs-audit-artifacts/rpc084-1de4e1a457a7c7b380fe77bb60f914abadb8a76a/`. `SHA256SUMS` covers the complete artifact inventory, excluding only the checksum manifest itself. No unexplained numerical discrepancy or packet blocker was observed. No acceptance or merge decision is made here; candidate remains unmerged. Next owner: **CHATGPT**, for independent evidence review and scoped acceptance disposition.
