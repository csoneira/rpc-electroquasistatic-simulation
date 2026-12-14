PYTHON ?= python3
MPLBACKEND ?= Agg
export MPLBACKEND
PROPOSAL ?= passive_hv_turn_on
PROPOSAL_ROOT ?= configs/specific/proposals
DIMENSION ?= 2D
ABSTRACT_EXPERIMENTS ?=
ABSTRACT_EXPERIMENT_LIST = $(ABSTRACT_EXPERIMENTS)
ABSTRACT_EXPERIMENT_FLAGS = $(foreach item,$(ABSTRACT_EXPERIMENT_LIST),--abstract-experiment $(item))
YES_FLAG = $(if $(filter 1 true yes,$(YES)),--yes,)
DIMENSION_FLAG = --dimension $(DIMENSION)
EXPERIMENT_TAG = $(if $(strip $(ABSTRACT_EXPERIMENTS)),selected,$(DIMENSION))
# Capture an explicitly supplied resume target before assigning new-run defaults.
RESUME_TARGET_EXPLICIT := $(strip $(RUN)$(PROPOSAL_RUN_DIR))
EXPLICIT_RUN_DIR := $(strip $(PROPOSAL_RUN_DIR))
RUN_TAG ?= $(shell date -u +%Y%m%dT%H%M%SZ)
ifeq ($(DIMENSION),3D)
ifeq ($(strip $(SKIP_ANALYSIS)),)
SKIP_ANALYSIS = 1
endif
endif
ifeq ($(strip $(STOP_AFTER_STEPS)),)
ifeq ($(strip $(STOP_AFTER_WALL_SECONDS)),)
RUN ?= $(PROPOSAL)_$(EXPERIMENT_TAG)_full_$(RUN_TAG)
else
RUN ?= $(PROPOSAL)_$(EXPERIMENT_TAG)_wallclock_$(STOP_AFTER_WALL_SECONDS)s_$(RUN_TAG)
endif
else
RUN ?= $(PROPOSAL)_$(EXPERIMENT_TAG)_smoke_$(STOP_AFTER_STEPS)_steps_$(RUN_TAG)
endif
PROPOSAL_RUN_DIR ?= results/$(PROPOSAL)/$(RUN)
RUN_OUTPUT_FLAG = $(if $(EXPLICIT_RUN_DIR),--output "$(PROPOSAL_RUN_DIR)",--run-id "$(RUN)")
STOP_AFTER_FLAG = $(if $(strip $(STOP_AFTER_STEPS)),--stop-after-steps $(STOP_AFTER_STEPS),)
STOP_AFTER_WALL_FLAG = $(if $(strip $(STOP_AFTER_WALL_SECONDS)),--stop-after-wall-seconds $(STOP_AFTER_WALL_SECONDS),)
PROPOSAL_RUNNER ?= software/orchestration/run_proposal.py
ANALYSIS_RUNNER ?= software/orchestration/analyze_proposal.py
COMMON_ONLY ?= 0
ANALYSIS_FLAGS = $(if $(filter 1 true yes,$(COMMON_ONLY)),--common-only,)
ANALYSIS_COMMAND = $(if $(filter 1 true yes,$(SKIP_ANALYSIS)),@echo "Analysis skipped; run make analyze when ready",$(PYTHON) $(ANALYSIS_RUNNER) $(PROPOSAL_RUN_DIR) $(ANALYSIS_FLAGS))

.PHONY: help install test-fast smoke test architecture proposal-list proposal-plan proposal-run proposal-resume \
	analyze geometry-plots

help:
	@echo "Canonical proposal workflow"
	@echo "  make install                  install project + dev dependencies"
	@echo "  make proposal-list                         list available proposals"
	@echo "  make proposal-plan PROPOSAL=<id>           resolve fixed experiments without solving"
	@echo "  add ABSTRACT_EXPERIMENTS=<id id> to select only listed abstract experiments"
	@echo "  make proposal-run PROPOSAL=<id>            run 2D fully, persist, then analyze"
	@echo "  proposal-run prompts before execution; add YES=1 to explicitly approve without prompting"
	@echo "  make proposal-run PROPOSAL=<id> DIMENSION=3D  use the proposal's 3D wall budget (default 180 s per point)"
	@echo "  DIMENSION=all selects all dimensions; a plan containing 3D uses its 3D budget"
	@echo "  make proposal-resume PROPOSAL=<id> RUN=<name>  reuse compatible fixed experiments"
	@echo "  make proposal-run PROPOSAL=<id> STOP_AFTER_STEPS=0  store initialized WORLD without solving"
	@echo "  STOP_AFTER_WALL_SECONDS overrides the proposal budget; 2D honors its declared limit"
	@echo "  repeat proposal-resume with the same RUN and wall budget to continue"
	@echo "  add SKIP_ANALYSIS=1 to stop after simulation and persistence"
	@echo "  add COMMON_ONLY=1 to write common analysis without campaign-specific hooks"
	@echo "  outputs: results/<proposal>/<run>/ (set RUN=<name> to choose the run directory)"
	@echo "  make analyze PROPOSAL=<id> RUN=<name>       analyze a persisted run"
	@echo "  make geometry-plots           plot WORLD geometry and meshes for all proposals (no simulation)"
	@echo ""
	@echo "Code and physics checks"
	@echo "  make test-fast                run the selected quick regression checks"
	@echo "  make smoke                    alias for test-fast"
	@echo "  make test                     run the full pytest suite"
	@echo "  make architecture             test simulation/analysis boundaries"
	@echo "  Scientific comparisons run through proposal-run and its configured analysis."
	@echo "  Historical standalone validation scripts are archived under legacy/validation."
	@echo ""
	@echo "Historical workflows are under legacy/; see legacy/Makefile"

install:
	$(PYTHON) -m pip install -e .[dev]

test-fast:
	PYTHONPATH=software/src $(PYTHON) -m pytest -q \
		software/tests/test_simulation_analysis_architecture.py \
		software/tests/test_phase_space_execution.py \
		software/tests/test_phase_space_cli_planning.py \
		software/tests/test_proposal_execution_order.py \
		software/tests/test_proposal_result_store.py \
		software/tests/test_analysis_store_integrity.py \
		software/tests/test_physical_point_fingerprint.py

smoke: test-fast

test:
	PYTHONPATH=software/src $(PYTHON) -m pytest -q

architecture:
	PYTHONPATH=software/src $(PYTHON) -m pytest -q software/tests/test_simulation_analysis_architecture.py

proposal-list:
	$(PYTHON) $(PROPOSAL_RUNNER) --proposal-root $(PROPOSAL_ROOT) --list

proposal-plan:
	$(PYTHON) $(PROPOSAL_RUNNER) --proposal $(PROPOSAL) --proposal-root $(PROPOSAL_ROOT) $(RUN_OUTPUT_FLAG) --plan-only $(DIMENSION_FLAG) $(STOP_AFTER_FLAG) $(STOP_AFTER_WALL_FLAG) $(ABSTRACT_EXPERIMENT_FLAGS)

proposal-run:
	$(PYTHON) $(PROPOSAL_RUNNER) --proposal $(PROPOSAL) --proposal-root $(PROPOSAL_ROOT) $(RUN_OUTPUT_FLAG) $(DIMENSION_FLAG) $(STOP_AFTER_FLAG) $(STOP_AFTER_WALL_FLAG) $(ABSTRACT_EXPERIMENT_FLAGS) $(YES_FLAG)
	$(ANALYSIS_COMMAND)

proposal-resume:
	$(if $(RESUME_TARGET_EXPLICIT),,$(error proposal-resume requires explicit RUN or PROPOSAL_RUN_DIR))
	$(PYTHON) $(PROPOSAL_RUNNER) --proposal $(PROPOSAL) --proposal-root $(PROPOSAL_ROOT) $(RUN_OUTPUT_FLAG) --resume $(DIMENSION_FLAG) $(STOP_AFTER_FLAG) $(STOP_AFTER_WALL_FLAG) $(ABSTRACT_EXPERIMENT_FLAGS) $(YES_FLAG)
	$(ANALYSIS_COMMAND)

analyze:
	$(PYTHON) $(ANALYSIS_RUNNER) $(PROPOSAL_RUN_DIR) $(ANALYSIS_FLAGS)


geometry-plots:
	$(PYTHON) software/orchestration/plot_proposal_geometry_mesh.py
