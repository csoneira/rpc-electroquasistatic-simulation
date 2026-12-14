# RPC-103 execution — PARTIAL/BLOCKED

Execution date: 2026-12-14 UTC. Candidate checked out: `7bfb1d4dfaa891cf07c0325368fbe77f38a62681`, `development/user-examples`, open draft PR #40. Exact candidate CI passed before execution: EQS runs 49276364239 and 49276351187; distribution 49276364148; documentation 49276364441. Build, all verification checks and GitGuardian succeeded; deploy was skipped.

## Recovery and identity

- The registered audit worktree was at `1d40f980d746224830300e44badc971f706040aa`, an ancestor of the candidate. Staged, tracked and non-ignored untracked changes were absent. Ignored inventory contained only the prior RPC-102 analysis directory and Python bytecode caches: 109 regular files, 948,356 bytes. The exact allowlisted directories were moved, not deleted, to `/home/csoneira/rpc-eqs-audit-artifacts/rpc103r-7bfb1d4-2026-12-14T113946Z/recovered-worktree/`; every file size and SHA-256 matched the pre-move inventory. The full inventory is retained there.
- After recovery, NUL-delimited Git status including ignored paths was empty. The worktree was detached at the exact candidate. It remained clean after the GUI attempt; no source, tracked result, setup, proposal or production file changed.
- Python 3.10.12, NumPy 2.2.6, SciPy 1.14.1. `mrpc_sim` imported from the detached candidate’s absolute `software/src`. Actual simulation code digest `8d704b03099d43440236562e47afc88e18ac9ea002abaa21f26f20acb31549fa` matched the reference region and point manifests. Producing revision remains `af8e75574e313d042d64b7127e8a6914ece41b53`; physical fingerprint `3ce9d36dd4b110ae75dd34ef5aed3169f8831ff7bde67b876a4f6944a88e7c84`.
- All four primitive payload hashes in the distributed reference matched its point manifest before use. A copy containing the region manifest and five required point files, but no derived analysis, is retained at `/home/csoneira/rpc-eqs-audit-artifacts/rpc103-7bfb1d4-2026-12-14T114316Z/reference_copy/`.

## GUI attempt and stopping point

The Tk GUI launched on display `:0`. It discovered Example 01 and the shipped reference without generating products inside that reference. The actual proposal callback selected `example_01_rpc_irradiation`; the experiment callback selected `planar_rpc_2d` (2D). The actual geometry-preview callback was invoked, but the GUI did not return or report preview completion within its 60 s allocation. The driver remained blocked through the preview call/update loop and was terminated at approximately 81 s after preview invocation (about a 21 s overrun due to polling not regaining control at the deadline). This overrun is recorded as a procedural deviation.

No preview screenshot was captured. The GUI did not reach SIMULATE plan resolution or confirmation; no simulation, analysis, CLI substitute, or retry was run. No new ignored or untracked file remained in the worktree after termination (`git status --porcelain=v2 --untracked-files=all --ignored -z` was empty). The driver and exact timestamped console evidence are retained in the artifact directory above.

## Limits and next owner

No independent numerical comparison was produced, and no new reference/current data were generated. No time-resolved deposition current was inferred. The RPC-102 LUT warning correction was not retested locally because the GUI preview gate blocked the packet; exact-candidate CI is the available evidence for that change. No warning suppression, provenance override, tolerance selection, source repair, scientific release or merge was performed.

Status: **PARTIAL/BLOCKED; ownership returned to ChatGPT** to diagnose the GUI preview stall from the retained evidence and determine the next authorized action. GUI SIMULATE, ANALYZE, matched-time comparison and independent reproduction remain incomplete. Preserve the baseline and 14 open scientific limitations.
