# RPC-143: first whole-cycle accepted-grid temporal refinement

Owner CODEX. Scientific candidate `b793cf902ee1912b6d97802aad8a3cd83a859eca`, digest `bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58`. [RPC-142 review and criteria](RPC-142-review.md). Execute once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc143.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc143.sh)
```

180s inner wall budget,220s outer driver,300s aggregate. Verify 23 primary baseline hashes,1266 manifest entries, six earlier hashes, exact config/matrix/mesh identity. Same zero split seed and physical schedule, four quarter steps per each recorded accepted superstep (1656 new advances), no discarded full trials or baseline replay. Same strict split Newton/impulse controls; record all pairs, source/reactions, separate finite/phase/impulse charges, 17 matched split samples. Gate full endpoint and all85 mixed absolute-relative comparisons per review. Report completed and agreement_pass separately; retain failure/partial states and hashed manifest. No automatic retry/resume, new source/tolerance/default changes, formal order claim, release or production mutation. Publish even blocked/partial via shared checker and expected parent on develop, UTC footer.