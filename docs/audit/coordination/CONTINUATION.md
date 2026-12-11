# RPC-078 | 2026-12-11

Status: READY. Owner: local Codex. Branch audit/scientific-transparency, PR #35. Main 3b7fdd6.

- RPC-077 main catalog byte-identical (29/545), compile and CI passed (609/4), first baseline capture stopped at combined completion/exact-endpoint gate; actual status/endpoint unavailable. Evidence 40ad1221f91010f6c5f55a93df985a73323b101a.
- Source arithmetic reproduces one-ULP endpoint shortfall (5.42e-20 s), plausible cause only. Correct harness sanity gate to existing 1e-12 s loop resolution, require completed/fixed_time_reached, persist actual completion and events before assertion. Cross-version exact equality unchanged.
- [RPC-078 recovery](../reports/RPC-078.md): one authorized execution, reuse verified main snapshot and sole reusable detached worktree, same 12 cases at both SHAs, no source/config/data changes, no extra checkout, repairs, retries or merge. Preserve prior evidence; record RPC-078-execution.md and mark EXECUTED/BLOCKED, return ownership.
- Next ChatGPT: review equivalence evidence, then final acceptance disposition.
