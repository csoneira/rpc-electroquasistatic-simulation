# RPC-189 execution report

**Outcome: PARTIAL; collection and omitted-test verification were not completed.** The first collection-only attempt exited 4 because the shell wildcard `software/tests/test_microphysics_*.py` was passed literally as a subprocess argument. Pytest reported that this path did not exist and collected no tests. The packet requires stopping on the first failure without retries, so the second collection command and 31 omitted tests were not run. This was an invocation error, not a test failure or result about test coverage.

## Preflight and retained evidence

- Remote `develop` dispatch: `d613cbf6b236009ecb30f3d0f449b4b8ab256d5d`, handover #102 READY, owner CODEX; packet RPC-189.
- Candidate `17d7461544e7949cfbec5ae439158c6de1aeb9ea` was exact detached HEAD in the registered audit worktree. Candidate is an ancestor of develop; worktree and principal checkout had clean tracked/untracked/ignored state. Protected software, benchmark, config and project metadata paths were identical between candidate and current develop.
- `/usr/bin/python3` is 3.10.12. RPC-188 prior evidence hashes were verified: pytest log `6c664577d8eb9b330e528e01288e4ee886e69117efa2e4169c2f08ff525b9454`; benchmark JSON `880c853a874187f0fe0633c8dc407f8c37fd179ab2307b0706eae1158b42a9fb`. The prior log records 199 passed and benchmark metadata for the exact candidate.
- Collection attempt: `/usr/bin/python3 -B -m pytest --collect-only -q -p no:cacheprovider software/tests/test_microphysics_*.py`; executed via a subprocess argument list, exit 4, monotonic elapsed 0.392 s. Because shell expansion was not applied, pytest received the asterisk literally. No test cases were collected or run.

## Failure artifacts

External evidence directory: `/home/csoneira/rpc-eqs-audit-artifacts/rpc189-2026-12-16_15-36-54`.

- `prior-collection.log` SHA-256 `b4186b8c5e8353add108cc32257d9441f0a8a4378ce72458ae652e4e37a19451`
- `prior-collection-status.txt` SHA-256 `43652b8e3cab4b9656de5ff0f6dc39609d7ecac8da25c35c1699fe06e773a645`
- `collect.py` SHA-256 `05890bcf00a756d3e661c2020e93b51983db71b6695f04be8c71c0fa2fd0c4a6`

No benchmark was repeated and no source, test, configuration or production data was changed. A subsequent dispatch should use a shell that expands the glob, then verify both node sets before considering only the two omitted test modules.
