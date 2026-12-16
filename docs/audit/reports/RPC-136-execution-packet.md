# RPC-136 — controlled active split irradiation onset

Owner CODEX. Scientific candidate `b793cf902ee1912b6d97802aad8a3cd83a859eca`, digest `bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58`. [RPC-135 acceptance](RPC-135-review.md). Execute once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc136.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc136.sh)
```

90s driver timeout, 300s aggregate active budget. Verify pinned source, four input hashes, exact unscaled RPC116/RPC125 source identity, axes/indices, C/G. Convert ordinary 100s pre-irradiation seed to grouped split state at 2000V with 1S grouping; preserve rounded companion. Set original nominal flux 1000Hz/cm², unchanged HV. Three predetermined advances dt=0.001,0.001,0.002s; no adaptive driver. Require actual returned states, unchanged fixed/flat references, nonzero finite deposition, independently reconstructed exact conductive/displacement minus re-evaluated deposition current and strict local/terminal balance. Retain all pairs, source/field arrays, failed iterate/matrix when available, actual certified endpoint and diagnostics. Gate completed=true and all three certificates pass; exit alone not success. Stop first failure, no repeats, extra solves, stationary solve, tolerance/physics changes, local repair or release. Not native restart or active closure validation. Publish even blocked/partial via shared checker and expected parent on develop, UTC footer.