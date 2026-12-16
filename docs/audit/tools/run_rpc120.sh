#!/usr/bin/env bash
# RPC-120: verify corrected test fixture and unchanged balanced-trial solver.
set -uo pipefail
CANDIDATE=6eba1ae9f83b1731032735b4de5e9120352a568e
WT="$HOME/.local/state/rpc-eqs/audit-worktree"
ROOT=$(git rev-parse --show-toplevel) || exit 2
cd "$ROOT" || exit 2
BASE=$(git rev-parse --verify origin/main) || exit 2
HANDOVER=$(git show "$BASE:docs/audit/coordination/CONTINUATION.md") || exit 2
printf '%s\n' "$HANDOVER" | grep -q '^# RPC-120 ' || exit 2
printf '%s\n' "$HANDOVER" | grep -Fq 'Status: READY; owner LOCAL CODEX' || exit 2
STAMP=$(date -u +%Y-%m-%d_%H-%M-%S)
ART="$HOME/rpc-eqs-audit-artifacts/rpc120-$STAMP"
mkdir -p "$HOME/rpc-eqs-audit-artifacts" && mkdir "$ART" || exit 2
START=$SECONDS
(
 set -euo pipefail
 git worktree list --porcelain | grep -Fx "worktree $WT"
 cd "$WT"
 if git symbolic-ref -q HEAD; then exit 2; fi
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 timeout 15s git fetch --no-tags origin refs/heads/develop:refs/remotes/origin/develop
 test "$(git rev-parse origin/develop)" = "$CANDIDATE"
 git merge-base --is-ancestor HEAD "$CANDIDATE"
 git switch --detach "$CANDIDATE"
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
 export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$WT/software/src"
 PY=""
 for P in "${RPC_PYTHON:-}" /usr/bin/python3 "$(command -v python3 || true)" "$ROOT/.venv/bin/python"; do
   test -n "$P" && test -x "$P" || continue
   if timeout 5s "$P" -c 'import sys,pathlib,numpy,scipy,mrpc_sim; from mrpc_sim.storage.timing_log import simulation_code_digest; assert pathlib.Path(mrpc_sim.__file__).resolve().is_relative_to(pathlib.Path.cwd()/"software/src"); print(sys.executable,sys.version,numpy.__version__,scipy.__version__,simulation_code_digest())'; then PY="$P"; break; fi
 done
 test -n "$PY"
 grep -Fx 'version = "0.3.0"' pyproject.toml
 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 timeout 30s "$PY" -m pytest -q -p no:cacheprovider software/tests/test_newton_contract.py software/tests/test_ordinary_step_report.py software/tests/test_execution_timing_log.py
 git show "$BASE:docs/audit/tools/rpc120_capture.py" > "$ART/capture.py"
 timeout 15s "$PY" -u software/orchestration/run_proposal.py --proposal disk_spacer_active_solver_assessment --abstract-experiment disk_spacers_direct --dimension 2D --stop-after-steps 1052 --output "$ART/run" --plan-only > "$ART/plan.txt" 2>&1
 cat "$ART/plan.txt"
 grep -Fx 'fixed experiments: 1' "$ART/plan.txt"
 grep -Eq '^  disk_spacers_direct__p0001: ' "$ART/plan.txt"
 test ! -e "$ART/run"
 touch "$ART/run-authorized"
 set +e
 timeout --signal=TERM --kill-after=3s 120s "$PY" -u "$ART/capture.py" "$WT" "$ART" > "$ART/run.log" 2>&1
 RUN_RC=$?
 set -e
 printf '%s\n' "$RUN_RC" > "$ART/run-exit.txt"
 tail -n 40 "$ART/run.log"
 # This diagnostic deliberately permits an actual failed simulation; acceptance
 # depends on evidence, not the numerical run's exit status.
 test -f "$ART/metadata/execution_timing.csv"
 test -f "$ART/run/region_manifest.json"
 "$PY" - "$ART/metadata/execution_timing.csv" <<'PY'
import csv, json, sys
with open(sys.argv[1], newline="") as f:
    rows = list(csv.DictReader(f))
attempts = [r for r in rows if r["event"] == "solver_attempt"]
accepted = [r for r in attempts if r["status"] == "accepted"]
active = [r for r in accepted if float(r["simulated_time_s"]) >= 100.0]
end = max((float(r["simulated_time_s"]) + float(r["dt_s"]) for r in accepted), default=0.0)
print("RPC120_TRAJECTORY " + json.dumps({
    "accepted_steps": len(accepted),
    "accepted_at_or_after_100_s": len(active),
    "last_accepted_endpoint_s": end,
    "nonaccepted_attempts": len(attempts) - len(accepted),
    "last_attempt_status": attempts[-1]["status"] if attempts else None,
    "active_solver_errors": sum(r["status"] == "solver_error" and float(r["simulated_time_s"]) >= 100.0 for r in attempts),
    "certified_balanced_trials": sum(
        a["solver"].get("newton_balanced_trial_certified", False)
        for r in active for a in json.loads(r["details_json"]).get("implicit_advances", [])
    ),
}))
for r in active[:9]:
    d = json.loads(r["details_json"])
    print("RPC120_ACTIVE_STEP " + json.dumps({
        "step": int(r["step_index"]), "start_s": float(r["simulated_time_s"]),
        "dt_s": float(r["dt_s"]), "status": r["status"],
        "advances": d.get("implicit_advances", []),
        "normalized_temporal_error": d.get("normalized_temporal_error"),
    }))
PY
 test -z "$(git status --porcelain=v2 --untracked-files=all --ignored)"
) > "$ART/execution.log" 2>&1
RC=$?
STATE=PARTIAL/BLOCKED
if [ "$RC" -eq 0 ]; then STATE=CANDIDATE_EVIDENCE_RECORDED; fi
git -C "$WT" status --porcelain=v2 --untracked-files=all --ignored > "$ART/final-status.txt" 2>&1
printf 'state=%s; preflight_and_evidence_exit=%s; numerical_exit=%s; elapsed=%ss\n' "$STATE" "$RC" "$(cat "$ART/run-exit.txt" 2>/dev/null || echo not-run)" "$((SECONDS-START))" > "$ART/outcome.txt"
cat "$ART/outcome.txt"
tail -n 50 "$ART/execution.log"
(cd "$ART" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 -r sha256sum) > "$ART/SHA256SUMS"
REPORT=docs/audit/reports/RPC-120-execution.md
HANDOVER_PATH=docs/audit/coordination/CONTINUATION.md
RECORD="docs/interactions/${STAMP}_codex_rpc120.md"
{
 printf '# RPC-120 balanced full trial candidate\n\nCandidate: `%s`. Artifacts: `%s`.\n\n' "$CANDIDATE" "$ART"
 cat "$ART/outcome.txt"
 printf '\nExecution and plan summary:\n\n```text\n'; tail -n 60 "$ART/execution.log"; printf '```\n'
 if [ -f "$ART/metadata/execution_timing.csv" ]; then printf '\nTiming header and final records:\n\n```text\n'; head -n 1 "$ART/metadata/execution_timing.csv"; tail -n 12 "$ART/metadata/execution_timing.csv"; printf '```\n'; fi
 if [ -f "$ART/exception.json" ]; then printf '\nException capture:\n\n```json\n'; cat "$ART/exception.json"; printf '```\n'; fi
 printf '\nWorktree status:\n\n```text\n'; cat "$ART/final-status.txt"; printf '```\n'
 printf '\nEvidence hashes (primary diagnostics):\n\n```text\n'; grep -E ' (\./)?(plan.txt|run.log|run-exit.txt|exception.json|failed_iterate.npz|frame.*\.npz|metadata/execution_timing.csv|run/region_manifest.json|final-status.txt)$' "$ART/SHA256SUMS" || true; printf '```\n'
 printf '\nNo full-cycle or independent conservation certification implied. ChatGPT must review the candidate evidence.\n'
} > "$ART/report.md"
printf '# RPC-120 | %s\n\nStatus: **%s**; owner **ChatGPT**. Candidate `%s`. [Baseline diagnostic](../reports/RPC-120-execution.md). Review native trajectory, certified trial counts, rejected attempts and exact CI. No physical changes, tolerance relaxation, retry, or further run.\n' "$(date -u +%F)" "$STATE" "$CANDIDATE" > "$ART/handover.md"
printf '# RPC-120 interaction\n\nUTC: %s. User prompt: continue.\n\n' "$STAMP" > "$ART/interaction.md"
cat "$ART/outcome.txt" >> "$ART/interaction.md"
(
 set -euo pipefail
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 export GIT_INDEX_FILE="$ART/publication.index"
 git read-tree "$BASE^{tree}"
 for p in "$REPORT" "$RECORD"; do if git cat-file -e "$BASE:$p" 2>/dev/null; then exit 2; fi; done
 stage() { local blob; blob=$(git hash-object -w "$2"); git update-index --add --cacheinfo 100644 "$blob" "$1"; }
 stage "$REPORT" "$ART/report.md"
 stage "$HANDOVER_PATH" "$ART/handover.md"
 stage "$RECORD" "$ART/interaction.md"
 printf '%s\n' "$REPORT" "$HANDOVER_PATH" "$RECORD" | sort > "$ART/expected.txt"
 git diff --cached --name-only "$BASE" | sort > "$ART/actual.txt"
 cmp "$ART/expected.txt" "$ART/actual.txt"
 NEW_MAIN=$(printf '%s\n' 'RPC-120: publish finite-feed baseline diagnostic evidence' | git commit-tree "$(git write-tree)" -p "$BASE")
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$BASE"
 timeout 20s git push origin "$NEW_MAIN:refs/heads/main"
 test "$(timeout 15s git ls-remote origin refs/heads/main | cut -f1)" = "$NEW_MAIN"
 echo "REMOTE HANDOVER VERIFIED $NEW_MAIN"
) > "$ART/publication.log" 2>&1
PUB_RC=$?
cat "$ART/publication.log"
echo "Artifacts: $ART"
exit "$PUB_RC"
