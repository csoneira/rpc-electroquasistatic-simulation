PYTHON ?= python

.PHONY: install test corners validate mesh plots all

install:
	$(PYTHON) -m pip install -e .[dev]

test:
	$(PYTHON) -m pytest -q

corners:
	$(PYTHON) scripts/run_corners.py --config configs/default.json

validate:
	$(PYTHON) scripts/validate_equilibrium.py --config configs/default.json

mesh:
	$(PYTHON) scripts/benchmark_mesh.py --config configs/default.json

plots:
	$(PYTHON) scripts/make_plots.py --config configs/default.json

all: test corners plots
