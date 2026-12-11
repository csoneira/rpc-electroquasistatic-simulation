# RPC-087 | 2026-12-11

Status: READY. Owner: local Codex. [RPC-086 evidence](../reports/RPC-086-execution.md) accepted as bounded diagnostics (630/4, 545 inputs identical); P01–P03 reproduced real wrong-result acceptance. User reports excessive 30-minute checkpoint. ChatGPT implemented exact execution identity on fix/rpc-087-execution-identity, candidate `f8a8ee04891c0f74840da2b62bc6f209ce4e16a7`, draft PR #37; no source changes on main.

- [RPC-087 focused packet](../reports/RPC-087.md): ONLY focused regressions and minimal preflight, aggregate 300 s local active budget, pytest timeout 120 s. No full local suite, broad audit, numerical equivalence, snapshot, retries or CI polling. Stop with partial evidence if budget exceeded; check CI once and return ownership. Prior P04–P16 dispositions remain open/tracked.
- Record RPC-087-execution.md, own interaction log and EXECUTED/BLOCKED/PARTIAL handover; docs-only main fast-forward, verify remote. No source fixes, new worktrees, production simulations, merge or release. CHATGPT reviews exact candidate CI after handover.
