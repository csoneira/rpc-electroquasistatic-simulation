# RPC-081 authorized Git housekeeping

## Preconditions and preservation

- Fast-forwarded clean main from `8bf0cb5581973d4084894cefd3f957e0fc28469c` to the authorized docs-only head `fc3672bd2ad022b332e9f3f764dde2ca71d27ce3`. PR #35 was merged; GitHub reported no open PRs. Audit tip `9b5e5f4d1f67829755351e7ca543299b702679ae` was the merged PR head and reachable from main. Post-merge CI was successful (run `48742074446`).
- Confirmed exactly two registered worktrees before changes: clean principal `main` and clean detached reusable audit worktree at the exact audit tip. The reusable worktree had ignored Python/pytest caches only. Main had clean tracked/untracked state. Both local branches were merged; the local audit branch tip `e4a16fd` was an ancestor of the remote audit tip and main. Two stashes and five tags matched the RPC-080 inventory.
- Verified the RPC-078 artifact inventory before operations: all 389 `SHA256SUMS` entries passed; manifest SHA-256 `6151f4b2b852167284af09397c62b3638d5dd217150734c3334a673a28567a96`.

## Authorized operations and results

- Disabled sparse checkout in the principal checkout with `git sparse-checkout disable`. Beforehand there were zero skip-worktree and zero assume-unchanged index entries and no tracked `legacy/PAST_ARTIFACTS` path. Afterwards `core.sparseCheckout` was unset (not true), the index flags remained zero, tracked/untracked status remained clean, and the complete ignored-status listing was byte-identical. `git sparse-checkout list` still displays the old stored patterns (`/*` and `!/legacy/PAST_ARTIFACTS/`); with sparse checkout disabled and no skipped index entries, these patterns are inactive. No file was deleted or restored into the index; all ignored scientific outputs remained intact.
- Deleted the merged local branch using `git branch -d audit/scientific-transparency`; it was not checked out by any worktree. Before remote deletion, `git ls-remote` confirmed main at `fc3672b` and the audit ref at the authorized `9b5e5f4`, and the no-open-PR query was repeated. Deleted only that exact remote ref with `git push --force-with-lease="refs/heads/audit/scientific-transparency:9b5e5f4d1f67829755351e7ca543299b702679ae" origin ":refs/heads/audit/scientific-transparency"`. The lease succeeded; `git fetch --prune origin` removed the corresponding remote-tracking ref. No other ref was deleted or force-updated.
- Verified the audit commit remains reachable from `origin/main`, and the reusable worktree remains detached and clean at `9b5e5f4`. Final inventory before this report commit: one local branch (`main`), one remote branch (`origin/main`, plus symbolic `origin/HEAD`), two registered worktrees, two unchanged stashes, and five unchanged tags. Main was clean at `fc3672b` and matched `origin/main`. Scientific results, ignored outputs, venv, stashes, tags, and artifact files were not changed.

## Commands

Executed the RPC-081 precondition and postcondition commands, including `git fetch origin`, `git merge --ff-only "$SHA"`, exact ancestry/ref checks, worktree/stash/tag inventories, and the RPC-078 `sha256sum -c SHA256SUMS` check. Authorized mutations were:

```bash
git sparse-checkout disable
git branch -d audit/scientific-transparency
git push --force-with-lease="refs/heads/audit/scientific-transparency:9b5e5f4d1f67829755351e7ca543299b702679ae" origin ":refs/heads/audit/scientific-transparency"
git fetch --prune origin
```

No source edits, tests, simulations, stash operations, tag changes, GC, worktree removal, or release publication.

Packet status: **COMPLETE**. Next owner: **CHATGPT** for final verification. No further local cleanup task is pending.
