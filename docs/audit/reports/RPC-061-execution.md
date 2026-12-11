# RPC-061 local verification

## Checkpoint and environment

- Tested commit: `66fe1309d564ad56d879e3a6554139b73ad4af3c`, parent `0d9c65518442cd41f743b40d533641183ea7e50e`, branch `audit/scientific-transparency`, PR #35. Baseline `main`: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. The remote branch was unchanged at preflight, before the full suite, and before handover. Validation used a clean detached worktree at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc061`; the older audit worktree with existing staged/user changes was left intact.
- Existing venv Python 3.10.12: `/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.venv/bin/python`. Preflight imports resolved `mrpc_sim` and `mrpc_analysis` under the tested worktree; `project_configs_root()` resolved to its `configs/` (234 tracked config files). There were 37 tracked data/resource files. Source digest: `f1dc6e3bbae303f3a0df607d3b1e9913d2abec669016413b9a92d39856e263ab`.
- `compileall` exited 0. Focused command exited 0: **55 passed**. Full-suite command exited 0: **515 passed, 4 warnings in 113.42 s**. Four warnings were `ChargeClosureDomainWarning` endpoint extensions for the 2 mm gap in Abbrescia direct-plateau test cases. No simulation ran; no repository source, test, config, or data files were changed locally.

## Commands and outcomes

Preflight, compile, and focused commands ran from `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc061`:

```bash
ROOT=/home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation
WT=/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc061
PY="$ROOT/.venv/bin/python"
cd "$WT"
export PYTHONPATH="$WT/software/src" MPLBACKEND=Agg
"$PY" -c 'import sys, mrpc_sim, mrpc_analysis; from mrpc_sim.shared.resources import project_configs_root; from mrpc_sim.storage.timing_log import simulation_code_digest; print(sys.executable, mrpc_sim.__file__, mrpc_analysis.__file__, project_configs_root(), simulation_code_digest(), sep="\n")'
"$PY" -m compileall -q software/src/mrpc_sim software/tests/test_ordinary_step_report.py
timeout 180 "$PY" -m pytest -q software/tests/test_ordinary_step_report.py software/tests/test_linear_solver.py software/tests/test_newton_contract.py software/tests/test_cached_linear_contract.py software/tests/test_adaptive_time_accuracy.py software/tests/test_simulation_analysis_architecture.py software/tests/test_split_execution_diagnostics.py
```

The focused command used the prescribed environment. The actual full-suite invocation, launched separately from the worktree directory, was:

```bash
timeout 600 /home/csoneira/REPOSITORIES/rpc-electroquasistatic-simulation/.venv/bin/python -m pytest -q software/tests
```

That shell omitted explicit `PYTHONPATH` and `MPLBACKEND` exports; this deviation is recorded rather than hidden. `pyproject.toml` sets pytest `pythonpath = ["software/src"]`, and the warning traceback resolved to the tested worktree's source tree. The run completed successfully. No retry was made. The full raw terminal stream was not retained by the command wrapper; `full.log` preserves the actual command, observed summary, exit status, warning class, and this limitation.

For exact tested commit `66fe130`, push run `48505957840` and PR run `48505964589` both succeeded. Their jobs independently reported **515 passed, 4 warnings** (52.77 s push; 39.65 s PR).

## Retained artifacts

Artifacts are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc061-66fe130-20261210/`:

- `preflight.log` SHA-256 `be5bbefaf12eb4b508d26f5e4354762ba6975b8e441a6988eacc68a41222e6f4`
- `compile.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; `compile.exit` is `0`
- `focused.log` SHA-256 `7fc3810de778d6c193f513b965cf713700d80f167d55c52f9dfb3491320e01dc`; `focused.exit` is `0`
- `full.log` SHA-256 `e43a18b47e24c06f6e92d605d6712a1f425e759b604d5394079ddf772ee54f4e`; `full.exit` is `0`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review evidence, then inspect operation/initialization and broader backend contracts.
