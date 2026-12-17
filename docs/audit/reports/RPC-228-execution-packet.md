# RPC-228 — atomic v0.5.0 metadata and genuine Example 01 reference (G2/G3)

Owner CODEX. Dispatch only from live handover #181 READY. Exact BASE = fetched develop publishing packet, parent 2f45d37c4828bfec7abe41b5ba08bcb4c242db2a. [Review](RPC-227-review.md); [release plan](../../release/V050_CONVERGENCE.md). User-directed release preparation, feature freeze. Docs/audit driver only at dispatch. No test, solver, config, closure CSV, numerical tolerance or workflow change. Authorized product changes by Codex: exactly version 0.4.0 -> 0.5.0 in pyproject.toml and the six managed Example 01 reference files (only changed bytes) plus docs/manual/example-01.md. One genuine simulation and unchanged relocated regression; no additional full suite yet.

## Preflight and versioned producing commit

Use registered clean detached audit worktree, preserve principal checkout/stashes; fetch without pruning. Require actual origin/develop BASE, owner/sequence and parent, previous worktree ancestor. Set PY=/usr/bin/python3 (3.10.12), PYTHONDONTWRITEBYTECODE=1, PYTHONPATH to absolute worktree software/src, PYTEST_DISABLE_PLUGIN_AUTOLOAD=1, MPLBACKEND=Agg, OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1, MKL_NUM_THREADS=1. Fresh external evidence directory ART under $HOME/rpc-eqs-audit-artifacts/rpc228-<Bucharest timestamp>. Record environment/import origin/commands, confirm 0.4.0 and explicit/default digest bb810e7d12106cb820fce56621fcdc17036794ac82982d01a9031bc50b29622a. Require stable v0.4.0^{commit} = 590f34362e1714c8fc4c6d3914689ab5237ec5ae; no changes to any six baseline reference blobs. Verify source/config/tests identical to frozen RPC-227 candidate. Verify clean tracked/untracked/ignored state. Do not edit checked-out tracked files.

Create a real local version-only commit from BASE via a separate external GIT_INDEX_FILE (established RPC-150 procedure), never push version alone. From registered worktree:
```bash
git show "$BASE:pyproject.toml" > "$ART/pyproject-before.toml"
test "$(grep -Fxc 'version = "0.4.0"' "$ART/pyproject-before.toml")" = 1
sed 's/^version = "0\.4\.0"$/version = "0.5.0"/' "$ART/pyproject-before.toml" > "$ART/pyproject-after.toml"
VERSIONED=$(
  export GIT_INDEX_FILE="$ART/version.index"
  git read-tree "$BASE^{tree}"
  blob=$(git hash-object -w "$ART/pyproject-after.toml")
  git update-index --add --cacheinfo 100644 "$blob" pyproject.toml
  test "$(git diff --cached --name-only "$BASE")" = pyproject.toml || exit 2
  tree=$(git write-tree)
  printf '%s\n' 'Prepare v0.5.0 package metadata' | git commit-tree "$tree" -p "$BASE"
)
test "$(git rev-parse "$VERSIONED^")" = "$BASE"
test "$(git diff --name-only "$BASE" "$VERSIONED")" = pyproject.toml
git switch --detach "$VERSIONED"
test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
printf '%s\n' "$VERSIONED" > "$ART/versioned-commit.txt"
"$PY" -B -c 'from mrpc_sim.storage.timing_log import simulation_code_digest; print(simulation_code_digest())' > "$ART/versioned-digest.txt"
git show "$BASE:docs/manual/example-01.md" > "$ART/manual-before.md"
```

## Genuine reference

Run once from the exact versioned checkout:
```bash
"$PY" -B -u docs/audit/tools/rpc228_reference.py "$PWD" "$ART" > "$ART/run.log" 2>&1
```
Driver adapted from RPC-150: independently hash Git input blobs; require only pyproject changed, default/explicit digest agrees, exact source bytes. Verify all six old reference hashes against stable Git bytes and manifest producer/payload hashes. Run unchanged actual CLI in fresh external output (90 s simulation bound). Require same resolved point, operation schedule, applied events, recording policy, initial source, solver settings, completion at 200 s. Compare all four NPZ payloads, exact keys/shapes/dtypes, unchanged RPC-150 comparison gates (potential absolute 1e-8 V, max_gap_field_change_fraction 1e-12, others exact), 514 states and ten exact snapshots, central history field difference <=1e-6 kV/cm and all ten displayed table entries unchanged. Run existing relocated reference regression function against genuine staged store without altering its assertions, require primitive hashes unchanged. Verify actual manifest revision/digest and six new managed hashes. Driver produces shutdown_summary.json, reference-approved marker and manual-after.md on success. Any difference outside approved gates: preserve exact evidence, no repairs or weakened checks. Default aggregate 300 s, no duplicate execution or kill of active writer at review point.

## Publication

Restore registered worktree clean detached to BASE (only if current exact expected versioned head and clean; otherwise preserve and report). Record full report, producing revision/digest, all six old/new hashes, primitive comparisons, exact reproduction status, actual endpoint, counts, central comparison, strict test, command/environment/duration/exits and artifact SHA-256. On success with reference-approved marker only, publish atomically using separate external GIT_INDEX_FILE: read BASE tree, stage exact pyproject-after.toml and six ART/reference files into results/example_01_rpc_irradiation/reference/, plus ART/manual-after.md at docs/manual/example-01.md and report/handover/interaction. Retain only managed files, no telemetry/analysis. Report commit parent VERSIONED (which is child of BASE); verify cumulative paths (pyproject, changed subset of six files, manual, three coordination docs), no other changes; verify reference payload hashes against staged bytes, source/config/tests unchanged. If failure publish report-only child of BASE with no metadata/reference/manual changes. Use shared handover checker on proposed tree, expected_base BASE, sequence 182 EXECUTED/PARTIAL/BLOCKED as appropriate, owner CHATGPT, packet RPC-228 and report RPC-228-execution.md, unique exchange in docs/interactions. Confirm remote still BASE, nonforce fast-forward once, verify actual remote. Do not promote test/main, tag, dispatch hosted CI, change tolerances or launch other simulations. ChatGPT independently reviews G2/G3 and next promotion gates.
