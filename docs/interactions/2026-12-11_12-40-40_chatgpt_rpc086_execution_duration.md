# RPC-086 execution duration and future checkpoint sizing

- UTC record preparation time: 2026-12-11 12:40:40 (current clock, not prompt receipt time).
- Agent: ChatGPT.
- Checkpoint: RPC-086 (Codex executing according to user).

## User prompt summary

User reported that Codex had been running for 28 minutes and expressed frustration at the duration.

## Answer summary

Acknowledged that the 16-target diagnostic packet was too broad for efficient sequential collaboration. Recommended smaller future packets (1–3 related issues), focused regressions after individual corrections, full suites at integration milestones, numerical equivalence only when relevant, and explicit bounded execution with partial evidence retained. Do not interrupt a progressing process merely because of elapsed time; if stalled, ask Codex to preserve evidence and return a bounded partial report rather than retrying or extending the investigation indefinitely. Actual local progress and cause of delay not independently observable.

## Limitations and next action

No repository modification while Codex owns the active checkpoint. This separate record is retained locally for publication at the next safe handover, together with the preceding colleague-question record. Future packet sizing is a proposed operational change; no scientific gates or tolerances relaxed.
