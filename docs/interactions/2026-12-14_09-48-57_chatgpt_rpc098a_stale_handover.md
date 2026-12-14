# RPC-098A | Stale handover correction

- UTC record preparation time: 2026-12-14 09:48:57 (observed clock).
- Agent: ChatGPT.
- User prompt: provides Codex reports repeating the blocked RPC-098 synchronization assessment despite explicit authorization of RPC-098A.

Verified remote main e9574bd23c5f8c6b3f082b7800015b1158307606, READY handover and actual RPC-098A execution packet. CI 49257941117 in progress at inspection. Codex appears to be consulting stale local instructions. Provide a precise restart prompt requiring fresh non-pruning fetch, then git show origin/main:docs/audit/coordination/CONTINUATION.md and git show origin/main:docs/audit/reports/RPC-098A.md before any local synchronization. Authorized exact reconciliation and branch deletion remain unchanged; parent-relative diff, not divergent snapshot diff, controls the gate. No source changes, merge, deletion or new authorization performed. Preserve this interaction separately because advancing remote main would invalidate the exact READY packet precondition while Codex owns execution. Publish at next safe handover.
