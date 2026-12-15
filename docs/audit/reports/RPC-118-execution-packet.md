# RPC-118 — retained-state diagnostic of recoverable Newton failures

Owner LOCAL CODEX; exact develop `36a3ae2390052622dde5e9d7c6b9c13227524812` unchanged. RPC-117 crossed onset but two rejected attempts violated the zero-error gate. [Review](RPC-117-review.md). Use hashed retained RPC-116 and RPC-117 artifacts, not a new cold start. Execute once:

```bash
git fetch origin main && bash <(git show origin/main:docs/audit/tools/run_rpc118.sh)
```

Replay the 11 recorded active attempts using the native current model, original pre-event state, unchanged setpoints and timesteps. Check exact conductance/capacitance matrices and node indices, status/stage correspondence and final voltage against hashed persisted result. At failed advances capture actual undamped update, balance allowance, all eight trial residuals, edge-wise current residual and diagnostic linear correction from alternate RHS, with diagonal-edge sum differences visible. Edge evaluation is another evaluation of same discrete network, not an independent discretization or proof of attainable physical accuracy. Do not adopt alternative update in trajectory. No local source changes, retries, extra simulations, full CI or tests (already measured). 90 s external replay timeout; 300 s aggregate active budget. Missing artifacts or mismatch: stop, report exact blocker and partial data. Always publish handover. ChatGPT reviews before next numerical correction.