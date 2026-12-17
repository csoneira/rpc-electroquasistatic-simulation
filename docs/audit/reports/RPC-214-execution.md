# RPC-214 execution report

Status: EXECUTED
Candidate: `674e04b64b0609aaaeaa226ef4dd317fd299d197`
Packet base: `0af43ca327337d9359db8fb1388d580c685284bd`
Remote `develop` before report publication: `674e04b64b0609aaaeaa226ef4dd317fd299d197`
Simulation code digest: `e1203b9b15f7846d421c004bb0e50933e5541d2f96e8d6950000a4cd0f6cd46e`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from the worktree `software/src`. The principal checkout was preserved.

Ran the packet's one focused command once:

```sh
/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_state_identity.py software/tests/test_microphysics_state.py software/tests/test_microphysics_delta_execution.py
```

Result: **87 passed in 3.14 seconds**, process exit 0; measured wall duration 3.639 seconds. All 29 new state-identity cases passed, including invalid declaration handling across all three paths and valid direct-path behavior. Existing state and delta execution contracts passed unchanged. No retries, extra tests or source changes.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc214-2026-12-16_200633+0200`

- `pytest.log` SHA-256: `b6bfbec8e7232560e195fdb46f9822b8f6a3e4208d6dd403cd6d6cae45c15933`
- `command.json` SHA-256: `500648f725a5e7c10a6babade8a912d714c6c0a95937dc07ada9d008be189b84`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI or promotion was run. Independent acceptance remains with ChatGPT.
