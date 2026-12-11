# RPC-084 | Scoped correction acceptance

Date: 2026-12-11. ChatGPT independently reviewed the remote [RPC-083 evidence](RPC-083-execution.md), [RPC-084 packet](RPC-084.md), [RPC-084 execution report](RPC-084-execution.md), exact candidate `1de4e1a457a7c7b380fe77bb60f914abadb8a76a` and draft [PR #36](https://github.com/csoneira/rpc-electroquasistatic-simulation/pull/36). Main evidence head at review `1697f3d49840e0048c233691b62d0bb634288aba`; candidate branch unchanged. Candidate changes nine paths (246 insertions, 13 deletions); no configuration, data, solver algorithm or existing test deletion. Main advanced three documentation-only commits from common base b4da524; the changed paths on main and candidate are disjoint. No merge performed. Raw PR API reported mergeable true/clean, draft; normalized PR metadata reported false, so recheck current PR state on any later integration.

## Acceptance matrix

| Gate | Evidence | Disposition |
| --- | --- | --- |
| A Recording fidelity | Real tiny and two-point mixed recording runs: inherited and explicit effective policies persisted; matching resume accepted, changed policy refused before mutation. | PASS |
| B Initialization fidelity | Completed seeded region, missing seeded point, surviving point seed marker: refusal before executor invocation; unchanged run files and 12,837-byte timing log. | PASS for explicit unsupported seeded resume policy |
| C Failure safety/entrypoint consistency | Missing root, orphan payload, incompatible policy, ambiguous CLI and Makefile targets refused; valid missing-point and wall-clock continuation preserved. | PASS |
| D Stop validation | Strict positive integer consecutive counts, unknown mode keys rejected. | PASS |
| E Serialization symmetry | HV-only, flux-only and combined operations plus equilibrium criteria round-trip; no-op event refused. | PASS |
| F Scientific preservation | 29 proposals/545 points (337 2D/208 3D), exact 2,998,205-byte snapshot SHA-256 542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7; 12 representative completed trajectories, 572 arrays and shared metadata exactly equal. | PASS within bounded tested scope |

Local focused suite 42 passed in 8.80 s; full 630 passed/4 known warnings in 113.41 s. Remote candidate push CI 48772174746 and PR CI 48772271261 passed; independently retrieved actual PR job 149939164626 log: 630 passed, 4 warnings in 46.51 s. Main evidence CI 48774756686 and latest main CI 48775040474 passed. Candidate source digest 5a4b6c91588bc1365a3b94d15f9a1e10bd321736c6eca2fa3bcdc8460203522e; prior implementation digest 3f15854dffafd679b963c76f264ef877344cd9a5597ad846fe90a7b56ad89719. Existing outputs retain original producing provenance; do not relabel or bypass exact revision/digest matching.

Codex reports local artifacts and verified checksums at /home/csoneira/rpc-eqs-audit-artifacts/rpc084-1de4e1a457a7c7b380fe77bb60f914abadb8a76a/. ChatGPT cannot directly read that local directory; acceptance relies on the execution report plus independent remote source and CI review. Execution report wording “each had 45 accepted supersteps and 46 total attempts” is ambiguous: these figures match the aggregate per capture in the previous RPC-078 12-case evidence (not each trajectory). Do not interpret as per-case counts; underlying per-case completion/comparison JSON remains locally retained. No numerical discrepancy is reported; the exact comparison gate passed. No source changes are justified by the wording issue.

## Closing disposition and remaining scope

All five RPC-083 confirmed defects are addressed and independently verified on the candidate. Accept scoped correction campaign; no further general refactoring or repeated bug hunt. This is not a proof of absence of defects, nor new experimental validation. Native finite-feed full-cycle and active 3D remain experimental; quantitative rounded split histories, peak/continuum convergence and closure extrapolation limitations remain as stated in READINESS. Seed-aware continuation is explicitly unsupported; ordinary compatible continuation remains supported. Standalone wheel analysis and publication/version policy not established; no release authorized.

Await explicit user authorization before integrating PR #36. On integration recheck exact candidate, current main and PR status, preserve all accepted source/test/config/data contents, verify merge tree and post-merge CI, then update release documentation and close/synchronize only authorized temporary development resources. No automatic merge, force, branch deletion or release publication. No Codex READY packet while awaiting decision.
