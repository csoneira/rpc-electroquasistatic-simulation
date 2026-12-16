# RPC-150: atomic v0.4.0 candidate preparation

Owner CODEX. Scientific source `b793cf902ee1912b6d97802aad8a3cd83a859eca`, old digest `bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58`. [RPC-149 acceptance and preparation criteria](RPC-149-review.md). Execute once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc150.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc150.sh)
```

90s simulation timeout,160s driver,300s aggregate. Verify pinned source/config/tests and old provenance. Create local version-only commit from remote develop, actual digest/revision, do not push alone. One genuine Example01 regeneration and unchanged strict relocated test; verify six old/new managed hashes, reviewed numerical equivalence and display agreement per review. Restore clean audit checkout. Publish version-only commit and compatible reference/manual/result/handover together only if all gates pass; otherwise evidence-only commit on original remote parent. No rerun or discretionary repairs, source/default/tolerance/test/config/workflow changes, production mutation, test/main promotion or tag. Verify actual remote and cumulative paths. ChatGPT checks exact-head CI and release readiness. UTC footer.