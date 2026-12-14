# RPC-098B | Reconciliation after reported local rebase — READY

2026-12-14 UTC. Supersedes RPC-098A completely. User previously explicitly authorized a documentation-only reconciliation preserving the original local interaction and the exact merged documentation branch deletion. Latest Codex report identifies a rebase that was not authorized by RPC-098A: local HEAD now f56455d, reportedly one commit ahead and two behind remote e9574bd at time of report. Original local commit 580323a, parent dfe006c15b65dd5fb868925540da9b975f640812. This updated bounded packet implements the same authorized content-preserving reconciliation and retains BOTH commit identities if verified. No further rebase/reset/cherry-pick, ordinary pull, force-update of main, extra worktree, tests, builds, simulations, cache cleaning, stash/tag deletion or archive relocation. Maximum 300 s aggregate active execution; each external command timeout 60 s. No new local artifact directory.

## 1. Read remote instructions first, before any synchronization

```bash
git fetch --no-prune origin
git show origin/main:docs/audit/coordination/CONTINUATION.md
git show origin/main:docs/audit/reports/RPC-098B.md
```

Pin remote to the single current READY commit, parent e9574bd23c5f8c6b3f082b7800015b1158307606. Require its delta from that parent consists only of the new RPC-098B packet, CONTINUATION, AGENTS, and the two ChatGPT interaction files for 09-48-57 and 09-50-25. Require correct principal checkout on main, clean tracked/untracked status, main HEAD starts f56455d, its sole parent exactly 2374cbf5dd7ca26e9c63e58379ee6bb648b6292d, and exactly one local-only commit versus pinned remote. Resolve original 580323a to full SHA using local objects/reflog as needed (read-only), require sole parent exactly dfe006c15b65dd5fb868925540da9b975f640812. If original cannot be resolved, stop and report rather than claiming preservation. Do not change any ref to recover it. Define path as docs/interactions/2026-12-14_09-23-09_codex_rpc097_continue_no_packet.md. For BOTH local commit and original require own-parent git diff --name-status to contain only A <path>; require identical blob IDs at that path, and absence from remote. Remote changes since each parent all under docs/. Record refs/upstreams, worktrees/HEADs, stash and tag identifiers. Do not inspect stash contents. Preserve ignored results and detached worktree. Stop before mutation on mismatch.

## 2. Single exact reconciliation, preserving all three histories

Set remote, local, original to verified full SHAs; use the above exact path. Execute sequentially, checking each exit code and invariant:

```bash
git merge-tree --write-tree "$remote" "$local"
# Require exit 0 and exactly one tree SHA; assign tree.
git cat-file -t "$tree"
git diff --name-status "$remote" "$tree"
git rev-parse "$tree:$path"
git rev-parse "$local:$path"
git rev-parse "$original:$path"
# Require tree type, exactly A <path>, all three blob IDs identical.
git commit-tree "$tree" -p "$remote" -p "$local" -p "$original" -m "Reconcile local interaction archive with main"
# Assign new SHA; verify exact parent order, tree and one-file delta.
git show -s --format='%H %P %T' "$new"
git diff --name-status "$remote" "$new"
# Recheck local main, clean status and actual remote main unchanged.
git merge --ff-only "$new"
git push origin refs/heads/main:refs/heads/main
```

Require remote main and local main equal new, remote/local/original all ancestors of new, exact one added file, blob preserved, clean status. The third parent protects the original unrevised commit from future garbage collection; both local variants record the same file once in the final tree. No further history rewrite or retry on failure. If any unexpected result, return BLOCKED/PARTIAL with exact state.

## 3. Exact authorized branch cleanup

Enumerate all local heads, remote tracking refs, live remote heads, worktrees and open PRs; compare non-main refs with new main. Preserve any ref outside exact allowlist. Verify remote main unchanged, zero open PRs, live docs/prototype-user-manual tip fced585f49ee10ba1213df9566c80102c3a616f7, ancestor of main, no branch-only commits. If corresponding local or tracking refs exist require exact same tip; local branch not checked out in any worktree. Then:
```bash
git push --force-with-lease=refs/heads/docs/prototype-user-manual:fced585f49ee10ba1213df9566c80102c3a616f7 origin :refs/heads/docs/prototype-user-manual
```
Only this deletion uses a lease. If identical local counterpart exists, use git branch -d docs/prototype-user-manual; if refused stop, no -D. If identical tracking ref remains, use git update-ref -d refs/remotes/origin/docs/prototype-user-manual fced585f49ee10ba1213df9566c80102c3a616f7. Do not prune other refs. Verify remote heads, local heads, tracking refs, PRs, clean synchronized main, detached worktree and unchanged stashes/tags. Report any other ref, never delete it.

## 4. Publish evidence

Write RPC-098B-execution.md with exact SHAs, parent order, tree/blob checks, refs before/after, commands and exit codes, preservation checks and elapsed. Publish separate Codex interaction records for prior blocked turns and this turn if not archived; faithfully record the reported earlier rebase and do not invent evidence. Preserve original record bytes. Only after successful reconciliation and confirming remote HEAD unchanged, commit evidence and handover as docs-only FF, push normally, verify actual local/remote main match, clean status. CONTINUATION <2000 chars, owner CHATGPT, EXECUTED/PARTIAL/BLOCKED. Check CI once. If blocked before reconciliation, do not commit on divergent history; retain individual interaction records separately. No further work.