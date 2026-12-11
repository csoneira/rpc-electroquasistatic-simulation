# RPC-076 local verification

## Checkpoint and environment

- Starting and tested commit `fa673459443dfa16375fac9bb846582eb50d316f`; parent/evidence `f4c2613ab01440d37b5e3403ae9f997dcc023178`; branch `audit/scientific-transparency`, PR #35. Baseline main `3b7fdd6ea65935524d3b2923e73ba4e0183a125e`. Remote audit head remained unchanged through validation.
- Used the sole registered detached worktree `/home/csoneira/.local/state/rpc-eqs/audit-worktree`; it was clean of tracked/untracked files, with ignored files only `.pytest_cache/` and Python `__pycache__/`. Existing venv Python 3.10.12; `PYTHONPATH`, `mrpc_sim`, `mrpc_analysis`, and `configs/` resolved inside this worktree with `MPLBACKEND=Agg`. Verified 234 tracked config files and 37 tracked data/resource files.
- Accepted RPC-075 artifacts were hash-verified before use. Baseline digest: `38ffafb245b310b662d5f095f39f45497bf616071620c4ffd9a3ca326a828418`. New implementation digest: `3f15854dffafd679b963c76f264ef877344cd9a5597ad846fe90a7b56ad89719`; it differs from baseline and matched both new preflights.

## Plan comparison and tests

- Reused accepted RPC-075 `plan_after.log` read-only and ran the same `plan_input_snapshot.py` at the same absolute worktree path. Both snapshots were 2,998,205 bytes with identical SHA-256 `542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7`. The comparison passed: **29 proposals, 337 2D and 208 3D points**.
- Compile exited 0. Focused suite exited 0: **115 passed in 15.27 s**. Full suite exited 0: **609 passed, 4 warnings in 101.38 s**. The four known `ChargeClosureDomainWarning`s are endpoint extensions for the 2 mm gap in the Abbrescia direct-plateau test cases. No simulation ran; no source, test, config, or data files were changed locally.
- Exact-checkpoint push run `48732918912` and PR run `48732928436` both succeeded. PR #35 remained open, draft, and mergeable at inspection. No retries or deviations.

## Commands

All commands ran in one shell with each invocation explicitly setting `PYTHONPATH="$WT/software/src"` and `MPLBACKEND=Agg`, using a logger that saved stdout/stderr and the exact exit code before displaying output. The accepted snapshot and script were hash-verified; the new script was copied from the tested commit and byte-compared with the accepted script. Executed checks included:

```bash
git switch --detach "$HEAD_SHA"
timeout 180 "$PY" "$ART/plan_input_snapshot.py" "$WT"
"$PY" -c 'import json,sys,collections; from pathlib import Path; a,b=(Path(p).read_bytes() for p in sys.argv[1:]); assert a==b, "resolved plan inputs changed"; p=json.loads(a); c=collections.Counter(q["dimension"] for v in p.values() for q in v["points"]); assert len(p)==29 and c=={"2D":337,"3D":208}; print(len(p), dict(c), "byte-identical plan inputs")' "$PREV/plan_after.log" "$ART/plan_after.log"
"$PY" -m compileall -q software/src/mrpc_sim software/tests/test_configuration_provenance.py
timeout 180 "$PY" -m pytest -q software/tests/test_configuration_provenance.py software/tests/test_configuration_integrity.py software/tests/test_audit_correctness.py software/tests/test_publication_proposal_geometry.py software/tests/test_abbrescia_direct_proposal.py software/tests/test_proposal_execution_order.py software/tests/test_proposal_result_store.py software/tests/test_effective_newton_policy.py
timeout 600 "$PY" -m pytest -q software/tests
```

Both preflight logs also recorded the actual interpreter, import origins, config root, and code digest. Digest comparison passed. The remote head was fetched and verified unchanged before the full suite.

## Retained artifacts

Logs are outside Git at `/home/csoneira/rpc-eqs-audit-artifacts/rpc076-fa673459443dfa16375fac9bb846582eb50d316f/`:

| Artifact | SHA-256 |
| --- | --- |
| `retained_baseline.log` | `82bc0eee5eb57d4d13c7758e3d58e572d4a465fb911ef524f3019f76342afa6c` |
| `preflight.log`, `full_preflight.log` (identical) | `1dfb2a27dbfef897626c1341638ba273cf6d660c33f55abb7805e2b24422a6b5` |
| `plan_after.log` | `542ed1a2e42ddc56fa4e57a35227ee7c5edbed49bf3372d283cdff854acba0c7` |
| `plan_compare.log` | `282a7c82fb9a5936aaa18e554083a920f0c7f172c0c3e1fc4ccb9b9c582627a7` |
| `compile.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `focused.log` | `2d9c217fa148eb7414b7e0b4919c9f1e38e99ca3ae8d347061a91a588542e7e4` |
| `full.log` | `2615ef620ce02c217c643b074b554721c228af10573b8b5d69945b49d9d774d2` |
| `digest_compare.log` | `66cabddfdacf3d71e32ea6cea7f2bf9df7002c299f9a41ae6e1e489b701ced2c` |
| `plan_input_snapshot.py` | `0401acd39fcb8668d290843bae271ecc4e5979dd4ad5f49e6a7e4bc1b50b7c53` |

All nine `.exit` files contain `0` and have SHA-256 `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`.

Packet status: **EXECUTED**. Next owner: **CHATGPT** to review evidence, then lead integrated numerical equivalence and final acceptance review.
