# GUI follow-up

- The simulation screen can display live progress without changing solver code: `run_proposal.py` already reports overall proposal progress, and the GUI streams those percentage lines into its progress bar. The GUI launches the runner unbuffered so updates arrive while a run is active.
- Before simulation progress or geometry previews can be verified end to end, repair the current import failure outside `software/gui/`: `python3 -u software/orchestration/run_proposal.py --proposal passive_hv_turn_on --proposal-root configs/specific/proposals --plan-only` stops with a `SyntaxError` in `software/src/mrpc_sim/proposal/plan.py:264`. The geometry-preview helper imports that module too. No files outside `software/gui/` were changed here.
