# RPC-206 execution report

Status: EXECUTED
Candidate: `401b36ae4bc5bbcdf6f5208dd0c2aa73e6f79227`
Expected base and verified remote `develop` before publication: `ef536a645d67c7a19c881707823884b4b9c6879c`
Simulation code digest: `63418c326403663c21093ff3d1f3bf93e494e1c9c38613acd9b2badae14fcf7d`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12. Import resolved from the candidate worktree's `software/src`. The principal checkout was preserved.

One focused command ran, with the packet environment and pytest plugin autoload disabled:

```sh
/usr/bin/python3 -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_delta_ordinary_3d.py software/tests/test_microphysics_delta_ordinary_2d.py software/tests/test_microphysics_delta_execution.py software/tests/test_microphysics_delta_trajectory.py software/tests/test_microphysics_delta_stationary.py software/tests/test_3d_preconditioner_reuse.py software/tests/test_cached_linear_contract.py software/tests/test_planar_eqs_verification.py
```

Result: **121 passed in 16.44 seconds**, process exit 0; measured wall duration 17.006 seconds. No retries or source changes. The 22 new ordinary-3D tests passed: six trajectories (three modes, two gap resolutions) with HV/flux operations and passive steps; three report routing/disable; three time/backend validations; one unknown mode; three zero-HV shortcuts; and six direct/LU-GMRES/ILU-GMRES strategy cases. They check native-vs-mode accepted voltage and effective fields, unique trial identities, cached binding, paired/current-only routing, passive no-deposition, independent accepted-state current balance and public report API. Existing ordinary-2D/split/stationary, delta execution/trajectory, 3D preconditioner reuse, cached linear contract and planar verification tests also passed.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc206-2026-12-16_183413+0200`

- `pytest.log` SHA-256: `379a9814a0f9e5271a459dea6e00460dd89bd8adee5e449154a3fd1ef8ad1cac`
- `command.json` SHA-256: `8bf54129707bf5504addcf3270d334cc134f65c120dc3a46a8a20d93347e1877`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI was run. Independent acceptance and any promotion remain with ChatGPT.
