# RPC-211 execution report

Status: PARTIAL
Candidate: `9902ca4c4f498ae692b40945e0c7613191cd3966`
Packet base: `658fcc44e4c02f1cef040313d2c0a960ccfb97f1`
Remote `develop` before report publication: `9902ca4c4f498ae692b40945e0c7613191cd3966`
Simulation code digest: `39499f8c3b8ed2e7f913821d79a7558386b689acfaca8b79022e74ce8c225c17`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12. Import resolved from the candidate worktree's `software/src`. The principal checkout was preserved.

The one authorized focused pytest command ran once with the packet environment and pytest plugin autoload disabled. Process exit code was 1; measured wall duration 19.849 seconds. Pytest reported **152 passed, 12 failed in 19.33 seconds** (164 total expected).

Ten of 22 new polygon/closure cases passed: eight clipped projection examples in both vertex orientations, nonconvex rejection, and closure-only support without spacers. All 12 failures are during WORLD model construction:
- Eight `test_trapezoid_native_equivalence` parameterizations: closure `0.0` or `0.5`, forward/reversed trapezoid, one/two gaps.
- `test_overlapping_closure_and_spacer_shadows_counted_once`.
- `test_polygon_closure_split_trajectory[full]`, `[delta_structured]`, and `[delta_direct]`.

Each reaches `world_mesh.py:236` calling `_region_mask`, then raises `WorldDefinitionError: unsupported WORLD geometry type 'convex_polygon' for region 'rpc_spacer_g0_0'` at `world_mesh.py:181`. Thus the native WORLD material rasterization blocks these model builds before the requested native-equivalence, overlap or split-trajectory checks can run. Full traces are retained in the hashed pytest log. No retry or source change was made.

The remaining focused regression tests passed, including circular, rectangular fractional, multigap, mesh, planar/output and WORLD polygon geometry coverage. This run does not establish polygon/closure native equivalence or split-trajectory acceptance.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc211-2026-12-16_192849+0200`

- `pytest.log` SHA-256: `9b003ddbdb1352e5814212e8fa1e74cef5671f909ac40325e11f410fcc334039`
- `command.json` SHA-256: `f67eb10ab134f2236b3e889da3a37c69928ff1e9f7b434c6bd1993347ae0e64c`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI was run. ChatGPT owns diagnosis, acceptance and any next packet.
