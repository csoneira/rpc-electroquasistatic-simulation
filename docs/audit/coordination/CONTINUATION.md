# RPC-066 | 2026-12-10

Status: READY. Owner: local Codex. Branch audit/scientific-transparency, PR #35. Baseline main 3b7fdd6.

- RPC-065 accepted: 160 focused/533 full passed, 4 known warnings, exact PR job independently verified. Evidence 74b198b46784ffe33163e5eb3c4667a02dc46de9.
- Public applied/nominal reference flux and ordinary deposition_current_A contract; migrate shared consumers and fixtures. Terminal recorder no longer selects private 3D deposition methods; backend retains the existing optimized calculation. Split precision path and 2D transport unchanged. No physics/config/data changes.
- [RPC-066 report and bounded commands](../reports/RPC-066.md). Compile, focused then conditional full suite, one shell with explicit env and raw logs. Expect 538 full/4 known warnings; new digest. Record RPC-066-execution.md and mark EXECUTED or BLOCKED; return ownership. No repairs, retries or merge.
- Next ChatGPT: review evidence, then residual Jacobian contract.
