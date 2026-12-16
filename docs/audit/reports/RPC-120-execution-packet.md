# RPC-120 — corrected fixture, unchanged numerical candidate

Owner LOCAL CODEX; exact develop `6eba1ae9f83b1731032735b4de5e9120352a568e`. [RPC-119 review](RPC-119-review.md). Prior execution stopped at four synthetic-test failures, no native simulation. Only test fixture corrected; production solver unchanged. The new fixture explicitly verifies that both initial and all eight trial residuals are within existing balance allowances, while every trial worsens frozen merit. The old unbalanced-full-trial negative test still rejects. Fresh full undamped certification is required.

Execute once:

```bash
git fetch origin main && bash -n <(git show origin/main:docs/audit/tools/run_rpc120.sh) && bash <(git show origin/main:docs/audit/tools/run_rpc120.sh)
```

Check exact candidate, environment and source digest (same as 6212890). Run the focused tests; only if green perform one bounded native cold-start run of the same disk-spacer point, unchanged 1052 accepted-step cap. 120 s external simulation timeout, 300 s aggregate active budget. Acceptance unchanged: numerical exit 0, exactly 1052 accepted steps, at least nine active, zero active solver errors, all accepted active full/half advances completed, complete persistence and unchanged numerical controls. Record certified recovery counts and actual endpoint. No full cycle or independent physical conservation certification. No source changes, retries, full suite rerun, tolerance relaxation, reference relabeling or promotion. Always publish evidence and handover; if shell syntax check fails, publish blocker separately without running script. ChatGPT reviews results.