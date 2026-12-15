# RPC-114 — final release tag and branch reconciliation

Owner LOCAL CODEX. Authorized v0.3.0 target exactly `85a2669ce63b2cec3d049bc326dda15b017ae2d7` (verified main integration, not later administrative commit). All three exact post-merge workflows passed: EQS 49406205779, distribution 49406209638, documentation 49406205825, including successful Pages deploy job 152069148077. Historical tag inventory unchanged; v0.3.0 absent. Public asset direct retrieval unavailable to ChatGPT, so verify exact public SVG bytes before tagging. No simulations, source changes, checkout/worktree mutation or CI rerun.

Execute once from principal repository:

```bash
git fetch origin main && bash <(git show origin/main:docs/audit/tools/run_rpc114.sh)
```

Check exact remote heads, ancestry, administrative-only changes, authenticated account, exact successful CI/deploy, public SVG bytes and marker counts. Create immutable annotated tag at verified integration target, confirm peeled target and unchanged historical refs; then fast-forward test and preserve develop/main histories with a merge commit using the exact main tree. No force, resets, rebases, deletion, retry, or tag replacement. Stop on any failed gate, even if partial tag/branch changes have occurred; preserve artifacts and exact observed refs. 300 s active budget, no discretionary work. Publish report, interaction and continuation on main even if blocked; ChatGPT independently verifies release and reconciliation evidence. Main can have subsequent administrative-only commits. No new physical results.
