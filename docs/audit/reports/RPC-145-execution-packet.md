# RPC-145: genuine Example 01 reference regeneration

Owner CODEX. Scientific candidate `b793cf902ee1912b6d97802aad8a3cd83a859eca`, digest `bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58`. [RPC-144 review and CI diagnosis](RPC-144-review.md). Execute once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc145.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc145.sh)
```

90s simulation timeout,160s driver,300s aggregate. Run unchanged Example01 CLI once in new external evidence directory. Verify historical hashes, actual producing revision/digest, unchanged resolved policies, completion at200s, new managed payload hashes, exact four NPZ primitive-array reproduction, and existing strict relocated read-only regression with scratch fixture path only. If all gates pass, publish genuine six-file teaching reference and manual provenance paragraph with handover/report/archive; otherwise publish only evidence/coordination and retain generated run, no discretionary repair or retry. This is a narrow explicit reference-data authorization, not production mutation. No source, test, workflow, proposal, package metadata or release changes, no provenance override. Report actual replacement status and verify remote expected parent and paths; ChatGPT reviews post-publication CI. UTC footer.