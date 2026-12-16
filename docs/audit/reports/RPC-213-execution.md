# RPC-213 execution report

Status: EXECUTED
Candidate: `5a00c3ade52068980ecd26fd1cd472562b0004e0`
Packet base: `b8c69d83ebb1f68e01dfaf9bae7fa2a1c66afab9`
Remote `develop` before report publication: `5a00c3ade52068980ecd26fd1cd472562b0004e0`
Production simulation code digest: `f83a4d4651fcd5d25eb5be8b630197afa83d27a9059214da9339994640e794fc` (matches RPC-212)

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from the worktree `software/src`. Production sources and all other tests match the previously tested RPC-212 candidate. The only test source difference registers the previously missing WORLD object; all six original priority-test assertions remain unchanged.

Ran only the authorized test once:

```sh
/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_world_polygon_rasterization.py::test_native_polygon_assigns_constitutive_properties_and_priority
```

Result: **1 passed in 0.21 seconds**, process exit 0; measured wall duration 0.693 seconds. The former fixture construction error is resolved, and the priority/constitutive-property test now completes.

Combined evidence is **172 previous RPC-212 passes plus this one new pass = 173 passes**. This is not a fresh 173-test run; only the outstanding test was run here, as authorized. No retries or source changes.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc213-2026-12-16_195728+0200`

- `pytest.log` SHA-256: `8989a153a4f265bdf8bf8abfcbf7ce96cf91c69ee66d543244ebf0fc2c9d041d`
- `command.json` SHA-256: `112a9b6774392e3d65c29cc3082f744ba0de0a8bf9828ff333d0d1329163f11f`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI was run. Independent acceptance remains with ChatGPT.
