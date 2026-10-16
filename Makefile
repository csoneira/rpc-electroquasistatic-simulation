PYTHON ?= python3
SCAN ?= rate_test
SCAN_DEFINITIONS ?= configs/parameter_scans.json
SCAN_FLAGS ?=
CAMPAIGN_DIR ?= results/phase_space/$(SCAN)
PHASE_SPACE_RUNNER ?= scripts/01_phase_space/run_phase_space_region.py
ANALYSIS_RUNNER ?= scripts/04_analysis/analyze_phase_space_region.py

.PHONY: help install smoke test architecture scan-list scan-plan scan scan-resume analyze \
	validate-riegler validate-carboni validate-abbrescia validate-core local-ci \
	reference-1d-corners compatibility-2d-corners \
	electromechanics-test electromechanics-250um-scan flux-saturation-test

help:
	@echo "Canonical phase-space workflow"
	@echo "  make install                  install project + dev dependencies"
	@echo "  make scan-list                list phase-space selections"
	@echo "  make scan-plan SCAN=<id>      resolve all points without solving"
	@echo "  make scan SCAN=<id>           simulate and persist every point"
	@echo "  make scan-resume SCAN=<id>    reuse compatible completed points"
	@echo "  make analyze SCAN=<id>        analyze a persisted campaign"
	@echo ""
	@echo "Code and physics checks"
	@echo "  make smoke                    run the cheap architecture/regression gate"
	@echo "  make test                     run the full pytest suite"
	@echo "  make architecture             test simulation/analysis boundaries"
	@echo "  make validate-riegler"
	@echo "  make validate-carboni"
	@echo "  make validate-abbrescia"
	@echo "  make validate-core            run the accepted validation anchors"
	@echo "  make local-ci                 run the broader scientific regression suite"
	@echo ""
	@echo "Historical/reference workflows (legacy/, not templates for new work)"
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
	$(PYTHON) $(PHASE_SPACE_RUNNER) --catalog $(SCAN_DEFINITIONS) --list

scan-plan:
	$(PYTHON) $(PHASE_SPACE_RUNNER) --scan $(SCAN) --catalog $(SCAN_DEFINITIONS) --output $(CAMPAIGN_DIR) --plan-only $(SCAN_FLAGS)

scan:
	$(PYTHON) $(PHASE_SPACE_RUNNER) --scan $(SCAN) --catalog $(SCAN_DEFINITIONS) --output $(CAMPAIGN_DIR) $(SCAN_FLAGS)

scan-resume:
	$(PYTHON) $(PHASE_SPACE_RUNNER) --scan $(SCAN) --catalog $(SCAN_DEFINITIONS) --output $(CAMPAIGN_DIR) --resume $(SCAN_FLAGS)

analyze:
	$(PYTHON) $(ANALYSIS_RUNNER) $(CAMPAIGN_DIR)

validate-riegler:
	PYTHONPATH=src $(PYTHON) -m pytest -q tests/test_lippmann_riegler_fig3b_validation.py tests/test_lippmann_riegler_lut.py

validate-carboni:
	$(PYTHON) tools/run_local_regression_suite.py --gate carboni

validate-abbrescia:
	$(PYTHON) tools/run_local_regression_suite.py --gate abbrescia

validate-core: architecture validate-riegler validate-carboni validate-abbrescia

local-ci:
	$(PYTHON) tools/run_local_regression_suite.py

# Historical reduced-order 1D reference runner.
reference-1d-corners:
	$(PYTHON) legacy/run_corners.py --config configs/default.json

# Historical pandas-oriented 2D output pipeline.
compatibility-2d-corners:
	$(PYTHON) legacy/run_corners_2d.py --config configs/default.json --out results/temporal2d

# Specialized historical workflows retained for reproducibility. New work should
# be migrated to the canonical phase-space + result-store architecture.
electromechanics-test:
	$(PYTHON) legacy/run_parameter_scan_2d.py test_electromechanical_two_lines --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) legacy/postprocess_electromechanics.py

electromechanics-250um-scan:
	$(PYTHON) legacy/run_parameter_scan_2d.py electromechanical_250um_distance_scan --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) legacy/postprocess_electromechanical_scan.py

flux-saturation-test:
	$(PYTHON) legacy/run_parameter_scan_2d.py timing_rpc_flux_saturation --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) legacy/make_flux_saturation_figure.py
