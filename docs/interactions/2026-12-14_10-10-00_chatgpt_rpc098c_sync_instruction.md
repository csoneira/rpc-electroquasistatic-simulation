# RPC-098C | Local and remote synchronization instruction

- UTC reference: 2026-12-14 10:10 (user-local time supplied at prompt, minute precision).
- Agent: ChatGPT.
- User prompt: requests exact instruction to tell Codex so local and remote are identical.

Verified remote main d314290393a816d479fc811fd62b103f0013dd48, RPC-098C handover still READY and execution report not yet published (404). Reconciliation and obsolete branch deletion were already independently confirmed in the preceding exchange. PR #39 remains open, unmerged, at 4d719acca885477f4f3942a48f608b88928475cf; root reorganization is not part of main. Instruct Codex to finish only existing RPC-098C evidence and handover, fetch without pruning, compare local main and origin/main, use clean fast-forward only when behind; if ahead only with the intended verified report/interaction/handover commits, publish by normal push. Do not repeat reconciliation or deletion, merge PR #39, rebase, reset, force-push, clean ignored outputs, remove refs, or run tests. Verify identical main commit IDs, zero divergence, and clean tracked/untracked status after publication. Preserve stashes, tags, worktrees, ignored outputs. Remote unchanged by ChatGPT while Codex owns handover. Local state cannot be directly verified. Record deferred until safe publication.
