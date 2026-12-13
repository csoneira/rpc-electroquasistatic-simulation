# RPC-095 | Housekeeping inventory accepted; cleanup authorization pending

2026-12-13 UTC. Reviewed [local inventory](RPC-095-inventory.md) at main `9ee58d2209a58c83c5ee4463244bed84d4fb1279`; exact evidence CI 49101148014 passed. Three changed paths from preceding main 0bf72b0 are documentation only. The production reliability audit remains CLOSED.

## Findings and proposed decisions

Independent remote search (both pages) confirms exactly three branches, no open PRs. Both old fix tips are ancestors of main, zero unique commits: fix/rpc-084-execution-contracts at 1de4e1a457a7c7b380fe77bb60f914abadb8a76a (main ahead 53); fix/rpc-087-execution-identity at 014b106a5c0f79c443d2aece394561478c44c0bb (main ahead 30). Proposed deletion of these two exact remote branch refs only, subject to explicit user authorization and fresh ref/ancestry checks. Local branch main only; no local-only commits. The sole designated detached audit worktree remains at accepted merge ac19c10c, no redundant worktree. Two stashes contain retained local work; preserve both and five tags.

Codex reports clean tracked/untracked principal and audit worktree, no obsolete RPC directories in the inspected top level of ~/REPOSITORIES, bounded symlink-safe inventory with no unreadable paths. Local filesystem evidence reviewed from the report, not directly accessed by ChatGPT.

| Local category | Logical bytes | Recommendation |
| --- | ---: | --- |
| Principal venv | 376005346 | Preserve |
| Results | 13894270 | Preserve |
| GUI previews/figures | 10615872 | Review value and dependencies before removal |
| Principal caches | 3563257 | Delete exact inventory allowlist only |
| Article build, egg-info, test support | 1083284 | Review; no blanket removal |
| Audit caches | 1818742 | Delete exact inventory allowlist only |
| External audit evidence | 230562111 | Preserve in place; add index and assess proven redundant material |

The 63 exact cache paths (5,381,999 logical bytes) are suitable for controlled removal after authorization, provided revalidation confirms only disposable bytecode/pytest data, no tracked content or symlink traversal. Reclaimable allocated disk bytes may differ. Caches regenerate during normal use. No broad git clean, reset, prune, gc or wildcard deletion. Branch references carry no unique commits but remain until authorization. No removal or moves occurred.

External evidence includes 51 previous checkpoint directories plus inventory, only 19 with top-level checksum manifests. Lack of a manifest is not evidence of disposability. RPC-053 production evidence is unique; RPC-092 build-source/wheel-extract and RPC-086 package-probe and repeated snapshot files are possible duplication candidates, not proven safe deletions. The modest evidence volume does not justify risking reproducibility. Recommend an evidence index (checkpoint, report, ref, manifest, role, retained path) without relocation; separately inspect generated GUI/article/egg-info/test-support outputs and exact source-copy dependencies before proposing further cleanup. Keep unique data, original evidence paths, manifests, environments, stashes, tags and production results intact. An accepted inventory is not proof of total filesystem tidiness.

## Authorization boundary

Seek explicit approval for removal of the two named merged remote branches and 63 cache-only paths from the inventory. On approval, issue a bounded administrative execution packet to Codex (local filesystem access required), freshly verify refs and paths, use exact expected branch tips and exact cache allowlist, record before/after counts and actual logical/allocated size, verify no tracked changes or loss of retained content, publish evidence. Further ambiguous-output review/index may be read-only; any additional deletion or evidence relocation requires its own approved allowlist. No source changes, tests, simulations, release or production data edits. No cleanup execution packet active until approval.
