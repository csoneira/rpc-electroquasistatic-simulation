# RPC-111 — native branch rename and genuine v0.3.0 reference

Owner LOCAL CODEX. User explicitly authorized v0.3.0 and selected develop → test → main. Source candidate `da53631d4e164f04a14e241b6cc6446453663c36` on old remote development. PR #43 closed without merge, superseded. No product merge or tag until ChatGPT independently accepts final evidence and exact CI. Historical tags immutable.

From principal repository, execute once:

```bash
git fetch origin main && bash <(git show origin/main:docs/audit/tools/run_rpc111.sh)
```

Prepared driver first validates clean registered detached worktree and exact remote refs, then uses authenticated GitHub native rename API (csoneira account) to rename development to develop; confirms only new ref at the same SHA. Do not emulate with create/delete, force, prune or touch principal checkout. Local old tracking refs may remain; report only actual remote state. No retry if rename fails or is partially applied. Script then reuses RPC-109 GUI driver: isolated focused tests, preview/plan/one confirmed 200 s run, timeline/analysis, strict digest and physical fingerprint, exact numerical comparison and identical four primitive NPZ hashes (preserves the 514-point SVG). Conditional genuine six-file reference refresh only on develop. 115 s external GUI timeout; 300 s aggregate active budget, stop discretionary work if exceeded. No local full CI rerun, source repair, manual manifest relabel, merge or tag. Main docs-only outcome/handover/interaction even if blocked; preserve evidence and exact errors if publication fails. ChatGPT checks actual refs, reviewed payloads and CI, opens new develop → test PR, promotes only after gates, verifies integrated main and arranges annotated v0.3.0 tag.
