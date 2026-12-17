# RPC-156 execution — annotated v0.4.0 tag

Status: EXECUTED. The packet-authorized annotated tag `v0.4.0` was published and verified on the exact accepted `main` commit.

- Target commit: `590f34362e1714c8fc4c6d3914689ab5237ec5ae`
- Target tree: `0476853fef2ad31a09578b2f13290932267c3b55`
- `pyproject.toml` version: `0.4.0`
- Tag annotation: `RPC-EQS v0.4.0: numerical reliability`
- Annotated tag object: `03229b7020cb612f3f5a2e3b7988711ad63474b7`
- Remote peeled target: `590f34362e1714c8fc4c6d3914689ab5237ec5ae`
- Pre-tag branch refs: develop `1edcd7a88088d914abdd1bb769bd6b0194ef6fc7`, main `590f34362e1714c8fc4c6d3914689ab5237ec5ae`, test `042ce158b2a10f224a7ce7e4eb386fb9822b6c6d`.

Preflight confirmed repository URL, the registered worktrees, a clean audit worktree including ignored/untracked state, the expected source tree and package version, and absence of the tag locally and remotely. Existing ignored files in the principal checkout were preserved. Immediate pre-tag recheck confirmed main, test and develop refs unchanged.

Tag creation, push and remote verification all exited 0. Remote tag object and peeled commit exactly match the local annotated tag and authorized target. The tag is immutable. No branch, source, test, configuration, stash, checkout, or GitHub Release object was changed; no test or simulation was rerun.

Raw command evidence: `/home/csoneira/rpc-eqs-audit-artifacts/rpc156-2026-12-16_08-49-22/tag-verification.txt` (SHA-256 `601b41f8ebdccb9374d7e13bc759d852a93e42f82370c19c956fc39645a87392`). Command batch durations: workspace inspection 0.4 s; ref/tree/version/tag preflight 2.8 s; immediate recheck 1.0 s; tag/push/remote verification 2.2 s. No retry.
