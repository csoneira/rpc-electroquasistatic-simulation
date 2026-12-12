# RPC-090A | 2026-12-12

Status: READY. Owner: local Codex. RPC-090 focused 53 passed/22.94 s, but full PR CI job 150157961564: 3 failed, 654 passed/4 warnings. All three are existing in-memory restart tests missing mandatory producing mesh coordinates. ChatGPT updated those fixtures (original model axes) and driver docstring without changing checks/assertions/solver. Same draft PR #37 now `4506e03ebf2d658f502eb7e750c4b476e5f2d397`. P04 acceptance pending.

- [RPC-090A focused packet](../reports/RPC-090A.md): ONLY minimal preflight and single focused pytest (120 s timeout), aggregate 300 s active budget. No full local suite, broad review, snapshot, equivalence, retry or CI polling. No source fixes by Codex; preserve partial evidence if budget exceeded.
- Record RPC-090A-execution.md, own interaction record and EXECUTED/BLOCKED/PARTIAL handover; docs-only fast-forward main, verify remote, return CHATGPT ownership. Other findings remain open. No merge, production runs, branch deletion or release.
