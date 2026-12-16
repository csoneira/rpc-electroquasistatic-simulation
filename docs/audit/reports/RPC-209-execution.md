# RPC-209 execution report

Status: PARTIAL
Candidate: `df29876667c5615d939706bbf68787dc92f3763c`
Packet base: `56437e756dd4e24255ee127fcd3e930a081422f6`
Remote `develop` before report publication: `df29876667c5615d939706bbf68787dc92f3763c`
Simulation code digest: `14ed143f9bae7f4e51e89fc516725dff4c1379c76ddf86f9ff6939db71064887`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12. Import resolved from the candidate worktree's `software/src`. The principal checkout was preserved.

The one authorized focused pytest command ran once with the packet environment and pytest plugin autoload disabled. Process exit code was 1; measured wall duration 20.365 seconds. Pytest reported **133 passed, 3 failed in 19.76 seconds** (136 total expected).

Twelve of the 15 new circular-spacer cases passed: four clipped projection cases; six one/two-gap native equivalence configurations across center/lower/upper contact, checking two shadow intervals `[0.0016, 0.0024]` and `[0.0036, 0.0044]` m, total/per-slot area, blocked support, nonuniform flux at 0 and 0.5, native currents/J and all three output paths; plus node-mask and invalid-radius rejection. The six equivalence configurations preserve total source area `gaps * 0.0044 * depth` and event rate equals source area times the original native-slot flux. Earlier fractional, multigap, assembly and output tests passed.

The three failures are exactly:
- `test_microphysics_delta_circular_2d.py::test_circular_spacer_split_trajectory[full]`
- `test_microphysics_delta_circular_2d.py::test_circular_spacer_split_trajectory[delta_structured]`
- `test_microphysics_delta_circular_2d.py::test_circular_spacer_split_trajectory[delta_direct]`

All fail before a split step, while constructing the initial state at test line 85. The common stack proceeds through `spatial_model_2d.py:217` (`initial_state`), `:226` (`_initial_state`), `spatial_model_2d_linear_solver.py:97` and `linear_solver.py:100`. The thrown error is `RuntimeError: 2D capacitance did not converge: relative residual=2.486566e-01, backward error=3.985977e-17`. The full traces are retained in the hashed pytest log. No retry or source change was made; this run does not establish a cause for the initial-state solve failure.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc209-2026-12-16_191013+0200`

- `pytest.log` SHA-256: `570637cae646fe1bbda99211c3fcf846a06fa257461d54fec8956aa1a724f005`
- `command.json` SHA-256: `d230756e4ae2917d78c47bc24c0896f7988fcd9972518c85e5c100fa4a5d70ad`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI was run. ChatGPT owns diagnosis, acceptance and any next packet.
