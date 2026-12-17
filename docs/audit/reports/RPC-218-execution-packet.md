# RPC-218 — verify disk-excluded physical patch and matched measure

Owner CODEX. Dispatch only from live handover #161 READY. Candidate exact fetched develop publishing packet, parent 146e1aca2d16c9d23be43adb0edd617264454b52. [Design and RPC-217 acceptance](RPC-217-review.md). Authorized changes only step_05_mandatory_physical_kernel.py, step_04_optional_physical_kernel_assembly.py (explicit guard), new test_microphysics_disk_excluded_patch.py, Step 1 README and review/packet/handover/exchange docs. No native solver, deposition law, production configuration or tolerance change.

Use registered detached audit worktree, same /usr/bin/python3 3.10.12; verify remote owner/sequence, parent, authorized ancestry and clean tracked/untracked/ignored state. Fetch without pruning; switch only detached worktree, preserve principal checkout/stashes. Set PYTHONDONTWRITEBYTECODE=1, PYTHONPATH to absolute worktree software/src, PYTEST_DISABLE_PLUGIN_AUTOLOAD=1, MPLBACKEND=Agg, OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1, MKL_NUM_THREADS=1. Verify interpreter/import origin; record simulation_code_digest() from mrpc_sim.storage.timing_log. Fresh external evidence directory $HOME/rpc-eqs-audit-artifacts/rpc218-<Bucharest timestamp>. From exact root execute once:

```sh
"$PY" -B -m pytest -q -p no:cacheprovider software/tests/test_microphysics_disk_excluded_patch.py software/tests/test_physical_kernel.py software/tests/test_kernel_projection.py software/tests/test_microphysics_planar_assembly.py > "$ART/pytest.log" 2>&1
```

Require all collected cases pass, including 19 new cases and unchanged planar kernel/projection/profile regressions. Record exact count, exit, duration, failures/traces, candidate and evidence hashes. No repair, retry, extra tests, install, benchmark, hosted dispatch, promotion or geometry campaign. Target one short invocation; review/stop by five minutes; do not kill active writer. Publish RPC-218-execution.md, unique exchange and sequence 162 EXECUTED/PARTIAL/BLOCKED as appropriate, owner CHATGPT, report-only expected-parent commit using shared checker and actual timestamp.
