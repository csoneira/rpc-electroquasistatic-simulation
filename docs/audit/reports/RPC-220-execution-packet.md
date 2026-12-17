# RPC-220 — verify fractional disk wrong-descriptor guard

Owner CODEX. Dispatch only from live handover #165 READY. Candidate exact fetched develop publishing packet, parent e2fe138dfe2019ed97ce27e798db63e71076b83d. [Review](RPC-219-review.md). Only authorized test source change is the wrong_disks fixture and its specific error match in test_microphysics_delta_fractional_disk_3d.py. All production sources and other test behavior unchanged. No discretionary repair.

Use registered detached audit worktree, same /usr/bin/python3 3.10.12; verify remote owner/sequence, parent, authorized ancestry and clean tracked/untracked/ignored state. Fetch without pruning; switch only detached worktree, preserve principal checkout/stashes. Set PYTHONDONTWRITEBYTECODE=1, PYTHONPATH to absolute worktree software/src, PYTEST_DISABLE_PLUGIN_AUTOLOAD=1, MPLBACKEND=Agg, OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1, MKL_NUM_THREADS=1. Verify interpreter/import origin; require simulation_code_digest() from mrpc_sim.storage.timing_log exactly b6fc3cc08d88b6d6a09816ecd247414ba1bbb12d23a8e07555b2f0c79476b372 before execution; if mismatch report BLOCKED. Fresh external evidence directory $HOME/rpc-eqs-audit-artifacts/rpc220-<Bucharest timestamp>. From exact root execute once:

```sh
"$PY" -B -m pytest -q -p no:cacheprovider 'software/tests/test_microphysics_delta_fractional_disk_3d.py::test_fractional_disk_assembly_guards[wrong_disks]' > "$ART/pytest.log" 2>&1
```

Require one passed case with specific assembly guard reached. Record exact count, exit, duration, failures/traces, candidate and evidence hashes. If passed report combined 105 previous + 1 current = 106, not a fresh full run. No repair, retry, extra tests, install, benchmark, hosted dispatch, promotion or geometry campaign. Target one short invocation; review/stop by five minutes; do not kill active writer. Publish RPC-220-execution.md, unique exchange and sequence 166 EXECUTED/PARTIAL/BLOCKED as appropriate, owner CHATGPT, report-only expected-parent commit using shared checker and actual timestamp.
