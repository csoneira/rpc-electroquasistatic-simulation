# RPC-075 local verification

## Checkpoint and environment

- Starting and tested commit `cd02f7408caa19c0d56d27c14c087bc18f33966e`; parent/evidence `9afdf8c83e6a9417cc35308bf0108857c2accd3f`; branch `audit/scientific-transparency`, PR #35. Baseline main `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through validation.
- Used the sole registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`; it was clean of tracked/untracked files, with ignored files only `.pytest_cache/` and Python `__pycache__/`. Existing venv Python 3.10.12; `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside this worktree with `MPLBACKEND=Agg`. Verified 234 tracked config files and 37 tracked data/resource files.
- Accepted RPC-074 snapshot hashes were verified before use. Baseline digest: `c9f83150bbc952a6ff5e8d64c5683f49055386dff0306cb38d6b412baa95760d`. New implementation digest: `38ffafb245b310b662d5f095f39f45497bf616071620c4ffd9a3ca326a828418`; both new preflights matched, and it differs from baseline.

## Plan comparison and tests

- Reused accepted `rpc074-recovery-.../plan_after.log` read-only and ran the same `plan_input_snapshot.py` at the same absolute worktree path. Both snapshots were 2,998,205 bytes with identical SHA-256 `542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7`. The comparison passed: **29 proposals, 337 2D and 208 3D points**.
- Compile exited 0. Focused suite exited 0: **54 passed in 17.85 s**. Full suite exited 0: **604 passed, 4 warnings in 125.99 s**. The four known `ChargeClosureDomainWarning`s are endpoint extensions for the 2 mm gap in the Abbrescia direct-plateau test cases. No simulation ran; no source, test, config, or data files were changed locally.
- Exact-checkpoint push run `48583371896` and PR run `48583397389` both succeeded. PR #35 remained open, draft, and mergeable at inspection. No retries or deviations.

## Commands

All commands ran in one shell with each invocation explicitly setting `PYTHONPATH="$WT/software/src"` and `MPLBACKEND=Agg`, using a logger that saved stdout/stderr and the exact exit code before displaying output. The accepted snapshot and script were hash-verified; the new script was copied from the tested commit and byte-compared with the accepted script. Executed checks included:

```bash
git switch --detach "$HEAD_SHA"
timeout 180 "$PY" "$ART/plan_input_snapshot.py" "$WT"
"$PY" -c 'import json,sys,collections; from pathlib import Path; a,b=(Path(p).read_bytes() for p in sys.argv[1:]); assert a==b, "resolved plan inputs changed"; p=json.loads(a); c=collections.Counter(q["dimension"] for v in p.values() for q in v["points"]); assert len(p)==29 and c=={"2D":337,"3D":208}; print(len(p), dict(c), "byte-identical plan inputs")' "$PREV/plan_after.log" "$ART/plan_after.log"
"$PY" -m compileall -q software/src/mrpc_sim software/tests/test_mesh_configuration_keys.py
timeout 180 "$PY" -m pytest -q software/tests/test_mesh_configuration_keys.py software/tests/test_configuration_integrity.py software/tests/test_publication_proposal_geometry.py software/tests/test_world_architecture.py software/tests/test_world_polygon_geometry.py software/tests/test_planar_eqs_verification.py software/tests/test_point_configuration_guard.py software/tests/test_abbrescia_direct_proposal.py
timeout 600 "$PY" -m pytest -q software/tests
```

Both preflight logs also recorded the actual interpreter, import origins, config root, and code digest. Digest comparison passed. The remote head was fetched and verified unchanged before the full suite.

## Retained artifacts

Logs are outside Git at `/home/csoneira/rpc-eqs-audit-artifacts/rpc075-cd02f7408caa19c0d56d27c14c087bc18f33966e/`:

| Artifact | SHA-256 |
| --- | --- |
| `retained_baseline.log` | `c259a1f89fe08617607bec07ea7a9314a89e60e5f99d5eff2e98289776bdd8bf` |
| `preflight.log`, `full_preflight.log` (identical) | `6296f90ffa7e0de3e74df77feaa8895d25573387efcf110119630db03bb013c4` |
| `plan_after.log` | `542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7` |
| `plan_compare.log` | `282a7c82fb9a5936aaa18e554083a920f0c7f172c0c3e1fc4ccb9b9c582627a7` |
| `compile.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `focused.log` | `ee797e2118f6cef1a17634574ef10d41e8329e6c1faa809402b5f5b1cd731e51` |
| `full.log` | `30577c7da988a521914451b1c17051354ba5275a5f2e2106f38ade1e82ce41ed` |
| `digest_compare.log` | `aadf2ba4cad149dafd44266d820c808cde9d9dcab04854cbd8cfe607d7b759d8` |
| `plan_input_snapshot.py` | `0401acd39fcb8668d290843bae271ecc4e5979dd4ad5f49e6a7e4bc1b50b7c53` |

All nine `.exit` files contain `0` and have SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`.

Packet status: **EXECUTED**. Next owner: **CHATGPT** to review evidence, then lead inheritance provenance and integrated numerical equivalence.
