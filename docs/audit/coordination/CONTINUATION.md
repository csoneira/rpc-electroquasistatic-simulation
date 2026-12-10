# RPC-064 | 2026-12-10

Status: READY. Owner: local Codex. Branch audit/scientific-transparency, PR #35. Baseline main 3b7fdd6.

- RPC-062/063 accepted: 138 focused/523 full passed, 4 known warnings; unchanged digest, exact PR job independently verified. Evidence bcc72f59a705bd1f728fb038bc51f38dc87c8ef2.
- Declared existing shared spatial operators/geometry/units and deposition methods in EQSSpatialModel. Public 3D deposition_geometry replaces consumer private-field fallback; detached construction_diagnostics replaces external _build_timing access. No geometry, physics, numerical policy or config/data changes.
- [RPC-064 report and bounded commands](../reports/RPC-064.md). Compile, focused then conditional full suite, one shell with explicit env and raw logs. Expect 527 full/4 known warnings; new digest. Record RPC-064-execution.md and mark EXECUTED or BLOCKED; return ownership. No repairs, retries or merge.
- Next ChatGPT: review evidence, then nominal boundary/flux/deposition/Jacobian contracts.
