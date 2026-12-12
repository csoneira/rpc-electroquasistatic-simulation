# RPC-091 | Independent review of partial consolidated execution

Date: 2026-12-12. [Codex execution report](RPC-091-execution.md) reviewed at main `bfa1a4bc919b3cf9d456276e3d57d2f0ce49eb05`, CI 48972737000 passed. Local work interrupted by usage limit was recovered and all four commits are published (cbb99d6, 6dab393, 4aaf65e, 958d84f). Exact final RPC-091 candidate `958d84f3ee5587176f587d6ab51a518ca9459408`, digest b9918961f72854d031dd6464a691e84acc089abaebf0e1e0f0a6fc5148d8618e. Candidate push 48972491820 and PR 48972505214 passed. Independently inspected both PR logs: Python 3.11 job 150626318551, **687 passed / 4 known warnings in 57.44 s**; Python 3.10 job 150626318904, **687 passed / 4 known warnings in 50.71 s**. Local 197 focused at 4aaf65e (18.07 s), 34 focused at 958d84f (1.34 s), clean worktree and retained artifact checksums are reported evidence, not directly inspected local bytes. Diff against 4506e03 has 24 paths and no scientific config/data changes. RPC-091 partial status correct: no final full local suite, pinned snapshot, equivalence or installed-wheel probe; no full acceptance.

## Disposition and remaining scope

| ID | Independent disposition at RPC-091 candidate and follow-up |
|---|---|
| P01–P03 | Previously accepted scoped execution identity corrections retained; complete P03 seed-source membership using RPC-092 correction below. Historical unbound region reads/standalone seeds not certified as newly bound executions. |
| P04 | Scoped axis validation previously accepted; RPC-091 adds persisted digest/controller/manifest/time/step-count checks. Full CI passes, broader low-level controller contract not exhaustively certified. |
| P05 | Staged point replacement, tested write failure rollback and single backup recovery improve old-result preservation. Not a transaction over whole region. A fresh same-directory rerun may replace region metadata before all points complete; users needing preservation must use a distinct run directory. Refuses ambiguous backups, preserve for inspection. No concurrent reader consistency, hostile filesystem, hardlink or power-loss durability guarantee. |
| P06 | Previously accepted managed path preflight retained. Trusted filesystem contract, not race-proof sandbox. |
| P07 | Common schema 7, analysis implementation digest, current simulation digest and raw manifest hash enforced; old derived outputs stale. Campaign-specific external input provenance/caches not yet exhaustively reviewed. Raw historical schema-1 products not new certified common cache. |
| P08 | Strict supported scientific-input JSON entrypoints and stop type controls corrected; not a claim that every unrelated legacy/store parser enforces strict schema. |
| P09 | Conservative exact producing revision restriction, not a bug; documented. |
| P10 | Explicit MRPC_DATA_ROOT supported in checkout tests, offline installed layout gate pending. |
| P11 | Python 3.10/3.11 matrix, both actual full tests passed; other versions, platforms, dependency matrices remain unverified. |
| P12 | Verified selective common summary/mesh reads and exact summary equality on small fixture; derivation still loads per-point temporal arrays when needed, final arrays eager, no campaign-scale memory guarantee. |
| P13 | Existing planned/executed point identity blocks mismatched producing digest. RPC-091 regression covered first point only; RPC-092 extends to actual second point after first commits. |
| P14 | Native manual study workflow labels clarified; not quantitative validation, no dispatch. |
| P15 | Previously accepted Unix cooperating-writer exclusion retained, not reader/distributed lock. |
| P16 | Duplicate CSV headers, nonnumeric tokens, missing value semantics corrected; RPC-092 adds row-width and inferred boolean validation. |

## RPC-092 follow-up

Source review found two concrete remaining integrity boundaries:
1. Synthetic pandas example in ChatGPT runtime: header `x,label`, row `1,2,A` silently produces index 1, x=2, label=A; short row pads missing. Reader now checks CSV row width and header before pandas (same open handle, strict csv), rejects inferred boolean numeric columns, preserves quoted fields and explicitly blank cells. Five new cases; no scientific dataset modified.
2. Seed source loader did not apply bound parent execution identity, and interpolation scanned any matching point directory. A copied real same-physics point with different stopping policy could pass the seed physical fingerprint check, despite wrong source campaign. New source identity check and declared complete region membership for exact/interpolated seeds; managed seed paths. Historical standalone seeds without region marker remain usable without claiming bound identity. Two new real tiny regressions proposed; not yet executed. This is source-confirmed missing check, not an independently reproduced wrong seeded numerical trajectory.
P13 first/second point test parametrized (+1 case), preserves first test and checks checksum-valid first point, failed region and absent incompatible point marker. Same candidate branch/draft PR #37 advanced through `7cee12afb6da81a49e3717f8e613f594f6eb76fd` to `014b106a5c0f79c443d2aece394561478c44c0bb`. CI started; new tests not yet accepted. No change to numerical advancement or production configurations, scientific inputs or results. Stop expanding the audit speculatively: finish integration verification and explicitly disposition the stated residual constraints before independent acceptance. No merge authorization.
