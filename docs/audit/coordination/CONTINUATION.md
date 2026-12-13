# RPC-096 | 2026-12-13

Status: READY (authorized housekeeping). Owner: local Codex. User explicitly authorized deleting the two merged remote fix branches and 63 exact cache paths in [RPC-095 inventory](../reports/RPC-095-inventory.md). Main `a053af473f95d6de2655b7e98e445b1d23d373f4` CI 49101653478 passed; remote tips rechecked ancestors (zero unique commits); no open PRs. Production reliability audit remains CLOSED.

- [RPC-096 exact cleanup packet](../reports/RPC-096.md): 300 s ceiling; verify refs/ancestry and exact cache-only paths, conditional deletion of two refs and removal of allowlisted cache directories ONLY, before/after evidence. No broad clean/reset/prune/gc, source changes, tests or simulations. Preserve venv, results, stashes, tags, GUI/build/support files, both worktrees and external evidence.
- Publish RPC-096-execution.md, own interaction and EXECUTED/PARTIAL/BLOCKED handover; docs-only main FF, verify remote, return CHATGPT. No other deletion or relocation authorized.
