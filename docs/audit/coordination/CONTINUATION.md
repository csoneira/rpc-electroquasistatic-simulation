# RPC-059 | 2026-12-10

Status: READY. Owner: local Codex. Branch audit/scientific-transparency, PR #35. Baseline main 3b7fdd6.

- RPC-058 verified: local 492 passed/4 warnings; exact PR job independently checked. Evidence commit 420feba5be44254d92f067bcde978a37f627268a.
- Fixed experiment config contract: shallow mutable cfg could diverge from assembled operators and persisted manifest. Capture declared point and actual model config signatures; reject changes after construction (except active adaptive-time block before execution), across execution and before persistence. No physics or raw schema change; source digest changes intentionally.
- [RPC-059 report and bounded commands](../reports/RPC-059.md). Execute focused tests then conditional full suite in isolated worktree; record actual evidence in RPC-059-execution.md, mark EXECUTED or BLOCKED, return to ChatGPT. No local source repairs, retries, production config/data changes, or merge.
- Next: review results, map backend and diagnostic contracts; inheritance of omitted _variables is used by existing proposals, preserve it.
