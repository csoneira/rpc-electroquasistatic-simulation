# RPC-062 local verification

## Checkpoint and environment

- Tested commit `3d830474392880dae63e18e464b842292b7ed00d`, parent `4116f0762faaeba781ba358fe84b3b3377578277`, branch `audit/scientific-transparency`, PR #35. Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged at the checkpoint during the local run. A new clean detached worktree was used at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc062`; previous dirty audit worktree, main checkout, and stashes were preserved.
- Existing venv Python 3.10.12. Preflight confirmed `PYTHONPATH` and both package imports resolved inside the isolated worktree; `MPLBACKEND=Agg`; config root `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc062/configs`; 234 tracked config files and 37 tracked data/resource files. Source digest: `661c32aa70ae0bb01c1701791234fd05c43ef9651482c917aaa27dc131f081b0`.
- Compile command exited 0. Focused command exited 1: **136 passed, 2 failed in 15.90 s**. Both failures are `NameError: name 'report' is not defined` in `test_split_backend_recovers_extreme_weak_edge`, parameterized for 2D and 3D, at `software/tests/test_split_capacitive_jump.py:110`. The same failure is present in push and PR CI. The conditional full local suite and second preflight were not run because focused tests failed. No retry or repair was made.
- Push run `48508694394` and PR run `48508701323` both failed. Their full suites report **521 passed, 2 failed, 4 warnings** (42.58 s push; 40.63 s PR). Both identify the same undefined `report` test variable. Four warnings are the known `ChargeClosureDomainWarning` endpoint extensions for the 2 mm gap in Abbrescia direct-plateau test cases.
- No simulation ran and no repository source, test, config, or data files were changed locally.

## Commands and outcomes

Executed in one shell, from a newly created detached worktree. Every recorded command used `env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg`, redirected raw stdout and stderr directly to its artifact log, captured the exact exit code, then displayed that saved log:

```bash
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg "$PY" -c 'import sys, os, mrpc_sim, mrpc_analysis; from mrpc_sim.shared.resources import project_configs_root; from mrpc_sim.storage.timing_log import simulation_code_digest; print(sys.executable, os.environ["PYTHONPATH"], os.environ["MPLBACKEND"], mrpc_sim.__file__, mrpc_analysis.__file__, project_configs_root(), simulation_code_digest(), sep="\n")' >"$ART/preflight.log" 2>&1
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg "$PY" -m compileall -q software/src/mrpc_sim software/tests/test_boundary_state_report.py >"$ART/compile.log" 2>&1
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg timeout 180 "$PY" -m pytest -q software/tests/test_boundary_state_report.py software/tests/test_electrostatic_initialization.py software/tests/test_capacitive_jump_certificate.py software/tests/test_split_capacitive_jump.py software/tests/test_abbrescia_hv_startup.py software/tests/test_audit_correctness.py >"$ART/focused.log" 2>&1
```

The full-suite command was intentionally not run after the focused failure, per RPC-062's conditional instructions. No source or test repairs were attempted.

## Retained artifacts

Raw logs and exact exit files are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc062-3d830474392880dae63e18e464b842292b7ed00d/`:

- `preflight.log` SHA-256 `b6473f50603ff68a5d99eb8187e5608b68c68792d42c7442bfdbb1e51619c034`; `preflight.exit` is `0`
- `compile.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; `compile.exit` is `0`
- `focused.log` SHA-256 `79947d5fbeb0a7fd5313400565b36943737b3017d87c2f799d66637a0c90ab61`; `focused.exit` is `1`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review and correct the test defect, then issue the next authorized packet. Local Codex made no repairs.
