# RPC-098C | Older-Git-compatible reconciliation — READY

2026-12-14 UTC. Supersedes RPC-098B. User's existing authorization covers the exact documentation-only reconciliation preserving both local commit identities and deletion of the exact fully merged documentation branch. RPC-098B stopped before mutation because installed Git lacks merge-tree --write-tree (exit 128). Local main reportedly f56455d, original 580323a still available, stashes/tags/worktrees unchanged. No further rebase/reset/cherry-pick, ordinary pull, force-update of main, extra worktree, tests/builds/simulations, cache cleaning, stash/tag deletion or archive relocation. Maximum 300 s aggregate active execution; 60 s per external command. Do not recreate the historical audit-artifacts directory. A temporary index only, automatically removed, is permitted. ChatGPT tested the temporary-index/three-parent construction successfully in an isolated synthetic repository; not on the actual local checkout or its installed Git version.

## 1. Exact preconditions

Fetch without pruning and read instructions directly from origin/main BEFORE synchronization:
```bash
git fetch --no-prune origin
git show origin/main:docs/audit/coordination/CONTINUATION.md
git show origin/main:docs/audit/reports/RPC-098C.md
```

Pin remote to the single current READY commit whose sole parent is 2b49cd89b75625d4eda06fa1feaab384010bbb97; require its changes only RPC-098C.md, CONTINUATION.md and the 09-57-51 authorization-continuation interaction. Verify remote HEAD unchanged. Correct principal checkout, main checked out and clean tracked/untracked status, local tip f56455d (resolve full SHA), sole parent 2374cbf5dd7ca26e9c63e58379ee6bb648b6292d, exactly one local-only commit versus pinned remote. Resolve original 580323a (full SHA), sole parent dfe006c15b65dd5fb868925540da9b975f640812. Define path as docs/interactions/2026-12-14_09-23-09_codex_rpc097_continue_no_packet.md. For BOTH local commits, own-parent git diff --name-status must show exactly A <path>; git ls-tree at that path must show mode 100644, type blob, identical blob IDs. Require git ls-tree "$remote" -- "$path" returns empty output (success, not a failing rev-parse). All remote changes since each local parent under docs/. Record actual local refs/upstreams, worktrees/HEADs, stash and tag identifiers. Do not inspect stash contents. Preserve ignored results and detached worktree. Stop before mutation on mismatch.

## 2. Construct and verify exact tree using a temporary index

Set remote, local, original and path to the verified values above. Set blob from git rev-parse "$local:$path". No merge-tree command is used. The following shell fragment builds an exact copy of the remote tree plus the single verified record. Run in Bash, with failure checks. The index is in a newly created temporary directory and never touches the principal index. Three-argument --cacheinfo syntax is deliberately used for compatibility.

```bash
blob=$(git rev-parse "$local:$path") || exit 1
[ "$blob" = "$(git rev-parse "$original:$path")" ] || exit 1

tree=$(
    set -eu
    tmp=$(mktemp -d)
    trap 'rm -f -- "$tmp/index" "$tmp/index.lock"; rmdir -- "$tmp"' EXIT
    export GIT_INDEX_FILE="$tmp/index"
    git read-tree "$remote"
    git update-index --add --cacheinfo 100644 "$blob" "$path"
    git write-tree
) || exit 1

[ "$(git cat-file -t "$tree")" = tree ] || exit 1
[ "$(git diff --name-status --no-renames "$remote" "$tree")" = "$(printf 'A\t%s' "$path")" ] || exit 1
[ "$(git rev-parse "$tree:$path")" = "$blob" ] || exit 1
[ "$(git ls-tree "$tree" -- "$path")" = "$(git ls-tree "$local" -- "$path")" ] || exit 1
```

Verify ordinary principal status still clean and refs unchanged. Create one reconciliation commit and verify it before any ref change:
```bash
new=$(git commit-tree "$tree" -p "$remote" -p "$local" -p "$original" -m "Reconcile local interaction archive with main") || exit 1
[ "$(git show -s --format=%P "$new")" = "$remote $local $original" ] || exit 1
[ "$(git rev-parse "$new^{tree}")" = "$tree" ] || exit 1
[ "$(git diff --name-status --no-renames "$remote" "$new")" = "$(printf 'A\t%s' "$path")" ] || exit 1
```

Recheck clean principal, local main unchanged, actual remote main unchanged. Execute git merge --ff-only "$new", then git push origin refs/heads/main:refs/heads/main (normal push only). Verify actual remote and local main equal new, remote/local/original all ancestors of new, exact one added file, original blob and mode preserved, clean status. Third parent preserves the original pre-rebase object. No further history rewrite or retry on unexpected failure.

## 3. Exact authorized cleanup

Enumerate all local heads, remote-tracking refs, live remote heads, worktrees and open PRs; compare non-main refs with new main. Preserve any ref outside exact allowlist. Verify remote main unchanged, zero open PRs, live docs/prototype-user-manual tip fced585f49ee10ba1213df9566c80102c3a616f7, ancestor of main, no branch-only commits. If corresponding local or tracking refs exist require exact same tip; local branch not checked out in any worktree. Then:
```bash
git push --force-with-lease=refs/heads/docs/prototype-user-manual:fced585f49ee10ba1213df9566c80102c3a616f7 origin :refs/heads/docs/prototype-user-manual
```
Only this deletion uses a lease. If identical local counterpart exists, use git branch -d docs/prototype-user-manual; if refused stop, no -D. If identical tracking ref remains, use git update-ref -d refs/remotes/origin/docs/prototype-user-manual fced585f49ee10ba1213df9566c80102c3a616f7. Do not prune other refs. Verify actual remote heads, local heads, tracking refs, PRs, clean synchronized main, detached worktree and unchanged stashes/tags. Report any other ref, never delete it.

## 4. Publish evidence

Write RPC-098C-execution.md with exact SHAs, Git version, parent order, tree/blob/mode checks, refs before/after, commands and exit codes, preservation checks and elapsed. Record separate Codex interaction summaries for previous unarchived blocked turns and current turn; preserve original record bytes. Only after successful reconciliation and confirming remote HEAD unchanged, commit evidence and handover as docs-only FF, push normally, verify actual local/remote main match, clean status. CONTINUATION <2000 chars, owner CHATGPT, EXECUTED/PARTIAL/BLOCKED. Check CI once. If blocked before reconciliation, do not commit on divergent history; preserve individual records separately. No further work.