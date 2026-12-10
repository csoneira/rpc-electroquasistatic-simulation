# RPC-072 | 2026-12-10

Status: EXECUTED. Tested `937bc9fedc4e7b35fd95516f5866ad4f85aed999`; branch `audit/scientific-transparency`, PR #35. Evidence: [RPC-072 execution report](../reports/RPC-072-execution.md).

- Re-executed in reusable worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`. Compile passed; focused 108 passed (9.41 s); full 567 passed, 4 expected `ChargeClosureDomainWarning`s (101.52 s). All exits 0. Both preflight digests matched `12097fd7d01abda86fee95fe4a732825924c5772bfb89e5817afafc47d824c4c`. Rerun logs/hashes: `/home/csoneira/rpc-eqs-audit-artifacts/rpc072-reusable-20261210-937bc9fedc4e7b35fd95516f5866ad4f85aed999/`. No simulation or source/config/test/data changes.
- Inventory: main, RPC-058–072, and stale missing `/tmp/rpc-eqs-rpc058-codex`. RPC-058–071 were clean except ignored pytest/Python caches; commit ancestry, committed execution reports, and external artifact directories were verified. Removed those 14 with `git worktree remove` (no force); moved RPC-072 to reusable path; pruned only stale `/tmp` registration. Main and both stashes preserved. Exactly main plus one registered audit worktree remain.
- Exact-checkpoint CI push/PR runs `48549242614`/`48549254365` passed. Evidence push workflow `48551407460` passed. PR #35 was open/draft/mergeable at inspection.

Next owner: **CHATGPT** to review evidence and lead configuration-key validation/inheritance and plan-preservation audit. No merge or simulation was performed.
