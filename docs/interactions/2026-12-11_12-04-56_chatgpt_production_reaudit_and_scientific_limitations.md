# Production reliability re-audit and scientific limitations register

- UTC record preparation reference: 2026-12-11 12:04:56 (observed current clock during review, not prompt receipt time).
- Agent: ChatGPT.
- Checkpoint: RPC-086.

## User prompt summary

User requested a further very complete search for inconsistencies, emphasizing that this is production software, and asked for scientific limitations in a proper, easy-to-find Markdown document in docs so that future research can address them systematically.

## Answer summary

Reopened targeted production reliability investigation on actual integrated source at `62597cdb9077bc7b674c827ba0bf9c24ae30ea2e` (latest CI 48778355626 passed; PR #36 merged). Reviewed proposal/configuration contracts, execution/region matching, point persistence and checkpoint restore, analysis loaders and provenance, packaging/resources, CI and external data loading. Identified 16 source-supported findings or specific verification candidates, especially wrong-run point reuse despite checksum integrity, actual/declared numerical identity divergence, analysis membership, mesh compatibility, interrupted replacement and filesystem safety. Other risks include derived provenance, strict parsing, exact revision versus docs commits, wheel support/CI coverage, eager campaign memory, between-point digest drift, manual workflow scope, writer ownership and external CSV semantics. These are not claimed runtime failures until independently reproduced; prior scoped acceptance remains historical evidence.

Created `docs/SCIENTIFIC_LIMITATIONS.md`, SL-01–14 with evidence, scope, suggested priority and proposed closure gates; linked from root README, docs index, READINESS, agent protocol and onboarding. Published bounded RPC-086 diagnostic packet, production acceptance matrix and READY handover for Codex. No implementation or scientific configuration changes, no production simulations; corrections only after evidence on separate branch. User can tell Codex only `continue`.

## Limitations and next action

GitHub inspection is not execution in local scientific environment. Codex must reproduce actual failure modes with tiny disposable stores, distinguish unsupported features/policy decisions from confirmed bugs, verify unchanged 545-plan snapshot and full suite, and report exact evidence. No claim of exhaustive defect absence or expanded scientific certification. No release publication or merge authorized.
