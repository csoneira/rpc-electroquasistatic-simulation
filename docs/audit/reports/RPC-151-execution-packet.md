# RPC-151: final versioned candidate promotion preflight

Owner CODEX. Candidate `d88c9e9c645af9d15ae3e07012d362341ce58014`, digest `e581e43b6fa3a5d68cc15f93b914a0bff2f506f4ce623f4c23f20cfd804e8620`, baseline test `79befcbd3c07bfe4e1918757073c3cc0e98ecf7c`. [RPC-150 acceptance](RPC-150-review.md). Execute once:

```bash
git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop && bash -n <(git show origin/develop:docs/audit/tools/run_rpc151.sh) && bash <(git show origin/develop:docs/audit/tools/run_rpc151.sh)
```

120s driver,300s aggregate. Verify exact versioned source and six reference hashes, producer/digest and prior RPC150 acceptance summary. Use existing plan snapshot tool on isolated archived test baseline and pinned candidate, same interpreter; require exact complete plan-input reproduction, report actual counts and hashes. No simulation, regression rerun, build/install, repair, source change or branch promotion. Preserve snapshots and evidence even blocked. Publish via shared checker and expected parent on develop. ChatGPT opens promotion PR after acceptance; no main/test/tag changes by Codex. UTC footer.