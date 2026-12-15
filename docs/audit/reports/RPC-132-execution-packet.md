# RPC-132 — validate certified adjacent rounded companion

Owner CODEX. Scientific candidate `b793cf902ee1912b6d97802aad8a3cd83a859eca`. [RPC-131 review](RPC-131-review.md). Run focused tests and one corrected retained event, only if tests pass:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc132.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc132.sh)
```

90 s focused tests, 90 s driver timeout, 300 s aggregate active budget. Verify clean exact candidate and import origin, measure new source digest and verify consistency, seven retained hashes, axes/index identity, exact C/G, fixed values, zero flux and grouping. Use RPC130 event006_before split state, no repeated finite step. Execute one unchanged ideal solve with corrected storage path. Record focused test summary, new digest, actual returned/failure and stage arrays. Gate: tests pass; ideal and combined match retained bitwise; recovery flag true; returned pair matches offline RPC131 direct grouped fsum bitwise; fixed/flat and strict exact/longdouble charge pass; only nodes3366/3771 change rounded target, adjacent floats with independently verified nearest residual and matching metrics; two capacitance solves; no setpoint mutation. Report work, residuals, hashes and actual gate. Stop first failure; no retries, extra solves, local repair, tolerance/physics changes, duplicated CI or release. Publish even blocked via shared checker and expected parent on develop, UTC footer.