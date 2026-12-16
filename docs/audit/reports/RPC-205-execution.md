# RPC-205 execution report

Status: EXECUTED
Candidate: `321e7970f3d1c4a103e8efff33a51352c6bd2c1e`
Expected base and verified remote `develop` before publication: `578cdaea4ed8f57a8ae42e1bfaf6d09082cd617c`
Simulation code digest: `0364a7cc9950ee48e5adb8bf3a77db11d71b6800bea1e72836da007e0a2beb8f`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12. Import resolved from the candidate worktree's `software/src`. The principal checkout was preserved.

One focused command ran, with the packet's environment and no pytest plugin autoload:

```sh
/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_ordinary_2d.py software/tests/test_microphysics_ordinary_2d_integration.py software/tests/test_microphysics_delta_execution.py software/tests/test_microphysics_delta_trajectory.py software/tests/test_microphysics_delta_stationary.py software/tests/test_newton_contract.py software/tests/test_planar_eqs_verification.py
```

Result: **110 passed in 15.45 seconds**, process exit 0; measured wall duration 16.095 seconds. No retries or source changes. The 13 new ordinary-2D tests passed. They cover all three modes over two mesh resolutions, four operation states and two step sizes; cached binding reuse and unique trial identities; paired-Jacobian/current-only routing; passive steps without binding evaluation; trajectory and effective-field equivalence; independently recomputed accepted-state current balance; report/array APIs; mode conflicts, disabling, time validation and unsupported geometry. Existing ordinary local-action integration, delta execution/trajectory/stationary, Newton-contract and planar verification tests also passed.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc205-2026-12-16_182619+0200`

- `pytest.log` SHA-256: `e3990b9625662769db61e35b8c25a95e4f3a0612a9263fd9246838cabf9e91b7`
- `command.json` SHA-256: `bb7dd42b64a6a1495791b72ec9cff54dbffc9b3a5aa7b5dbd855a06a6a8278e8`

The command record contains the exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI was run. Independent acceptance and any promotion remain with ChatGPT.
