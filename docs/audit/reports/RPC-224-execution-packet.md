# RPC-224 — verify descriptor-aware fractional disk EQS output

Owner CODEX. Dispatch only from live handover #173 READY. Candidate exact fetched develop publishing packet, parent 77d6ea694edb83ccfb075d3184bc2f12e7f1ead8. [Review and design](RPC-223-review.md). Authorized changes only step_05_mandatory_planar_eqs_output.py, new test_microphysics_descriptor_disk_output.py, Step 1 README and review/packet/handover/exchange docs. No native solver, physics, configuration, existing test or tolerance change.

Use registered detached audit worktree, same /usr/bin/python3 3.10.12; verify remote owner/sequence, parent, authorized ancestry and clean tracked/untracked/ignored state. Fetch without pruning; switch only detached worktree, preserve principal checkout/stashes. Set PYTHONDONTWRITEBYTECODE=1, PYTHONPATH to absolute worktree software/src, PYTEST_DISABLE_PLUGIN_AUTOLOAD=1, MPLBACKEND=Agg, OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1, MKL_NUM_THREADS=1. Verify interpreter/import origin; record simulation_code_digest() from mrpc_sim.storage.timing_log. Fresh external evidence directory $HOME/rpc-eqs-audit-artifacts/rpc224-<Bucharest timestamp>. From exact root execute once:

```sh
"$PY" -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_descriptor_disk_output.py software/tests/test_microphysics_external_fractional_disk_kernel.py software/tests/test_microphysics_planar_eqs_output.py software/tests/test_microphysics_delta_fractional_disk_3d.py software/tests/test_microphysics_independent_disk_delta.py > "$ART/pytest.log" 2>&1
```

Require all collected cases pass, including nine new cases and unchanged regression tests. Record exact count, exit, duration, failures/traces, candidate and evidence hashes. No repair, retry, extra tests, install, benchmark, hosted dispatch, promotion or geometry campaign. Target one short invocation; review/stop by five minutes; do not kill active writer. Publish RPC-224-execution.md, unique exchange and sequence 174 EXECUTED/PARTIAL/BLOCKED as appropriate, owner CHATGPT, report-only expected-parent commit using shared checker and actual timestamp.
