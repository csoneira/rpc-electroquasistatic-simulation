PYTHON ?= python3
SCAN ?= rate_test
SCAN_DEFINITIONS ?= configs/parameter_scans.json
SCAN_FLAGS ?=
CAMPAIGN_DIR ?= results/phase_space/$(SCAN)

.PHONY: help install smoke test architecture scan-list scan-plan scan scan-resume analyze \
	validate-riegler validate-carboni validate-abbrescia validate-core local-ci \
	reference-1d-corners compatibility-2d-corners \
	electromechanics-test electromechanics-250um-scan flux-saturation-test

help:
	@echo "Canonical workflow"
	@echo "  make install                  install project + dev dependencies"
	@echo "  make smoke                    run fast architecture/store/cache/registry/reference/plotting smoke tests"
	@echo "  make test                     run the full pytest suite"
	@echo "  make architecture             run architecture-boundary tests"
	@echo "  make scan-list                list phase-space scans"
	@echo "  make scan-plan SCAN=<id>      resolve a scan without solving it"
	@echo "  make scan SCAN=<id>           execute and persist one scan"
	@echo "  make scan-resume SCAN=<id>    resume compatible completed points"
	@echo "  make analyze SCAN=<id>        analyze a persisted campaign"
	@echo ""
	@echo "Validation"
	@echo "  make validate-riegler"
	@echo "  make validate-carboni"
	@echo "  make validate-abbrescia"
	@echo "  make validate-core            run the three accepted validation anchors"
	@echo "  make local-ci                 run every local scientific regression gate"
	@echo ""
	@echo "Retained compatibility/reference workflows"
	@echo "  make reference-1d-corners"
	@echo "  make compatibility-2d-corners"

install:
	$(PYTHON) -m pip install -e .[dev]

smoke:
	PYTHONPATH=src $(PYTHON) -m pytest -q \
		tests/test_simulation_analysis_architecture.py \
		tests/test_compatibility_facades.py \
		tests/test_analysis_store_integrity.py \
		tests/test_physical_point_fingerprint.py \
		tests/test_registry.py \
		tests/test_registry_runner.py \
		tests/test_mesh1d.py \
		tests/test_runner1d.py \
		tests/test_potential_plotting.py \
		tests/test_plotting.py

test:
	PYTHONPATH=src $(PYTHON) -m pytest -q

architecture:
	PYTHONPATH=src $(PYTHON) -m pytest -q tests/test_simulation_analysis_architecture.py

scan-list:
	$(PYTHON) scripts/run_phase_space_region.py --catalog $(SCAN_DEFINITIONS) --list

scan-plan:
	$(PYTHON) scripts/run_phase_space_region.py --scan $(SCAN) --catalog $(SCAN_DEFINITIONS) --output $(CAMPAIGN_DIR) --plan-only $(SCAN_FLAGS)

scan:
	$(PYTHON) scripts/run_phase_space_region.py --scan $(SCAN) --catalog $(SCAN_DEFINITIONS) --output $(CAMPAIGN_DIR) $(SCAN_FLAGS)

scan-resume:
	$(PYTHON) scripts/run_phase_space_region.py --scan $(SCAN) --catalog $(SCAN_DEFINITIONS) --output $(CAMPAIGN_DIR) --resume $(SCAN_FLAGS)

analyze:
	$(PYTHON) scripts/analyze_phase_space_region.py $(CAMPAIGN_DIR)

validate-riegler:
	PYTHONPATH=src $(PYTHON) -m pytest -q tests/test_lippmann_riegler_fig3b_validation.py tests/test_lippmann_riegler_lut.py

validate-carboni:
	$(PYTHON) scripts/run_local_regression_suite.py --gate carboni

validate-abbrescia:
	$(PYTHON) scripts/run_local_regression_suite.py --gate abbrescia

validate-core: architecture validate-riegler validate-carboni validate-abbrescia

local-ci:
	$(PYTHON) scripts/run_local_regression_suite.py

# The reduced-order 1D runner is retained as a reference/regression model only.
reference-1d-corners:
	$(PYTHON) scripts/run_corners.py --config configs/default.json

# Historical pandas-oriented 2D output pipeline. New studies should use `make scan`.
compatibility-2d-corners:
	$(PYTHON) scripts/run_corners_2d.py --config configs/default.json --out results/temporal2d

# Specialized exploratory workflows that still use the historical scan adapter.
electromechanics-test:
	$(PYTHON) scripts/run_parameter_scan_2d.py test_electromechanical_two_lines --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) scripts/postprocess_electromechanics.py

electromechanics-250um-scan:
	$(PYTHON) scripts/run_parameter_scan_2d.py electromechanical_250um_distance_scan --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) scripts/postprocess_electromechanical_scan.py

flux-saturation-test:
	$(PYTHON) scripts/run_parameter_scan_2d.py timing_rpc_flux_saturation --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) scripts/make_flux_saturation_figure.py
