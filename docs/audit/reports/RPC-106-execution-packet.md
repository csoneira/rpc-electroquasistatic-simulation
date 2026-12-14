# RPC-106: fix preview and complete one GUI reproduction

Owner LOCAL CODEX. Candidate `cfcd6d23997910a31d7fa7b90601d269a8504721`; prior reference `26debb9e941d36afdb80dad19e389cf76db7334b`. RPC-105 proved null hv_feed causes 3D auxiliary mesh exception. Corrected shared mesh (null equivalent to absent), GUI confirmed child --yes, added focused tests. Simulation digest changes: existing reference deliberately stale until regenerated, so full CI is not a pre-execution gate; no acceptance until refreshed candidate passes all CI. No provenance override.

Run from principal repository:

```bash
git fetch origin main && bash <(git show origin/main:docs/audit/tools/run_rpc106.sh)
```

Prepared driver: focused tests, actual GUI preview/plan/one confirmed 200 s run/ANALYZE, matched-time comparison and raw integrity; external 115 s timeout, aggregate active budget 300 s. Exact equality of physical arrays and controls required for automatic reference refresh, not a general numerical tolerance. Only new run/metadata archived; old reference bytes preserved in Git history and local checkout. Only six new genuine reference files may replace corresponding tracked files on candidate, if all gates pass. No merge, retry, source repair, warning suppression or production edits. Automatic report/handover on main even if blocked; report exact publication error if necessary. Do not rerun full CI locally.
