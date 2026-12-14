PYTHON ?= python3
SCAN_DEFINITIONS ?= legacy/configs/parameter_scans.json
SCAN_FLAGS ?=

.PHONY: help reference-1d-corners compatibility-2d-corners \
	electromechanics-test electromechanics-250um-scan flux-saturation-test

help:
	@echo "Historical workflows (run from the repository root)"
	@echo "  make -f legacy/Makefile reference-1d-corners"
	@echo "  make -f legacy/Makefile compatibility-2d-corners"
	@echo "  make -f legacy/Makefile electromechanics-test"
	@echo "  make -f legacy/Makefile electromechanics-250um-scan"
	@echo "  make -f legacy/Makefile flux-saturation-test"
	@echo "Pass SCAN_FLAGS and SCAN_DEFINITIONS as needed for historical scans."

reference-1d-corners:
	$(PYTHON) legacy/free_scripts/run_corners.py --config configs/global/defaults/default.json

compatibility-2d-corners:
	$(PYTHON) legacy/free_scripts/run_corners_2d.py --config configs/global/defaults/default.json --out results/temporal2d

electromechanics-test:
	$(PYTHON) legacy/free_scripts/run_parameter_scan_2d.py test_electromechanical_two_lines --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) legacy/free_scripts/postprocess_electromechanics.py

electromechanics-250um-scan:
	$(PYTHON) legacy/free_scripts/run_parameter_scan_2d.py electromechanical_250um_distance_scan --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) legacy/free_scripts/postprocess_electromechanical_scan.py

flux-saturation-test:
	$(PYTHON) legacy/free_scripts/run_parameter_scan_2d.py timing_rpc_flux_saturation --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) legacy/free_scripts/make_flux_saturation_figure.py
