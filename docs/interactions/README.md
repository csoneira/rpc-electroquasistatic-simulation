# Interaction archive

Chronological, append-only summaries of every user-visible prompt-and-answer exchange about this repository, beginning with the explicit user instruction on 2026-12-11. Includes both ChatGPT and local Codex, including one-word continuation prompts, decisions, blocked requests, and no-op responses. Earlier conversations are not automatically backfilled.

## Filename and time convention

`YYYY-MM-DD_HH-MM-SS_<agent>_<topic>.md`

Use UTC, preferably the known prompt timestamp; otherwise use the record timestamp and say so. Use lowercase descriptive slugs and agent name (`chatgpt` or `codex`). If necessary append a unique numeric suffix rather than overwrite any existing record. One file per exchange, with both prompt and answer summaries. Do not combine several interactions into one record.

## Minimum record structure

- Timestamp (UTC and meaning), agent, checkpoint or subject.
- User prompt summary, including explicit authorizations and constraints.
- Answer summary: conclusions, actions actually taken, relevant source or artifact links, exact commit/PR/CI identifiers when available.
- Limitations, unresolved issues, and next ownership or action.

Do not record private reasoning, credentials, unrelated personal data, or undisclosed content. Distinguish reported evidence from independently verified results; do not invent missing timestamps or claims. Archive commits are documentation only, subject to sequential ownership and fast-forward safeguards in [AGENTS.md](../audit/coordination/AGENTS.md). If publication is blocked, report that explicitly and retain each unsaved record individually for a later safe publication. These files are historical context, not active instructions. The authoritative execution packet is [CONTINUATION.md](../audit/coordination/CONTINUATION.md).
