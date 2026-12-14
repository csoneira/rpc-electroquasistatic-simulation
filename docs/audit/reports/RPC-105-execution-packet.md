# RPC-105: preview after startup worker completes

Candidate `26debb9e941d36afdb80dad19e389cf76db7334b`; CI green; owner LOCAL CODEX. RPC-104R automatic publication succeeded, but diagnostic asserted idle while startup analysis worker was active. Corrected driver waits asynchronously for idle (10 s from startup), then calls real preview once; no production code change.

From principal repository:

```bash
git fetch origin main && bash <(git show origin/main:docs/audit/tools/run_rpc105.sh)
```

Same validated interpreter/worktree, 25 s external timeout (+3 s kill grace), automatic success/failure publication. No simulation, CI rerun, additional inspection, retry or source edits. Report actual preview nodes, callback stages or exact blocking error. Target total turn 3 min. No merge or release. If publication fails, report exact error and artifact path.
