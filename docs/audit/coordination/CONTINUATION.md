# RPC-070 | 2026-12-10

Status: READY. Owner: local Codex. Branch audit/scientific-transparency, PR #35. Baseline main 3b7fdd6.

- RPC-069 not accepted: compile passed; 53 focused passed/15 failed; exact PR job 149103219899 verified 521 passed/35 failed/4 warnings. Codex stopped correctly. Evidence ebdd7ec1fa064cae5a5d0fc3be68a7309757c1d7.
- Fix two stale 2D diagnostic references to removed linear_method/linear_preconditioner locals; use resolved linear_controls. Preserve original requested-policy semantics and numerical execution. Two new direct/GMRES success/failure report tests.
- [RPC-070 report and bounded commands](../reports/RPC-070.md). Compile, expanded focused (300 s cap), then conditional full suite; explicit env/raw logs. Expect 558 full/4 known warnings; new digest. Record RPC-070-execution.md and mark EXECUTED or BLOCKED; return ownership. No repairs, retries or merge.
- Next ChatGPT: review evidence, jointly accept RPC-069/070 if verified, then capacitance policy.
