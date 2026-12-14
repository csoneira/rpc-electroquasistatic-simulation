# RPC-108: remove the two merged branches

User explicitly authorized complete removal of development/user-examples (9ff2284fe507107cf285c1de26344db8a68f419c) and refactor/root-tooling-layout (b57093883d5341f3fe710a81367af75335c276a9). Both are ancestors of main, no unmerged commits, no open PRs.

From principal repository:

```bash
git fetch origin main && bash <(git show origin/main:docs/audit/tools/run_rpc108.sh)
```

One atomic remote deletion with exact leases, only these two refs, not a force rewrite. Remove matching fully merged local refs and stale tracking refs only if not checked out anywhere; no checkout, reset, prune-all, file or tag deletion. Stop safely on divergence, checked-out branch or moved ref. Automatically publish outcome on main even if blocked. No simulations, CI rerun, additional investigation or retry. Target under 3 min. User authorizes deletion, not release or unrelated cleanup.
