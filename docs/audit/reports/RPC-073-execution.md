# RPC-073 local verification

## Checkpoint and worktree

- Starting worktree commit and tested commit: `cd9fddd8f5fda2857a2d779dbddce2f920bcfba0`; baseline/evidence commit: `b26306394312b6f4598f7a95a12dba1198030e14`; branch `audit/scientific-transparency`, PR #35. Baseline main: `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained at the tested commit through local validation.
- Reused the sole registered detached audit worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`; main checkout and both stashes were preserved. At start it was clean apart from ignored `.pytest_cache/` and Python `__pycache__/` directories, with no scientific outputs. Its origin/common Git directory and registration were verified; RPC-072 evidence was present before switching. No worktree was created.
- Existing venv Python 3.10.12. All preflights confirmed absolute `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside the reusable worktree, with `MPLBACKEND=Agg`. Both tested revisions had 234 tracked config files and 37 tracked data/resource files. Baseline digest: `12097fd7d01abda86fee95fe4a732825924c5772bfb89e5817afafc47d824c4c`. New digest, matching preflight and full preflight: `e0da8a2fbc911248c813bc1f41cf67510113724c00f69486e9558e95f7775a18`.

## Plan preservation and tests

- Ran the same committed `plan_input_snapshot.py` at the same absolute worktree path on baseline and tested revisions. `plan_before.log` and `plan_after.log` were each 2,998,205 bytes with identical SHA-256 `542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7`. The comparison passed: **29 proposals, 337 2D points, 208 3D points; byte-identical plan inputs**. The snapshot covers point manifests, parameters, stop/recording policies, and schedules; numerical policy is intentionally excluded because this packet corrects its extraction.
- Compile exited 0. Focused command exited 0: **123 passed in 17.68 s**. Full suite exited 0: **574 passed, 4 warnings in 104.39 s**. The four known `ChargeClosureDomainWarning`s are endpoint extensions for the 2 mm gap in the Abbrescia direct-plateau test cases. No simulation ran; no source, test, config, or data files were changed locally.
- Exact-checkpoint push run `48566655517` and PR run `48566670360` both succeeded. PR #35 was open, draft, and mergeable at inspection. No packet deviations or retries.

## Commands

Executed in one shell with each invocation explicitly setting `PYTHONPATH="$WT/software/src"` and `MPLBACKEND=Agg`; raw stdout/stderr were redirected to files under the artifact directory and exact exit codes recorded. Commands included:

```bash
git show "$SHA:software/tests/plan_input_snapshot.py" >"$ART/plan_input_snapshot.py"
git switch --detach b26306394312b6f4598f7a95a12dba1198030e14
"$PY" -c 'import sys, os, mrpc_sim, mrpc_analysis; from mrpc_sim.shared.resources import project_configs_root; from mrpc_sim.storage.timing_log import simulation_code_digest; print(sys.executable, os.environ["PYTHONPATH"], os.environ["MPLBACKEND"], mrpc_sim.__file__, mrpc_analysis.__file__, project_configs_root(), simulation_code_digest(), sep="\n")'
timeout 180 "$PY" "$ART/plan_input_snapshot.py" "$WT"
git switch --detach cd9fddd8f5fda2857a2d779dbddce2f920bcfba0
"$PY" -c 'import sys, os, mrpc_sim, mrpc_analysis; from mrpc_sim.shared.resources import project_configs_root; from mrpc_sim.storage.timing_log import simulation_code_digest; print(sys.executable, os.environ["PYTHONPATH"], os.environ["MPLBACKEND"], mrpc_sim.__file__, mrpc_analysis.__file__, project_configs_root(), simulation_code_digest(), sep="\n")'
timeout 180 "$PY" "$ART/plan_input_snapshot.py" "$WT"
"$PY" -c 'import json,sys,collections; from pathlib import Path; a,b=(Path(p).read_bytes() for p in sys.argv[1:]); assert a==b, "resolved plan inputs changed"; p=json.loads(a); c=collections.Counter(q["dimension"] for v in p.values() for q in v["points"]); assert len(p)==29 and c=={"2D":337,"3D":208}; print(len(p), dict(c), "byte-identical plan inputs")' "$ART/plan_before.log" "$ART/plan_after.log"
"$PY" -m compileall -q software/src/mrpc_sim software/tests/test_configuration_integrity.py
timeout 180 "$PY" -m pytest -q software/tests/test_configuration_integrity.py software/tests/test_audit_correctness.py software/tests/test_adaptive_time_accuracy.py software/tests/test_point_configuration_guard.py software/tests/test_abbrescia_direct_proposal.py software/tests/test_publication_proposal_geometry.py software/tests/test_proposal_execution_order.py software/tests/test_proposal_result_store.py
timeout 600 "$PY" -m pytest -q software/tests
```

The logger wrote and displayed retained logs after saving each exact exit code. The remote head was fetched and confirmed unchanged before switching to the tested revision and immediately before the full suite.

## Retained artifacts

Artifacts are outside Git at `/home/csoneira/rpc-eqs-audit-artifacts/rpc073-cd9fddd8f5fda2857a2d779dbddce2f920bcfba0/`:

| Artifact | SHA-256 |
| --- | --- |
| `baseline_preflight.log` | `2c97a81ccbe8bffaba0e17f7141596c4171df584a411d99f08f0f11eeacecdec` |
| `preflight.log`, `full_preflight.log` (identical) | `02f6ad707f95b22f61219e7ddfc9fac58ae8538927bf1049b583b1d80dc3b12b` |
| `plan_before.log`, `plan_after.log` (identical) | `542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7` |
| `plan_compare.log` | `282a7c82fb9a5936aaa18e554083a920f0c7f172c0c3e1fc4ccb9b9c582627a7` |
| `compile.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `focused.log` | `7a90c7db6dbad2115d2124f7574adda4db74057b43f6a88dea0fb48beb2fb345` |
| `full.log` | `fdc122f024d0018102293a928d0db754db2c9b77eb97ad81cc770f5de1ace2f6` |
| `plan_input_snapshot.py` | `0401acd39fcb8668d290843bae271ecc4e5979dd4ad5f49e6a7e4bc1b50b7c53` |

All nine `.exit` files contain `0` and have SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`.

Packet status: **EXECUTED**. Next responsible agent: **CHATGPT** to review RPC-073 evidence and continue nested configuration validation.
