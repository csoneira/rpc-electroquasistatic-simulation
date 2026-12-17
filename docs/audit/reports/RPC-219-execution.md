# RPC-219 execution report

Status: PARTIAL
Candidate: `ac827988204a0ec6d3eeb497831a7788a1669e25`
Packet base: `0d6c37f4266f47fd6f7a5293db255cdc62e94260`
Remote `develop` before report publication: `ac827988204a0ec6d3eeb497831a7788a1669e25`
Simulation code digest: `b6fc3cc08d88b6d6a09816ecd247414ba1bbb12d23a8e07555b2f0c79476b372`

## Preflight and execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from worktree `software/src`. Signature preflight passed: optional `fractional_disk` is present on `planar_gap_support`, `assemble_planar_profiles`, `assemble_multigap_delta_profiles` and `PlanarEQSOutputBinding.__init__`, and absent from `represented_delta_gap_support`.

Ran the packet's one focused command once. Result: **105 passed, 1 failed in 39.27 seconds**, process exit 1; measured wall duration 39.914 seconds. Ten other new fractional-disk cases and the disk-excluded measure, binary disk, delta execution, multigap and planar assembly cases passed.

The sole failure is `test_microphysics_delta_fractional_disk_3d.py::test_fractional_disk_assembly_guards[wrong_disks]`. Test setup replaces patch disk descriptors with a disk that covers the entire patch, yielding zero active area. `DiskExcludedPatch.__post_init__` rejects construction at `step_05_mandatory_physical_kernel.py:123` with `DepositionError: disk-excluded patch must have finite positive active area`, before the intended mismatched-descriptor assembly guard is reached. The full trace is retained in the hashed pytest log. No retry or source change was made.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc219-2026-12-17_105249+0200`

- `pytest.log` SHA-256: `8aced986f9c7db730aea1ac5ef401060e6bc5673e784f3d5ee04350e1e2fd0a8`
- `command.json` SHA-256: `491b2308cfaca8665ed59140c4aaedd9665fb68a00e46d74059581c4f0726bc7`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI or promotion was run. ChatGPT owns diagnosis, acceptance and any next packet.
