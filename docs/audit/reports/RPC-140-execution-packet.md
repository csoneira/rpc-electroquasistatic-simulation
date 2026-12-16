# RPC-140: native cold-start cycle with experimental growth setting

Owner CODEX. Scientific candidate `b793cf902ee1912b6d97802aad8a3cd83a859eca`, digest `bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58`. [RPC-139 acceptance](RPC-139-review.md). Execute once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc140.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc140.sh)
```

150s native wall budget,180s outer driver,300s aggregate. Verify pinned source, five input hashes, C/G and axes/indices; exact RPC137 config before experimental grow_below_fraction=.01 override. Original native physical schedule and recording, split grouping1S, unchanged acceptance controls. Unseeded native adaptive integration to11000s if possible; capture all timing, representative raw advances, failures, event pairs and final pair. On wall-limited return save actual controller, final pair/history arrays, mesh identity, resolved config, snapshots, verify lossless readback and hashes. Report actual endpoint, counts, operation/current diagnostics, effective settings, checkpoint availability and full_cycle_completed separately from diagnostic exit. No claim of hard field-change bound, absolute temporal accuracy or product-store checkpoint validation. No retries, automatic resume, extra solves, product default or source changes, release or production mutation. Publish even blocked/partial via shared checker and expected parent on develop, UTC footer.