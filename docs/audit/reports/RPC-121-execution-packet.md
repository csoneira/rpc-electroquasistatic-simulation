# RPC-121 — native full-cycle investigation

Owner LOCAL CODEX; unchanged develop `6eba1ae9f83b1731032735b4de5e9120352a568e`. [RPC-120 acceptance](RPC-120-review.md). Bounded onset verified; do not repeat already passing focused tests or CI. Execute once:

```bash
git fetch origin main && bash -n <(git show origin/main:docs/audit/tools/run_rpc121.sh) && bash <(git show origin/main:docs/audit/tools/run_rpc121.sh)
```

Check exact candidate, import origin, digest and native plan. Same disk_spacers_direct__p0001, native fixed time 11000 s and native 180 s wall-clock budget (explicit CLI equivalent), default snapshots, cold start; no step cap. Outer timeout 210 s; total active budget 300 s. Record operation times/status and details, accepted steps by phase, actual endpoint, all rejected/solver-error attempts, certified recoveries, completion/persistence and exception if any. Full-cycle gate: exit 0, native completed=true, all scheduled operations at 10/100/1000/10000 s and endpoint 11000 s, accepted advances complete and persisted final point. Report recovered Newton errors separately; zero errors is robustness target. A safe wall-clock checkpoint is partial evidence, not completion; preserve it and do not resume until separately authorized. No retries, source/config/tolerance edits, reference changes or promotion. Always publish handover, even if blocked; shell syntax failure requires separate publication. ChatGPT independently reviews.