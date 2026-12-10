# Production readiness and release decision

**2026-12-10: restricted pre-production scope approved and integrated into main.** PR #34 merged with explicit user authorization at `ee974b654b795fcda48e370164dec804eb762443`; reviewed evidence commit `d50d884c46a4424a7b8f74c09d886f2c9c3d3b52`. No release publication authorized. This ledger supersedes earlier open-gate decisions. The full previous ledger/protocol are preserved at that commit; individual audit reports retain methods, commands, limitations and artifact checksums.

## Verification gates

| Gate | Disposition | Evidence and scope |
| --- | --- | --- |
| R0 Proposal coherence | Complete | All 29 proposals, 545 fixed experiments (337 2D/208 3D) resolve. Families and matched controls reviewed; preserve IDs and configs, no unproved equivalence for legacy 3D width distinction. [RPC-042](../audit/reports/RPC-042.md), [RPC-043](../audit/reports/RPC-043.md), [RPC-052](../audit/reports/RPC-052.md). |
| R1 Finite-feed shutdown | Known failure | First smooth HV decrement and six following steps passed; second impulse failed strict charge certificate (3.073757e-29 C vs 1.251526e-29 C). No relaxed tolerance, further ramp sweep or default adoption. [RPC-046](../audit/reports/RPC-046.md). |
| R2 Native finite-feed cycle | Deferred, accepted scope restriction | Native ordinary onset failed; complete abrupt/progressive split switching not certified. Seeded constant-HV irradiation, plateau and flux-off recovery verified only for documented 2D cases. [RPC-036](../audit/reports/RPC-036.md), [RPC-037](../audit/reports/RPC-037.md), [RPC-040](../audit/reports/RPC-040.md), [RPC-041](../audit/reports/RPC-041.md). |
| R3 Temporal sensitivity | Verified, bounded | 100–101 s seeded active interval, dt cap .016 s versus observed .064 s, mean voltage/current differences .008755%/.11165%; no formal convergence order or pointwise comparison. [RPC-050](../audit/reports/RPC-050.md). |
| R4 Passive 3D | Verified, bounded | Native middle_3d central line segment: 1650 nodes, 10 s, 377 accepted/0 rejected; common analysis, primitive checks, symmetry and recorded linear certificates passed. Initial charge indicator uncertified; +8.461% raster volume, one upper-clearance cell, no peak convergence, active or line-end validation. [RPC-051](../audit/reports/RPC-051.md), [RPC-052](../audit/reports/RPC-052.md). |
| R5 Split analysis safety | Verified, targeted | Authoritative final pair for electrical analysis; refuse or omit unsupported rounded historical diagnostics, invalidate stale products. Internal consumers reviewed; external/optional paths not exhaustive. [RPC-047](../audit/reports/RPC-047.md)–[RPC-049](../audit/reports/RPC-049.md). |
| R6 Architecture | Complete, scoped | WORLD/DOMAIN, mesh, operators, deposition, solver/time driver, storage/analysis boundaries reviewed. Common-only public analysis verified; no further speculative source movements justified. [RPC-052](../audit/reports/RPC-052.md). |
| R7 Production workflow | Verified | Clean CI install Python 3.11, full regression suite; current-digest native two-point direct-electrode campaign, normal common and configured specific analysis, provenance and raw checksums passed. [RPC-053](../audit/reports/RPC-053.md). |

## Current direct-electrode reference

Simulation input digest `0185b187428cfd2cbb613b09abcac4905de626b256134dd6dc34d2817bb77b74`. RPC-053 used the unchanged direct-electrode proposal, ordinary representation, glass resistivity 6.25e10 ohm cm, 2 mm gas/glass, 400 progressive events per point, fixed 11000 s stop. Both completed 2010 accepted/0 rejected steps and 2411 history states; all nine snapshots, actual applied events, prescribed voltages, primitive arrays and checksums verified. Both analysis paths passed without provenance override. At 999 s:

| Observable | ABS=10 calibration | ABS=2.2 held-out |
| --- | ---: | ---: |
| Active-area mean gas voltage (V) | 9795.5273365 | 10051.9670792 |
| Active-area mean deposition current (nA/cm²) | 3.237851117 | 12.083319002 |
| Historical simulation relative voltage difference | 5.0e-11 | 1.9e-11 |
| Historical simulation relative current difference | 3.6e-8 | 1.8e-10 |
| Free stationary residual (A) | 2.79e-16 | 2.28e-16 |
| Analyzer footprint mean residual to measured curve (V) | +0.565 | +15.368 |

Both predefined numerical reproducibility gates (0.1% voltage, 1% current) passed by large margins. The anchor is a calibration, not independent validation. Held-out current is 4.205% below digitized measurement; the 0.25 mm anchor extended to 2 mm is a modeling assumption. Footprint, active-area and center statistics are distinct. The finite-time 999 s snapshot is 889 s after full flux; not an equilibrium certificate. Linear residuals were not populated in the timing log. Switching is a phenomenological assumed staircase, not a measured supply response. No finite-feed equivalence or global default claim. No closure tuning.

Current evidence CI 48375469613/48375479621 succeeded; PR job 148558898290: 492 passed, 4 warnings in 52.28 s. Previous source CI 48369787252: 492 passed, 4 warnings in 32.66 s. Tests verify software/numerics, not experimental validity. Historical raw RPC-028 files were lost from /tmp; current RPC-053 artifacts are durable at `/home/csoneira/rpc-eqs-audit-artifacts/rpc053-26b3d36-20261209/` (local retention, not external backup). See report for actual SHA-256 values.

## Approved release scope and restrictions

Verified reference workflows: direct-electrode 2D full switching and measurement comparison, bounded passive 2D microgap mesh/domain studies ([RPC-026](../audit/reports/RPC-026.md), [RPC-029](../audit/reports/RPC-029.md), [RPC-030](../audit/reports/RPC-030.md), [RPC-032](../audit/reports/RPC-032.md), [RPC-033](../audit/reports/RPC-033.md)), one passive 3D central segment, identified precision-safe analysis and segmented seeded active 2D diagnostics. This is representative verification, not certification of every proposal.

Experimental/unsupported for reliable full-cycle production: native finite-feed startup/shutdown (ordinary or split), active 3D, split quantitative histories without authoritative pairs, all claims of continuum peak/line-end convergence or general closure calibration. Preserve research configurations. Carboni and miniTRASGO LUT gap clamping and both Abbrescia anchor-extension assumptions remain documented in [PROPOSALS](PROPOSALS.md). No smooth-HV default beyond verified existing direct-electrode protocol. Deferred: broad parameter sweeps, new calibrations, new solvers, electromechanics and speculative optimization. See [ARCHITECTURE](ARCHITECTURE.md) and [scientific reference book](../library/00_BOOK_GUIDE.md).

Cumulative review at RPC-052: 128 changed files at ed20f62 (+10734/-463), no legacy or tracked data changes; only separately authorized direct-electrode proposal and two setup files added. Since then only evidence and release documentation. Existing production configurations preserved. RPC-054 only shortens handover and clarifies scope; no simulation digest change.

**Decision (RPC-055):** user selected Option A on 2026-12-09, accepting the restricted scope above. The scoped audit is complete; no further simulations or solver changes are authorized. R1/R2 remain known limitations, not passed gates, and complete finite-feed production would require a separately scoped investigation. RPC-054 documentation CI push 48377767029 and PR 48377780978 passed; job 148567127329: 2026-12-09T18:47:34.7139620Z 492 passed, 4 warnings in 53.83s. User explicitly authorized merge; PR #34 was merged into main at `ee974b654b795fcda48e370164dec804eb762443`. The resulting tree matched approved audit head `1009376cb450ca89e0f2f678721c17891ea4d9eb` exactly. Post-merge CI 48405875252 passed (job 148667858743: 492 passed, 4 expected closure-domain warnings, 39.15 s). RPC-056 updates status documentation only; the validated simulation inputs, implementation and tests are unchanged. No further numerical work pending. Release publication remains separately unauthorized.

RPC-057 (2026-12-10): organized audit documentation, archived former `legacy/PAST_ARTIFACTS/` working-tree payloads at the unchanged `v0.1.0-preproduction` tag, and updated current links. See [audit index](../audit/README.md) and [historical artifact retrieval](../audit/archive/historical_artifacts.md). No changes to scientific inputs, simulation/analysis code, regression tests or measurements; verified scope unchanged.
