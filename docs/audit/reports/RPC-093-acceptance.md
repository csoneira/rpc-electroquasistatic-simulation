# RPC-093 | Final scoped production reliability acceptance

Date: 2026-12-12 UTC. **ACCEPTED within the defined software and representative numerical scope; awaiting explicit merge authorization.** Draft PR #37, candidate `014b106a5c0f79c443d2aece394561478c44c0bb`, simulation-input digest `2b1d9e47c15e8079016f3971c08fcfcdd0f8c358f17c1b1389853ed1b48f9743`. Reviewed [RPC-093 execution](RPC-093-execution.md), [RPC-092 accepted integration gates](RPC-092-acceptance.md), and [RPC-091 dispositions](RPC-091-review.md). Evidence main `765a89e42a7f103686483e70c567f6f07231d8d6`, CI 49017880569 passed. Exact candidate push 49000283086 and PR 49000288459 succeeded; prior independent retrieval of PR jobs 150715127744 and 150715127971 confirms 695 passed/4 known warnings on Python 3.10 (69.55 s) and 3.11 (41.89 s). No source changes since RPC-092. Local evidence below is from Codex's retained, locally checksum-verified artifacts; ChatGPT cannot directly inspect those bytes.

## Integrated acceptance matrix

| Gate | Accepted evidence |
| --- | --- |
| Regression | 695 local passed/4 known ChargeClosureDomainWarning, exit 0, 138.43 s; both Python CI jobs 695/4. |
| Resolved configuration | Exact 29 plans/545 points (337 2D/208 3D), 2,998,205 bytes, SHA256 542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7, byte identical to retained RPC-084 baseline. |
| Numerical preservation | Pinned unchanged harness, exact baseline 62597cdb9077bc7b674c827ba0bf9c24ae30ea2e vs candidate, 12 completed representative trajectories, 572 arrays exactly equal, endpoint and selected shared physical metadata equal, zero mismatches. |
| Distribution | Offline wheel built/extracted with existing environment, 674958 bytes SHA256 89d8e836f2a110bbfbc0561d4b927ea8a439d3cea0f88d1aa5473c64bb2f6339. No package install or network. |
| Installed scientific-data access | Verified same wheel reused. Isolated checkout and wheel imports/config roots correct; both resolve 29 plans/545 points and load all ten supported datasets, 124 rows, exact ordered columns, NaN-aware values, metadata and CSV hashes. Absent MRPC_DATA_ROOT rejected. Both probes and comparison exit 0 (9.61 s, 6.43 s, 0.04 s). Two digitized_source declarations explicitly outside loader contract, not failed supported data. |
| P07 campaign cache | Scoped configured Abbrescia and Lippmann/Riegler paths reload measurements/reference data and regenerate outputs, no demonstrated persisted stale-cache reuse. Historical campaign artifacts do not have external-input identity certification; rerun analysis before relying on them as current. Optional standalone plotting/fitting not comprehensively audited. |

RPC-093 elapsed at evidence hashing 144.649 s within 300 s ceiling. New 15-file SHA256SUMS verified locally. Evidence directories: `/home/csoneira/rpc-eqs-audit-artifacts/rpc092-014b106a5c0f79c443d2aece394561478c44c0bb/` and `/home/csoneira/rpc-eqs-audit-artifacts/rpc093-014b106a5c0f79c443d2aece394561478c44c0bb/`. Reusable detached worktree retained clean, two stashes/five tags preserved per report. No repeated completed numerical gates.

## Final dispositions

| Finding | Disposition in tested scope |
| --- | --- |
| P01–P03 | Fixed: resolved execution identity, stopping/numerical/recording/schedule/digest/run membership and seed-source checks; legacy unbound stores historical, not newly certified. |
| P04 | Fixed tested mesh and persisted checkpoint/controller compatibility; no blanket proof of arbitrary standalone controller inputs. |
| P05 | Fixed tested point staging, rollback and single-backup recovery. Supported limitation: no whole-region transaction, concurrent reader snapshot guarantee, power-loss durability or distributed filesystem certification. Use separate run directories to preserve prior complete campaigns; inspect ambiguous backups. |
| P06 | Fixed tested managed paths/IDs; trusted filesystem, not hostile race-proof sandbox. |
| P07 | Fixed common derived-cache provenance; configured campaign regeneration verified by source trace, supported historical output provenance limitation as above. |
| P08 | Fixed tested strict supported input/stop entrypoints; not exhaustive legacy/store schema validation. |
| P09 | Not a defect: conservative exact producing revision restriction documented; no provenance bypass. |
| P10 | Fixed explicit data root; supported wheel layout verified using extraction in existing Python environment, no install/network claim. |
| P11 | Fixed verified Python 3.10/3.11 CI coverage; other platforms/dependency combinations unverified. |
| P12 | Fixed tested unnecessary temporal loads in common summary; final arrays eager, per-point derivation and campaign-scale peak memory not certified. |
| P13 | Fixed tested first/second-point digest drift rejection before inconsistent point publication/completed region. |
| P14 | Fixed misleading manual study names/scope; no expensive dispatch or new experimental validation. |
| P15 | Fixed tested advisory exclusion of cooperating Unix writers, not reader/distributed lock. |
| P16 | Fixed tested header/row-width/numeric/missing-value validation; all ten supported tracked datasets loaded and compared exactly. |

All defined integration gates now accepted. No remaining demonstrated defect within the specific tested correction contracts requires another checkpoint before scoped integration. This is not a guarantee of absence of defects, a blanket production certification, or certification of all 545 physical experiments. Preserve all 14 scientific research limitations and restricted R1–R7 scope, including finite-feed cycles, active 3D, convergence and closure validity. No scientific runs authorized.

## Pre-merge integrity

Independently compared complete non-tree entries (path, mode, type, SHA) of common ancestor `a35d7cbbb8e3a9df25bfdfb7f976c0615499b7ae`, evidence main `765a89e42a7f103686483e70c567f6f07231d8d6` and accepted candidate. Counts 1211/1256/1218; 47 main changed paths, all under docs/; 32 candidate changed paths, no overlapping changed paths. Candidate changes are source/test/launcher/workflow/README only, no tracked scientific config/data/result change. Raw PR API at review reports clean mergeable draft, exact candidate unchanged. No merge performed. On explicit user authorization, recheck latest main/head/CI, mark ready as needed, merge with exact expected head and verify union of complete trees, actual post-merge CI, local synchronization and final closeout. No release, tag, branch deletion or production run authorization.