PYTHON ?= python3

.PHONY: install test corners thinner validate mesh plots plots-thinner electrostatics2d transient2d plots2d validate2d all

install:
	$(PYTHON) -m pip install -e .[dev]

test:
	PYTHONPATH=src $(PYTHON) -m pytest -q

corners:
	$(PYTHON) scripts/run_corners.py --config configs/default.json

thinner:
	$(PYTHON) scripts/run_corners.py --config configs/thinner_nonuniform.json --out results/thinner_nonuniform --mesh nonuniform

validate:
	$(PYTHON) scripts/validate_equilibrium.py --config configs/default.json

mesh:
	$(PYTHON) scripts/benchmark_mesh.py --config configs/default.json

electrostatics2d:
	$(PYTHON) scripts/run_2d_spacer_comparison.py --config configs/default.json --out results/electrostatics2d

transient2d:
	$(PYTHON) scripts/run_corners_2d.py --config configs/default.json --out results/temporal2d

plots2d:
	$(PYTHON) scripts/make_plots_2d.py --config configs/default.json --results results/temporal2d --out results/temporal2d/figures

validate2d:
	PYTHONPATH=src $(PYTHON) -m pytest -q tests/test_electrostatics2d.py tests/test_temporal2d_nodal.py

plots:
	$(PYTHON) scripts/make_plots.py --config configs/fine_nonuniform.json --selection configs/figure_selection_fine_nonuniform.json --results results/fine_nonuniform --mesh-results results/generated --out results/selected_figures

plots-thinner:
	$(PYTHON) scripts/make_plots.py --config configs/thinner_nonuniform.json --selection configs/figure_selection_fine_nonuniform.json --results results/thinner_nonuniform --mesh-results results/generated --out results/selected_figures

all: test corners mesh plots
