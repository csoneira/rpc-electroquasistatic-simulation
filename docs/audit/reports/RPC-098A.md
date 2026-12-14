# RPC-098A | Authorized reconciliation and exact branch cleanup — READY

2026-12-14 UTC. User explicitly authorized both the documentation-only reconciliation merge and removal of docs/prototype-user-manual after reading RPC-098-reconciliation.md. This packet supersedes the earlier blocked proposal and RPC-098 inventory execution instructions. Codex owns bounded execution; ChatGPT owns reasoning and acceptance. Maximum 300 s aggregate active execution including preparation, each external command timeout 60 s. No local numerical tests, builds, simulations, cache cleaning, reset, rebase, force-push of main, extra worktrees, archive relocation or stash/tag deletion. Do not recreate the old home audit-artifacts directory. Record succinct evidence in Markdown; no new local evidence directory.

## 1. Preconditions and exact reconciliation

Read this packet and current CONTINUATION from freshly fetched origin/main (not the stale local checkout). Fetch without pruning. Pin remote to the single current READY packet commit, whose parent must be 18c36a38bf7d6abfc4e5c214661e67685f024311; verify its changes limited to this packet, CONTINUATION and the authorization interaction record. Verify remote HEAD has not advanced; correct principal checkout, clean tracked/untracked status, main checked out, single local-only commit 580323a, parent dfe006c15b65dd5fb868925540da9b975f640812. Resolve full local SHA. Verify exact parent-relative diff is a single addition of docs/interactions/2026-12-14_09-23-09_codex_rpc097_continue_no_packet.md; remote does not contain that path. Remote changes from common ancestor must all be under docs/. Record actual local refs/upstreams, worktrees/HEADs, stash and tag identifiers. Do not inspect stash contents. Preserve the reusable detached audit worktree and ignored scientific outputs. Stop on any mismatch.

Use these operations in order, checking every exit code and invariant; do not run as an unchecked shell sequence. Set remote, local and path to the exact verified values above.

```bash
git merge-tree --write-tree "$remote" "$local"
# Require exit 0 and exactly one tree SHA; assign it to tree.
git cat-file -t "$tree"
git diff --name-status "$remote" "$tree"
git rev-parse "$tree:$path"
git rev-parse "$local:$path"
# Require tree type, exactly A <path>, identical blob hashes.
git commit-tree "$tree" -p "$remote" -p "$local" -m "Reconcile local interaction archive with main"
# Assign new SHA; verify exact parent order, tree and one-file delta.
git show -s --format='%H %P %T' "$new"
git diff --name-status "$remote" "$new"
# Recheck local main, clean status and actual remote main unchanged.
git merge --ff-only "$new"
git push origin refs/heads/main:refs/heads/main
```

Verify actual remote main equals new, both old tips ancestors of new, local main equals remote, exact added file and original blob preserved, clean status. If merge-tree unavailable or any unexpected failure, stop and report; no alternate merge, reset, rebase or retry. This is the single authorized reconciliation merge, not a source change.

## 2. Finish branch inventory and remove exact redundant ref

Enumerate all local heads, remote-tracking refs, live remote heads, worktrees and open PRs; compare each non-main branch with current main. Preserve any ref outside the following explicit allowlist. Check remote main still equals reconciliation commit, no open PRs, and docs/prototype-user-manual tip exactly fced585f49ee10ba1213df9566c80102c3a616f7, ancestor of current main, no branch-only commits. If corresponding local branch exists, require exactly same tip, not checked out in any worktree; if any mismatch, stop before deletion and report. If corresponding tracking ref exists, require exact same tip. No other branch deletions.

Only after all checks, delete the exact live remote ref with expected-tip lease:

```bash
git push --force-with-lease=refs/heads/docs/prototype-user-manual:fced585f49ee10ba1213df9566c80102c3a616f7 origin :refs/heads/docs/prototype-user-manual
```

The lease is solely for this authorized deletion; never force-update main. If identical local branch exists, recheck ancestry and checked-out status then use git branch -d docs/prototype-user-manual. If that refuses, stop and report; no -D. If the identical remote-tracking ref still exists after the successful push, delete only that exact stale tracking ref via git update-ref -d refs/remotes/origin/docs/prototype-user-manual fced585f49ee10ba1213df9566c80102c3a616f7. Do not prune other refs. Verify actual remote heads, local heads, tracking refs, open PRs, worktrees, unchanged stashes/tags, clean local main, zero main divergence. If other unexpected refs exist, preserve and list them; no blanket claim of sole branch.

## 3. Publish and hand back

After remote reconciliation, write RPC-098A-execution.md with exact SHAs, parent order, tree/blob verification, refs before/after, status, deletion command/exit, preservation checks and elapsed. Record separate interaction entries for both previously blocked Codex turns and current turn if not already archived; preserve the original 580323a record bytes. Do not create another local-only archive commit on divergent history. If blocked before reconciliation, preserve each interaction separately outside the repository in a durable user-chosen location and report location, rather than committing to divergent main. Only after successful reconciliation and rechecking remote HEAD, commit authorized evidence and handover as docs-only normal FF, push without force; verify actual remote and local main match, clean status. CONTINUATION <2000 chars EXECUTED/PARTIAL/BLOCKED, owner CHATGPT. Check CI once; no polling. No further local work. User wants low Codex token usage; execute exact bounded checks only.
