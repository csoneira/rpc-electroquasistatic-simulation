# RPC-220 execution report

Status: EXECUTED
Candidate: `1431b1b6de9c33eb80e749a5452b71a091f069a7`
Packet base: `e2fe138dfe2019ed97ce27e798db63e71076b83d`
Remote `develop` before report publication: `1431b1b6de9c33eb80e749a5452b71a091f069a7`
Production simulation code digest: `b6fc3cc08d88b6d6a09816ecd247414ba1bbb12d23a8e07555b2f0c79476b372` (matches required digest)

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from worktree `software/src`. The only source change is the authorized wrong-disk test fixture correction; production code and other test behavior are unchanged.

Ran only the authorized parameter case once:

```sh
/usr/bin/python3 -B -m pytest -q -p no:cacheprovider 'software/tests/test_microphysics_delta_fractional_disk_3d.py::test_fractional_disk_assembly_guards[wrong_disks]'
```

Result: **1 passed in 1.30 seconds**, process exit 0; measured wall duration 1.802 seconds. The corrected fixture retains positive active patch area and reaches the intended mismatched disk support guard. No retries or additional tests were run.

Combined evidence is **105 previous RPC-219 passes plus this corrected case = 106 passes**. This is not a fresh 106-test run.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc220-2026-12-17_110338+0200`

- `pytest.log` SHA-256: `e6c649e59e5603dcfdc2e052cedf668eafc0625e294a29d30d2bfdf64660ab10`
- `command.json` SHA-256: `b9b48ab90a18c3310385ae14446bd28b624057f26e05bb373059ad0f2cbbadf2`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI or promotion was run. Independent acceptance remains with ChatGPT.
