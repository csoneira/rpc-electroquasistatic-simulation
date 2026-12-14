# RPC-102 — Remote handover workflow clarification

- Record timestamp: 2026-12-14T10:58:45.681Z UTC (record time, not exact prompt time).
- Agent: ChatGPT. Checkpoint: RPC-102.

## Prompt

User corrected the preceding advice: they should only say `continue` after Codex pushes its response and updated CONTINUATION.md to the remote. They should not have to paste Codex output into ChatGPT.

## Answer and decision

Confirmed the established sequential collaboration protocol. On `continue`, ChatGPT will retrieve the latest authoritative remote AGENTS.md and CONTINUATION.md, follow linked evidence, verify the candidate, PR and CI, independently review the work and act only within the returned ownership and authorization. If Codex has not returned ownership, report the actual state without concurrent candidate edits. User need not relay reports manually. Verified origin/main at `c32dcfc6e6ee33a0834e9a7cd738fd07374e79c1`: RPC-102 remains assigned to local Codex; no execution evidence yet returned. Corrected candidate CI was verified successful in the preceding exchange. This documentation-only archive does not alter the execution packet, ownership, solver, configurations or results.
