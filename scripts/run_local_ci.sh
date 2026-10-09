#!/usr/bin/env bash
set -euo pipefail

# Local replacement for the GitHub-hosted regression gates.
# Run from anywhere inside a checkout with:
#   bash scripts/run_local_ci.sh
#
# The command intentionally mirrors the executable portions of:
#   - Physical FAST regression
#   - Spacer K width sensitivity
#   - Long-time bulk leakage probe
#   - Mondal 2022 GIF++ validation
#   - Abbrescia 2024 ECOGas validation
#
# It fails on the first real regression and restores configs/default.json even
# if the K-width gate fails or the process is interrupted.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PYTHON="${PYTHON:-python}"
export MPLBACKEND="${MPLBACKEND:-Agg}"
export PYTHONUNBUFFERED="${PYTHONUNBUFFERED:-1}"

TMP_ROOT="${MRPC_LOCAL_CI_TMP:-$ROOT/.local-ci-tmp}"
PHYSICAL_FAST_OUT="$TMP_ROOT/mrpc-physical-fast"
LONG_TIME_OUT="$TMP_ROOT/long_time"
DEFAULT_CFG="$ROOT/configs/default.json"
DEFAULT_CFG_BACKUP="$TMP_ROOT/default.json.backup"

mkdir -p "$TMP_ROOT" "$LONG_TIME_OUT"

restore_default_config() {
    if [[ -f "$DEFAULT_CFG_BACKUP" ]]; then
        cp "$DEFAULT_CFG_BACKUP" "$DEFAULT_CFG"
        rm -f "$DEFAULT_CFG_BACKUP"
    fi
}
trap restore_default_config EXIT INT TERM

section() {
    printf '\n\n============================================================\n'
    printf 'LOCAL CI: %s\n' "$1"
    printf '============================================================\n'
}

section "environment"
"$PYTHON" --version
printf 'Repository: %s\n' "$ROOT"
printf 'Temporary outputs: %s\n' "$TMP_ROOT"

section "1/5 Physical FAST regression"
make PYTHON="$PYTHON" test
make PYTHON="$PYTHON" validate2d
rm -rf "$PHYSICAL_FAST_OUT/test_physics_fast"
"$PYTHON" scripts/run_parameter_scan_2d.py \
    test_physics_fast \
    --force \
    --out-root "$PHYSICAL_FAST_OUT"
"$PYTHON" scripts/check_physics_fast_ci.py \
    "$PHYSICAL_FAST_OUT/test_physics_fast"

section "2/5 Spacer K width sensitivity"
cp "$DEFAULT_CFG" "$DEFAULT_CFG_BACKUP"
"$PYTHON" - <<'PY'
import json
from pathlib import Path

path = Path("configs/default.json")
with path.open(encoding="utf-8") as handle:
    cfg = json.load(handle)
ctl = cfg["temporal2d"]["adaptive_time"]
ctl.update(
    {
        "dt_min_s": 0.01,
        "dt_initial_s": 0.5,
        "dt_max_s": 300.0,
        "growth_factor": 5.0,
        "shrink_factor": 0.5,
        "max_gap_field_change_fraction": 0.20,
        "grow_below_fraction": 0.20,
    }
)
with path.open("w", encoding="utf-8") as handle:
    json.dump(cfg, handle, indent=2)
    handle.write("\n")
PY
"$PYTHON" scripts/studies/compare_spacer_k_width_vs_diagonal.py
restore_default_config

section "3/5 Long-time bulk leakage probe"
"$PYTHON" scripts/compare_bulk_leakage_long_time.py \
    --end-time-s 1000000 \
    --dt-max-s 5000 \
    --out "$LONG_TIME_OUT/highR_cos_staggered_disk_long_time_probe.csv"

section "4/5 Mondal 2022 GIF++ validation"
"$PYTHON" -m py_compile \
    scripts/validation/run_mondal_2022_gifpp.py \
    scripts/validation/run_mondal_2022_qe_closures.py \
    scripts/validation/run_mondal_2022_current_anchored_gamma.py \
    scripts/validation/run_mondal_2022_bandwidth_diagnostic.py
"$PYTHON" -m pytest -q \
    tests/test_charge_closure_registry.py \
    tests/test_hv_reaction_currents.py \
    tests/test_lippmann_riegler_lut.py \
    tests/test_simulation_analysis_architecture.py
"$PYTHON" scripts/validation/run_mondal_2022_gifpp.py
"$PYTHON" scripts/validation/run_mondal_2022_qe_closures.py
"$PYTHON" scripts/validation/run_mondal_2022_current_anchored_gamma.py
"$PYTHON" scripts/validation/run_mondal_2022_bandwidth_diagnostic.py

section "5/5 Abbrescia 2024 ECOGas validation"
"$PYTHON" -m py_compile \
    scripts/validation/run_abbrescia_2024_fig12_digitized.py \
    scripts/validation/run_abbrescia_2024_independent_rate_validation.py
"$PYTHON" -m pytest -q \
    tests/test_charge_closure_registry.py \
    tests/test_hv_reaction_currents.py \
    tests/test_simulation_analysis_architecture.py
"$PYTHON" scripts/validation/run_abbrescia_2024_fig12_digitized.py
"$PYTHON" scripts/validation/run_abbrescia_2024_independent_rate_validation.py

section "PASS"
printf 'All local regression gates passed.\n'
printf 'Physical FAST outputs: %s\n' "$PHYSICAL_FAST_OUT/test_physics_fast"
printf 'Long-time probe: %s\n' "$LONG_TIME_OUT/highR_cos_staggered_disk_long_time_probe.csv"
