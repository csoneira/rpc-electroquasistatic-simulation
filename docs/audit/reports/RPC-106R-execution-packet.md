# RPC-106R: isolated local regression and one GUI reproduction

Owner LOCAL CODEX. Candidate `cfcd6d23997910a31d7fa7b90601d269a8504721`. RPC-106 stopped before GUI at pytest collection due incompatible third-party pytest_asyncio plugin. CI Python 3.11: 702 passed, sole failure expected old reference digest mismatch. No simulation executed; worktree clean. Local pytest autoload disabled for the synchronous focused tests only; no package installation or test changes.

Run from principal repository:

```bash
git fetch origin main && bash <(git show origin/main:docs/audit/tools/run_rpc106r.sh)
```

Same original GUI driver, actual preview/plan/one confirmed 200 s simulation/analysis, exact numerical comparison, conditional six-file genuine reference refresh; 115 s external GUI timeout, 300 s aggregate active budget. Final refreshed reference CI required; no provenance override. Archive only new run/metadata, publish success/failure automatically. No retry, source repair, full CI rerun, merge or release. If publication fails, report exact error and artifact path.
