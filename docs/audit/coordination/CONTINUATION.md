# RPC-067 | 2026-12-10

Status: READY. Owner: local Codex. Branch audit/scientific-transparency, PR #35. Baseline main 3b7fdd6.

- RPC-066 accepted: 196 focused/538 full passed, 4 known warnings, exact PR job independently verified. Evidence 1a01585bcf10a951325e69aed03c6d19760933b1.
- Replace private _source_jac with public deposition_residual_jacobian(deposition), requiring evaluated source, documenting sign/units/free-node ordering. Shared stationary/split/2D Newton callers migrated. Preserve nonlocal 2D and optimized ordinary 3D paths, nonsmooth conventions and split precision; no physics/config/data changes.
- [RPC-067 report and bounded commands](../reports/RPC-067.md). Compile, focused then conditional full suite, one shell with explicit env and raw logs. Expect 544 full/4 known warnings; new digest. Record RPC-067-execution.md and mark EXECUTED or BLOCKED; return ownership. No repairs, retries or merge.
- Next ChatGPT: review evidence, then configuration validation/effective numerical defaults.
