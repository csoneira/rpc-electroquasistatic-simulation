# RPC-135 — one finer matched passive trajectory

Owner CODEX. Scientific candidate `b793cf902ee1912b6d97802aad8a3cd83a859eca`, digest `bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58`. [RPC-134 review](RPC-134-review.md). Only early integrated terminal charge accuracy failed; add one finer branch. Execute once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc135.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc135.sh)
```

90 s driver timeout, 300 s aggregate active budget. Verify pinned source, nine exact input hashes, spatial/node identity, C/G, zero fixed voltage/flux and grouping. Verify four retained RPC134 common-time samples and reproduce previous medium/fine differences; no reintegration of retained branches. Original RPC133 step_011_after pair, one new 0.25s branch dt=0.015625s,16 steps. Independently certify exact local/terminal current, nonincreasing energy and BE energy identity relative defect <=1e-6 each step. Compare matched times0.125/0.25s against retained h=0.0625/0.03125s branches. Unchanged relative criteria and observed-order interval from review; report terminal current separately. Retain all new pairs/samples, report completed and accuracy_pass separately, actual counts/errors/hashes. Stop first solver/conservation failure; no further refinement, retries, repeated tests, tolerance/physics changes, equilibrium claim or release. Publish even blocked/partial via shared checker and expected parent on develop, UTC footer.