# RPC-146: publish reviewed genuine Example 01 reference

Owner CODEX. Scientific candidate `b793cf902ee1912b6d97802aad8a3cd83a859eca`, digest `bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58`. [RPC-145 review](RPC-145-review.md). Execute once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc146.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc146.sh)
```

60s driver timeout,300s aggregate. No new simulation or test rerun. Verify retained RPC145 summary and all12 managed old/new hashes; exact policy, producing provenance and prior unchanged regression pass. Verify reviewed numerical equivalence (all potential differences<=1e-8 V, field-change diagnostic<=1e-12, others exact), all514 central field samples and10 table entries per review. If approved, publish genuine six retained reference files and manual provenance paragraph plus coordination/evidence. Otherwise publish evidence only. No repair, repeat, source/test/workflow/proposal/version changes or release. Remote expected-parent and changed-path verification required; ChatGPT checks CI. UTC footer.