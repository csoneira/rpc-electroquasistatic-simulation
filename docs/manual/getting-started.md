# Getting started

## Requirements

Use a repository checkout, Python 3.10 or 3.11 (the tested Python environments), Git and GNU Make. The following commands assume a POSIX-compatible shell and access to the repository.

## Installation

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

The editable installation includes the simulation and analysis packages. Run the following Make commands from the same repository root with the environment activated.

## Inspect available studies

```bash
make help
make proposal-list
make proposal-plan PROPOSAL=passive_hv_turn_on
```

Listing and planning do not advance the physical simulation. Inspect the resolved fixed experiments before committing computational resources.

## First short run

Choose a new, unused run name. This example accepts one solver superstep and persists its result without launching analysis:

```bash
make proposal-run PROPOSAL=passive_hv_turn_on RUN=first_smoke STOP_AFTER_STEPS=1 SKIP_ANALYSIS=1
```

Review the execution prompt before confirming. The output is stored under `results/passive_hv_turn_on/first_smoke/`. A short smoke segment is a workflow check, not a physical equilibrium calculation or a full detector study.

Continue with [defining a study](proposals.md) and [running simulations](runs.md).
