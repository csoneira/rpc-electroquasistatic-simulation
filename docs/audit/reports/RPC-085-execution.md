# RPC-085 execution report

Date: 2026-12-11. Status: **EXECUTED**. Starting principal main was `1697f3d49840e0048c233691b62d0bb634288aba`, clean and four commits behind origin. After fetch, it was a strict ancestor of origin/main and was synchronized with `git merge --ff-only origin/main` to `d3a9a050b3bda3e7999c3c19cbda0cb8d5c7398b`. Principal checkout and remote main now agree.

## Merge and CI verification

PR #36 is merged, non-draft, with exact head `1de4e1a457a7c7b380fe77bb60f914abadb8a76a`; merge commit is `9d07f5eb462bdb222eab6cacfc424b5ffd964207`, with parents `028f6f6ea1a1f4b5d7ff2fa638dce7cf64f616b4` and that exact candidate. The candidate is an ancestor of current main. Its nine changed paths and 246 additions/13 deletions exactly match the merge commit delta; they do not overlap prior-main documentation changes. The accepted simulation digest is `5a4b6c91588bc1365a3b94d15f9a1e10bd321736c6eca2fa3bcdc8460203522e`.

Post-merge CI [48775986060](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48775986060) passed: **630 passed, 4 known `ChargeClosureDomainWarning` warnings, 54.50 s**. Latest docs-only current-main CI [48776294770](https://github.com/csoneira/rpc-electroquasistatic-simulation/actions/runs/48776294770) passed: **630 passed, 4 known warnings, 49.84 s**. The four warnings are the documented tabulated charge-closure endpoint-extension warnings in the Abbrescia finite-mesh plateau cases. No retries or local tests were run.

## Local synchronization and preservation

The only two registered worktrees remain the principal checkout and `/home/csoneira/.local/state/rpc-eqs/audit-worktree`. The reusable worktree started at the exact candidate, was clean in tracked/untracked files, and contained only ignored `.pytest_cache`/`__pycache__` entries. The candidate was an ancestor of authorized current main; the worktree was switched with `git switch --detach d3a9a050b3bda3e7999c3c19cbda0cb8d5c7398b` and left detached and clean there. No reset, force, clean, additional worktree, branch deletion, tests, simulations, or source/config/data/result writes were performed.

Existing stashes (two) and tag refs (five) match the RPC-084 starting snapshot. The principal checkout stayed clean through synchronization. RPC-084 external artifacts passed their complete `SHA256SUMS` check. The post-merge source diff relative to its first parent contains only the nine accepted candidate files; changes from merge commit to current main are documentation-only.

Using the existing principal `.venv/bin/python`, the final actual-process preflight passed with Python 3.10.12, NumPy 2.2.6, SciPy 1.15.3; imports resolve from the reusable worktree; config and data roots resolve to its `configs/` and `data/`; absolute `PYTHONPATH`, `MPLBACKEND=Agg`, and one-thread BLAS/OpenMP settings were checked. `simulation_code_digest()` equals the explicit worktree digest and the accepted value above.

Logs, CI metadata, ref/worktree/stash/tag snapshots, merge diff inventories, preflight output and exit status are retained at `/home/csoneira/rpc-eqs-audit-artifacts/rpc085-d3a9a050b3bda3e7999c3c19cbda0cb8d5c7398b/`, covered by its `SHA256SUMS`. The separate prompt/answer interaction record is `docs/interactions/2026-12-11_11-52-14_codex_rpc085_continue.md` (UTC record time; prompt receipt time unavailable).

## Handover

No blocker or discrepancy was observed. Current branch heads and the two-worktree registration are preserved; reusable audit worktree is detached at current main d3a. No branch or tag deletion or release publication was performed. Next owner: **CHATGPT** for final closeout; no additional general audit is authorized.
