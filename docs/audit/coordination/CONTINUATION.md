# RPC-063 | 2026-12-10

Status: READY. Owner: local Codex. Branch audit/scientific-transparency, PR #35. Baseline main 3b7fdd6.

- RPC-062 verification failed: 136 focused passed/2 failed; CI 521 passed/2 failed/4 warnings. Independent PR job 149021100175 confirms undefined report in extreme weak-edge split test (2D/3D). Codex stopped correctly; evidence 784a34eed4b42aeb7b2792d4486077d9567f749a.
- ChatGPT repaired only the test migration: capture split operation report, extract state, retain all existing numerical/diagnostic assertions. No source/config/data changes; simulation digest must be unchanged.
- [RPC-063 report and bounded commands](../reports/RPC-063.md). Execute compile, focused then conditional full suite with explicit env and raw logs, new isolated worktree. Expect 138 focused, 523 full/4 known warnings. Record RPC-063-execution.md and mark EXECUTED or BLOCKED; return ownership. No repairs, retries or merge.
- Next ChatGPT: accept RPC-062/063 only after evidence passes, then resume backend contract review.
