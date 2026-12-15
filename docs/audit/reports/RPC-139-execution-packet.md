# RPC-139: matched native growth-only controller comparison

Owner CODEX. Scientific candidate `b793cf902ee1912b6d97802aad8a3cd83a859eca`, digest `bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58`. [RPC-138 review and criteria](RPC-138-review.md). Execute once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc139.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc139.sh)
```

45s wall per branch,150s outer driver,300s aggregate budget. Verify six hashes, retained RPC137 final pair and original config, C/G and axes/indices. Two new 0.5s native driver integrations at 2000V/dark, identical retained split pair, local time0; baseline grow_below_fraction=.001 and comparison=.01, all acceptance controls unchanged, common samples .25/.5s. No seed reconstruction or native resume. Record attempts, counts, time, exact pairs and integrated accepted half-step terminal charges. Independently certify first and matched endpoint triplets' current/energy; apply fixed baseline-agreement and step-reduction gates in review. Stop first branch failure/partial/sample failure, no repeats, extra solves, additional configurations, source edits, release or production mutation. Report completed, agreement_pass, performance_target_pass separately. Publish even blocked/partial via shared checker and expected parent on develop, UTC footer.