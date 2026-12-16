# RPC-156 — publish the immutable annotated v0.4.0 tag

Owner: CODEX. Control: remote develop; dispatch only from live handover #66 READY. One objective: publish the user-authorized immutable annotated release tag on exact integrated main commit 590f34362e1714c8fc4c6d3914689ab5237ec5ae. Product tree 0476853fef2ad31a09578b2f13290932267c3b55; package version 0.4.0. [CI acceptance](RPC-156-review.md); [original user approval](RPC-152-review.md). No source, configuration, reference data, branch promotion, GitHub Release object, simulation, install, or test rerun is authorized. ChatGPT will reconcile branches after accepting the tag evidence.

## Preflight
Use the existing repository/worktree per project adapter, with no checkout change; inspect origin URL, worktree registration and clean audit worktree including untracked/ignored files. Preserve principal checkout, existing refs, stashes and files. Fetch origin develop, main and test without pruning or fetching tags; verify the authoritative remote handover, expected target main and test 042ce158b2a10f224a7ce7e4eb386fb9822b6c6d; verify exact main tree and package version from Git objects. Stop if refs, owner, checkout integrity or authorization differ. No other worker. Use ordinary local Git identity; no configuration edits. Use least expensive reliable available execution model; target 3 minutes, review/stop by 5; do not retry failed pushes automatically. Retain command outputs, exit codes and actual timing externally under the project evidence directory. Never record secrets.

## Execute
In the preflight-verified repository, use the exact target and tag name:

```sh
target=590f34362e1714c8fc4c6d3914689ab5237ec5ae
tag=v0.4.0
git rev-parse --verify "refs/remotes/origin/main^{commit}"
git rev-parse --verify "$target^{tree}"
git show "$target:pyproject.toml"
git ls-remote --exit-code origin "refs/tags/$tag" "refs/tags/$tag^{}"
git show-ref --verify --quiet "refs/tags/$tag"
```

The first three checks must confirm target, tree and version above. Remote absence requires ls-remote exit 2, not a transport/auth failure; local absence requires show-ref exit 1. If either tag exists, do not overwrite/delete/recreate; report observed tag object and peeled target (where available) and return for review. Recheck remote main and live develop head immediately before tagging. If all preconditions hold, run exactly:

```sh
git tag -a "$tag" "$target" -m "RPC-EQS v0.4.0: numerical reliability"
git cat-file -t "refs/tags/$tag"
git rev-parse "refs/tags/$tag"
git rev-parse "refs/tags/$tag^{commit}"
git push origin "refs/tags/$tag:refs/tags/$tag"
git ls-remote --exit-code origin "refs/tags/$tag" "refs/tags/$tag^{}"
```

Before push require type tag and exact peeled local target; after push require remote tag-object SHA equal to local annotated tag object and remote peeled SHA equal to target. No force, no --tags, no branch push as part of tagging. If push fails, preserve local tag; report exact status (including remote verification if possible), never delete or silently retry. No GitHub Release object or new approval required for this already authorized tag.

## Acceptance and publication
Record exact target/tree/version, annotation/object SHA, peeled remote target, pre/post remote branch SHAs, commands/exits, actual timing, workspace preservation, raw evidence path/hash and any failure. No tests needed because exact main CI is accepted. Publish RPC-156-execution.md, one timestamped interaction record and live handover #67 (EXECUTED if exact annotation verified, otherwise PARTIAL/BLOCKED as appropriate) in one expected-parent nonforced docs-only commit on develop, using common checker and verifying remote publication. Preserve the tag if report publication fails; never rerun tagging to recover a report. Return ownership to CHATGPT for independent tag verification and history-preserving branch reconciliation. Do not start v0.5.0 or perform reconciliation yourself.
