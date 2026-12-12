# RPC-090 CI failure triage and checkpoint interface follow-up

- UTC record preparation time: 2026-12-12 06:35:16 (observed clock, not prompt receipt).
- Agent: ChatGPT.
- User prompt: "continue".

Reviewed RPC-090 Codex execution evidence at main `510b8232e8a12642a2ceccfa057303dc5e81f74b`: 53 focused tests passed in 22.94 s, but both candidate CI runs failed. Independently inspected PR job 150157961564: 3 failed, 654 passed, 4 warnings in 44.70 s. All three failing tests constructed in-memory checkpoint dictionaries without mandatory original mesh coordinates. Previous correction omitted these consumers; P04 not yet accepted. Updated existing fixtures using producing model axis copies and documented direct API requirement; no assertions, geometric validation or solver changes. New candidate `4506e03ebf2d658f502eb7e750c4b476e5f2d397` on same draft PR #37. New CI pending at preparation. Published RPC-090A bounded follow-up, single focused command 120 s timeout, 300 s aggregate active budget, no full local suite or polling. No new unrelated correction until P04 passes. Existing persisted checkpoint format unchanged; direct API callers must provide mesh_nodes. Local evidence reviewed via report, not directly accessed. No production config/data changes or merge. User can tell Codex continue.
