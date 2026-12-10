# RPC-060 | 2026-12-10

Status: READY. Owner: local Codex. Branch audit/scientific-transparency, PR #35. Baseline main 3b7fdd6.

- RPC-059 accepted: 102 focused and 504 full local tests passed; exact PR job independently verified. Evidence 45b5fc6514cddb89f41f58ae3e354120b2ef0424.
- Split diagnostic defect: emitted Newton counter was ignored by timing/analysis; actual linear and current certificates were discarded. Existing split result now exposes recorded work and measured residuals; driver sums counters/maxes certificates. Legacy analyzer counters handled without inventing unknown split Krylov/fallback counts. No solver or physics changes.
- [RPC-060 report and bounded commands](../reports/RPC-060.md). Run focused tests and conditional full suite in isolated worktree. Record RPC-060-execution.md and mark EXECUTED or BLOCKED; return ownership. No repairs, retries, production config/data edits or merge.
- Next ChatGPT: review evidence, then map ordinary backend diagnostic contracts. Failed work and ordinary residual semantics remain open.
