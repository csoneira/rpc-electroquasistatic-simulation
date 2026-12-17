# RPC-212 execution report

Status: PARTIAL
Candidate: `410c2a42e93b5d284abb64f66888baa83877c774`
Packet base: `8ea08262031a7e26d0a9823483469d92960925a6`
Remote `develop` before report publication: `410c2a42e93b5d284abb64f66888baa83877c774`
Simulation code digest: `f83a4d4651fcd5d25eb5be8b630197afa83d27a9059214da9339994640e794fc`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12. Import resolved from the candidate worktree's `software/src`. The principal checkout was preserved.

The one authorized focused pytest command ran once with the packet environment and pytest plugin autoload disabled. Process exit code was 1; measured wall duration 23.343 seconds. Pytest reported **172 passed, 1 failed in 22.80 seconds** (173 total expected). All 164 original RPC-211 cases passed, including all twelve formerly failing polygon/closure cases. Four other new rasterization tests and all four WORLD architecture tests passed.

The sole failure is:
`test_world_polygon_rasterization.py::test_native_polygon_assigns_constitutive_properties_and_priority`.

It stops while constructing its `World2D` fixture, before rasterization: `WorldDefinitionError: WORLD region 'trapezoid' references unknown object 'rpc'`. The fixture sets `object_id="rpc"` but supplies no corresponding WORLD object. The full trace is retained in the hashed pytest log. Consequently, this run does not verify that test's material/region/role/property priority assertion. No retry or source change was made.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc212-2026-12-16_193727+0200`

- `pytest.log` SHA-256: `9fb88dbf82c7b673e74c44b1e3b164ed5cf73f75fd597a81795efdb6d49e34db`
- `command.json` SHA-256: `f1c1fea3b70725df48a4d0149ef23932bde6f0bbbb4484722e18c5625114e3c8`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI was run. ChatGPT owns diagnosis, acceptance and any next packet.
