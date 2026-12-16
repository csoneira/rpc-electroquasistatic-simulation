# RPC-134 — matched passive temporal refinement

Owner CODEX. Scientific candidate `b793cf902ee1912b6d97802aad8a3cd83a859eca`, digest `bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58`. [RPC-133 acceptance and criteria](RPC-133-review.md). Run once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc134.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc134.sh)
```

90 s driver timeout, 300 s aggregate active budget. Verify pinned source, four input hashes, spatial/node identity, C/G, zero fixed voltage/flux and grouping. Use exact RPC133 step_011_after pair. Three matched branches of 0.25 s at dt=0.125,0.0625,0.03125 s, 2/4/8 steps, common times0.125/0.25 s. Unchanged strict split controls. Check exact free/terminal current, nonincreasing capacitor energy and relative BE energy identity defect <=1e-6 per step. Compare signed gap-column fields, scalar energy, integrated terminal charge, report current separately; apply predeclared relative differences and observed-order gates in review. Retain every step and common-time sample; report completed and accuracy_pass separately, actual counts, residuals, energy losses, orders and hashes. Stop first solver/conservation failure; no retries, extra solves, extra branches, tolerance or physics changes, repeated tests, release or equilibrium claim. Publish even blocked/partial via shared checker and expected parent on develop, UTC footer.