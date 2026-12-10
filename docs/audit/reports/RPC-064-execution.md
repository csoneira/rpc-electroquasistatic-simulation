# RPC-064 local verification

## Checkpoint and environment

- Tested commit `af8deb7dfd7db79680471f399d39af8f4294cc0d`, parent `bcc72f59a705bd1f728fb038bc51f38dc87c8ef2`, branch `audit/scientific-transparency`, PR #35 (open, draft, mergeable). Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through validation. A new clean detached worktree at `/home/csoneira/REPOSITORIES/rpc-eqs-transparency-rpc064` was used; prior worktrees, main checkout, and stashes were preserved.
- Existing venv Python 3.10.12. Both preflights confirmed `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside the worktree, with `MPLBACKEND=Agg`. There were 234 tracked config files and 37 tracked data/resource files. New simulation source digest: `25c2da85f8eb7d12933cb4eb512406e27a8f162312007e8b77005332555aff63`; both preflights matched, and it differs from RPC-063's `661c32aa70ae0bb01c1701791234fd05c43ef9651482c917aaa27dc131f081b0` as expected.
- Compile exited 0. Focused suite exited 0: **146 passed in 14.07 s**. Conditional full suite exited 0: **527 passed, 4 warnings in 118.62 s**. Four warnings are `ChargeClosureDomainWarning` endpoint extensions for the 2 mm gap in Abbrescia direct-plateau test cases. No simulation ran; no local source, test, config, or data files were changed.
- Exact-checkpoint push run `48517458446` and PR run `48517470820` both succeeded. They reported **527 passed, 4 warnings** in 31.51 s and 59.34 s, respectively.

## Commands and outcomes

Executed in one shell after creating the new worktree. Each command used the following logger, which redirected raw stdout and stderr, recorded its exit status, and then displayed the saved log:

```bash
env PYTHONPATH="$WT/software/src" MPLBACKEND=Agg "$@" >"$ART/$name.log" 2>&1
rc=$?
printf '%s\n' "$rc" >"$ART/$name.exit"
cat "$ART/$name.log"
```

The commands passed to the logger were:

```bash
"$PY" -c 'import sys, os, mrpc_sim, mrpc_analysis; from mrpc_sim.shared.resources import project_configs_root; from mrpc_sim.storage.timing_log import simulation_code_digest; print(sys.executable, os.environ["PYTHONPATH"], os.environ["MPLBACKEND"], mrpc_sim.__file__, mrpc_analysis.__file__, project_configs_root(), simulation_code_digest(), sep="\n")'
"$PY" -m compileall -q software/src/mrpc_sim software/src/mrpc_analysis software/benchmarks/performance.py software/tests/test_spatial_backend_contract.py
timeout 180 "$PY" -m pytest -q software/tests/test_spatial_backend_contract.py software/tests/test_audit_correctness.py software/tests/test_split_eqs.py software/tests/test_split_adaptive_field_excursions.py software/tests/test_hv_reaction_currents.py software/tests/test_simulation_analysis_architecture.py software/tests/test_active_solver_analysis_state.py
timeout 600 "$PY" -m pytest -q software/tests
```

The preflight ran before compile, then repeated after the focused pass and an unchanged-remote check immediately before the full suite. No retries were made and no output was reconstructed.

## Retained artifacts

Artifacts are outside the repository at `/home/csoneira/rpc-eqs-audit-artifacts/rpc064-af8deb7dfd7db79680471f399d39af8f4294cc0d/`:

- `preflight.log` and `full_preflight.log` SHA-256 `d71b46e3e38f9fb9f4b4113cbf016b51d9bf4267346c88b4b1aa6c0113de2e10`; both exit `0`
- `compile.log` SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; exit `0`
- `focused.log` SHA-256 `9c0da812d82ea82b86b87b12af5fcb9f3dc68862548605b784497808e2302df7`; exit `0`
- `full.log` SHA-256 `e56390d453efd4e51886f58156dd5bcc301ee9d82369aad6c070b138590eeea2`; exit `0`
- Each corresponding `.exit` file SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review evidence, then inspect nominal boundary, flux/deposition current, and source Jacobian contracts.
