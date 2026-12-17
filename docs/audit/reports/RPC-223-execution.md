# RPC-223 execution report

Status: EXECUTED
Candidate: `09d991d4cf269303d1afdc1bdd61b25fe88039ca`
Packet base: `86a8e2db66eab9d970fae7837b2b4392f0327e61`
Remote `develop` before report publication: `09d991d4cf269303d1afdc1bdd61b25fe88039ca`
Simulation code digest: `f0cd37b5798c697f7bf6fc06c32fe605f1d9eec03a0864af6ace1c07a3aca391`

## Execution

Used registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`, clean before and after the batch. Interpreter: `/usr/bin/python3` 3.10.12; import resolved from worktree `software/src`. The principal checkout was preserved.

Ran the packet's one focused command once. Result: **52 passed in 24.43 seconds**, process exit 0; measured wall duration 24.775 seconds. All 12 new external finite-cell fractional-disk kernel tests passed, along with existing planar EQS output, fractional-disk, independent disk-Dirac and binary-disk regressions. No retries, extra tests or source changes.

## Evidence

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc223-2026-12-17_112525+0200`

- `pytest.log` SHA-256: `7539d16cdbe66e6f37ca0de3be9d2db9c38846581c22bd638766ce1bc237e0a4`
- `command.json` SHA-256: `7dd0b3fe314c8cba6e293d28b0293398a0d0ae8c96c141a7bef73af4b15d5afb`

The command record contains exact argv, working directory, environment, exit code and monotonic elapsed time. Worktree remained clean after execution. No hosted CI or promotion was run. Independent acceptance remains with ChatGPT.
