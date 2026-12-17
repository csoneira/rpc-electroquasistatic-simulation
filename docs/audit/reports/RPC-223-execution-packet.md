# RPC-223 — verify independent external finite-cell fractional disk EQS binding

Owner CODEX. Dispatch only from live handover #171 READY. Candidate exact fetched develop publishing packet, parent 86a8e2db66eab9d970fae7837b2b4392f0327e61. [Review and design](RPC-222-review.md). Authorized changes only step_05_mandatory_planar_eqs_output.py, new test_microphysics_external_fractional_disk_kernel.py, Step 1 README and review/packet/handover/exchange docs. No native solver, physics, configuration, existing test or tolerance change.

Use registered detached audit worktree, same /usr/bin/python3 3.10.12; verify remote owner/sequence, parent, authorized ancestry and clean tracked/untracked/ignored state. Fetch without pruning; switch only detached worktree, preserve principal checkout/stashes. Set PYTHONDONTWRITEBYTECODE=1, PYTHONPATH to absolute worktree software/src, PYTEST_DISABLE_PLUGIN_AUTOLOAD=1, MPLBACKEND=Agg, OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1, MKL_NUM_THREADS=1. Verify interpreter/import origin; record simulation_code_digest() from mrpc_sim.storage.timing_log. Fresh external evidence directory $HOME/rpc-eqs-audit-artifacts/rpc223-<Bucharest timestamp>. From exact root execute once:

```sh
"$PY" -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_external_fractional_disk_kernel.py software/tests/test_microphysics_planar_eqs_output.py software/tests/test_microphysics_delta_fractional_disk_3d.py software/tests/test_microphysics_independent_disk_delta.py software/tests/test_microphysics_delta_disk_3d.py > "$ART/pytest.log" 2>&1
```

Require all collected cases pass, including twelve new cases and unchanged regression tests. Record exact count, exit, duration, failures/traces, candidate and evidence hashes. No repair, retry, extra tests, install, benchmark, hosted dispatch, promotion or geometry campaign. Target one short invocation; review/stop by five minutes; do not kill active writer. Publish RPC-223-execution.md, unique exchange and sequence 172 EXECUTED/PARTIAL/BLOCKED as appropriate, owner CHATGPT, report-only expected-parent commit using shared checker and actual timestamp.
