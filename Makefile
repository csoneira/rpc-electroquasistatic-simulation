PYTHON ?= python3
SCAN ?= rate_test
SCAN_DEFINITIONS ?= configs/parameter_scans.json
SCAN_FLAGS ?=
CAMPAIGN_DIR ?= results/phase_space/$(SCAN)

.PHONY: install test corners thinner validate mesh mesh-thinner plots plots-thinner electrostatics2d transient2d plots2d figures2d-final currents2d gifs2d refine-line-border validate2d scan2d scan2d-analyze scan2d-list electromechanics-test electromechanics-250um-scan flux-saturation-test local-ci all2d-very-fine all

install:
	$(PYTHON) -m pip install -e .[dev]

test:
	PYTHONPATH=src $(PYTHON) -m pytest -q

corners:
	$(PYTHON) scripts/run_corners.py --config configs/default.json

thinner:
	$(PYTHON) scripts/run_corners.py --config configs/thinner_nonuniform.json --out results/thinner_nonuniform --mesh nonuniform
	$(PYTHON) scripts/benchmark_mesh.py --config configs/thinner_nonuniform.json --out results/thinner_nonuniform/mesh_benchmark.csv --uniform-dx-mm 0.1

validate:
	$(PYTHON) scripts/validate_equilibrium.py --config configs/default.json

mesh:
	$(PYTHON) scripts/benchmark_mesh.py --config configs/default.json

mesh-thinner:
	$(PYTHON) scripts/benchmark_mesh.py --config configs/thinner_nonuniform.json --out results/thinner_nonuniform/mesh_benchmark.csv --uniform-dx-mm 0.1

electrostatics2d:
	$(PYTHON) scripts/run_2d_spacer_comparison.py --config configs/default.json --out results/electrostatics2d

transient2d:
	$(PYTHON) scripts/run_corners_2d.py --config configs/default.json --out results/temporal2d

plots2d:
	$(PYTHON) scripts/make_plots_2d.py --config configs/default.json --results results/temporal2d --out results/temporal2d/figures

figures2d-final:
	$(PYTHON) scripts/make_final_2d_figure_suite.py --config configs/default.json --results results/temporal2d --out results/temporal2d/final_figures

currents2d:
	$(PYTHON) scripts/make_2d_current_maps.py --config configs/default.json --results results/temporal2d --out results/temporal2d/current_maps

gifs2d:
	$(PYTHON) scripts/make_2d_spacer_gifs.py --config configs/default.json --results results/temporal2d --out results/temporal2d/gifs

refine-line-border:
	$(PYTHON) scripts/refine_fishing_line_border.py --config configs/default.json --settings configs/fishing_line_border_refinement.json --results results/temporal2d --out results/fishing_line_border_refinement

validate2d:
	PYTHONPATH=src $(PYTHON) -m pytest -q tests/test_electrostatics2d.py tests/test_temporal2d_nodal.py

scan2d-list:
	$(PYTHON) scripts/run_parameter_scan_2d.py --definitions $(SCAN_DEFINITIONS) --list

scan2d:
	$(PYTHON) scripts/run_phase_space_region.py --scan $(SCAN) --catalog $(SCAN_DEFINITIONS) --output $(CAMPAIGN_DIR) $(SCAN_FLAGS)

scan2d-analyze:
	$(PYTHON) scripts/analyze_phase_space_region.py $(CAMPAIGN_DIR)

electromechanics-test:
	$(PYTHON) scripts/run_parameter_scan_2d.py test_electromechanical_two_lines --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) scripts/postprocess_electromechanics.py

electromechanics-250um-scan:
	$(PYTHON) scripts/run_parameter_scan_2d.py electromechanical_250um_distance_scan --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) scripts/postprocess_electromechanical_scan.py

flux-saturation-test:
	$(PYTHON) scripts/run_parameter_scan_2d.py timing_rpc_flux_saturation --definitions $(SCAN_DEFINITIONS) $(SCAN_FLAGS)
	$(PYTHON) scripts/make_flux_saturation_figure.py

local-ci:
	$(PYTHON) scripts/run_local_regression_suite.py

all2d-very-fine: validate2d
	$(PYTHON) scripts/run_2d_spacer_comparison.py --config configs/temporal2d_very_fine.json --out results/electrostatics2d_very_fine
	$(PYTHON) scripts/run_corners_2d.py --config configs/temporal2d_very_fine.json --out results/temporal2d_very_fine
	$(PYTHON) scripts/make_plots_2d.py --config configs/temporal2d_very_fine.json --results results/temporal2d_very_fine --out results/temporal2d_very_fine/figures
	$(PYTHON) scripts/make_final_2d_figure_suite.py --config configs/temporal2d_very_fine.json --results results/temporal2d_very_fine --out results/temporal2d_very_fine/final_figures
	$(PYTHON) scripts/make_2d_spacer_gifs.py --config configs/temporal2d_very_fine.json --results results/temporal2d_very_fine --out results/temporal2d_very_fine/gifs
	$(PYTHON) scripts/refine_fishing_line_border.py --config configs/temporal2d_very_fine.json --settings configs/fishing_line_border_refinement.json --results results/temporal2d_very_fine --out results/fishing_line_border_refinement_very_fine

plots:
	$(PYTHON) scripts/make_plots.py --config configs/fine_nonuniform.json --selection configs/figure_selection_fine_nonuniform.json --results results/fine_nonuniform --mesh-results results/generated --out results/selected_figures

plots-thinner:
	$(PYTHON) scripts/make_plots.py --config configs/thinner_nonuniform.json --selection configs/figure_selection_fine_nonuniform.json --results results/thinner_nonuniform --mesh-results results/thinner_nonuniform --out results/selected_figures

all: test corners mesh plots
