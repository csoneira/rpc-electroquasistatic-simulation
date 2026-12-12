#!/usr/bin/env python3
from __future__ import annotations

"""Plan, execute and persist one proposal run.

This is the canonical proposal entry point. It resolves a proposal ID,
expands its phase-space region into fixed experiments, advances them through
``mrpc_sim.stage1_run.step_2_eqs_evolution.simulation``,
and persists raw primitive outputs. Analysis is a separate command, sequenced
after this one by the Makefile.

Examples:

  python software/orchestration/run_proposal.py --list
  python software/orchestration/run_proposal.py --proposal passive_hv_turn_on --plan-only
  python software/orchestration/run_proposal.py --proposal passive_hv_turn_on
  python software/orchestration/run_proposal.py --proposal passive_hv_turn_on --resume
"""

import argparse
import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
DEFAULT_3D_WALL_BUDGET_S = 180.0
sys.path.insert(0, str(REPO / "software" / "src"))

from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_sim.shared.store_paths import safe_component, managed_path
from mrpc_sim.proposal.plan import (
    build_proposal_plan,
    limit_proposal_plan_steps,
    list_proposal_summaries,
)
from mrpc_sim.shared.run_contracts import (
    EquilibriumStop, FixedTimeStop, StepCountStop, WallClockStop,
)


def _describe_stop_policy(stop_policy) -> str:
    if isinstance(stop_policy, FixedTimeStop):
        return f"fixed time {stop_policy.end_time_s:g} s per fixed experiment"
    if isinstance(stop_policy, EquilibriumStop):
        scales = (
            (stop_policy.current_density_atol_A_m3, "A/m³ volume"),
            (stop_policy.surface_current_atol_A_m2, "A/m² surface"),
            (stop_policy.local_current_rtol or None, "relative"),
        )
        scaled = ", ".join(f"{value:.3g} {unit}" for value, unit in scales if value is not None)
        current = (
            f"scaled current balance: {scaled}"
            if scaled else f"||G V - I_dep(V)||_inf <= {stop_policy.residual_inf_A:.3g} A"
        )
        stability = ""
        if stop_policy.stability_window_s is not None:
            stability = (
                f"; node voltage excursion <= {stop_policy.stability_atol_V:g} V"
                f" over {stop_policy.stability_window_s:g} s"
            )
        return (
            "equilibrium "
            f"({current}{stability}; "
            f"min {stop_policy.min_time_s:g} s, max {stop_policy.max_time_s:g} s, "
            f"{stop_policy.consecutive_steps} consecutive accepted steps)"
        )
    if isinstance(stop_policy, StepCountStop):
        return f"{stop_policy.max_steps} accepted superstep(s), safety horizon {stop_policy.max_time_s:g} s"
    if isinstance(stop_policy, WallClockStop):
        target = stop_policy.target_policy
        target_description = (
            _describe_stop_policy(target)
            if target is not None
            else "simulated-time horizon only (incomplete if reached)"
        )
        return (
            f"up to {stop_policy.max_wall_time_s:g} wall-clock s per launch; "
            f"physical target: {target_description}; "
            f"simulated safety horizon {stop_policy.max_time_s:g} s"
        )
    raise TypeError(f"unsupported stop policy {type(stop_policy)!r}")


def _list_proposals(catalog_path: Path) -> None:
    for summary in list_proposal_summaries(catalog_path):
        name = summary.display_name
        suffix = f" — {summary.description}" if summary.description.strip() else ""
        print(
            f"{summary.proposal_id}: {summary.fixed_experiment_count} fixed experiments — "
            f"{name}{suffix}"
        )


def _print_point_plan(plan) -> None:
    print("fixed experiments:")
    for point in plan.region.points:
        coordinates = dict(plan.fixed_experiment_parameters[point.point_id])
        print(
            f"  {point.point_id}: "
            + json.dumps(coordinates, sort_keys=True, separators=(",", ":"))
        )


def _confirm_execution() -> bool:
    try:
        answer = input("\nProceed? [y/N] ").strip().lower()
    except EOFError:
        print("\nNo interactive input available; aborting before execution.")
        return False
    return answer in {"y", "yes"}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Plan, execute and persist a proposal run."
    )
    parser.add_argument(
        "--proposal",
        dest="proposal",
        help="proposal ID listed by --list",
    )
    parser.add_argument(
        "--abstract-experiment",
        action="append",
        default=None,
        metavar="ID",
        help="run only this configured abstract experiment; may be repeated",
    )
    parser.add_argument(
        "--dimension",
        choices=("2D", "3D", "all"),
        default="2D",
        help="select fixed experiments by dimension; default: 2D (configured wall budget applies; 3D has a default budget)",
    )
    parser.add_argument(
        "--proposal-root",
        dest="proposal_root",
        type=Path,
        default=REPO / "configs" / "specific" / "proposals",
        help="directory containing proposal definitions",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list discovered proposals and fixed-experiment counts",
    )
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="resolve and print the proposal plan, then exit before any solve or write",
    )
    parser.add_argument(
        "--ask-for-confirm",
        action="store_true",
        help="deprecated; execution now always asks for confirmation unless --yes is supplied",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="explicitly approve execution without the interactive confirmation prompt",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="raw output directory; default: results/<proposal>/<run-id>",
    )
    parser.add_argument(
        "--run-id",
        default=None,
        help="run directory name under results/<proposal>; defaults to a UTC timestamp",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help=(
            "resume compatible wall-clock checkpoints and reuse completed fixed-experiment "
            "stores. The existing run must match the current simulation-code and shared-physics "
            "input digest, numerical policy, stop policy, outputs, and fixed-experiment plan"
        ),
    )
    parser.add_argument(
        "--initial-state-from",
        type=Path,
        default=None,
        metavar="RUN_DIR",
        help=(
            "initialize each fixed experiment from its matching completed 2D point's "
            "final potential in RUN_DIR; configured Dirichlet source values are reapplied"
        ),
    )
    parser.add_argument(
        "--stop-after-steps",
        type=int,
        default=None,
        metavar="N",
        help=(
            "stop after N accepted solver supersteps without editing the proposal; "
            "N=0 stores the initialized WORLD/mesh/final state without a solver step"
        ),
    )
    parser.add_argument(
        "--stop-after-wall-seconds",
        type=float,
        default=None,
        metavar="SECONDS",
        help=(
            "stop safely after this wall-clock budget and persist a resumable "
            "checkpoint; a later --resume launch receives a fresh budget"
        ),
    )
    args = parser.parse_args()

    if args.resume and args.initial_state_from is not None:
        parser.error("--resume and --initial-state-from are separate restart modes")
    if args.resume and args.output is None and not args.run_id:
        parser.error("--resume requires an explicit --output or --run-id")
    if args.run_id is not None:
        try:
            safe_component(args.run_id, "run ID")
        except ValueError as error:
            parser.error(str(error))

    if args.list:
        _list_proposals(args.proposal_root)
        return
    if not args.proposal:
        parser.error("--proposal is required unless --list is used")

    selected_abstract_experiments = (
        set(args.abstract_experiment)
        if args.abstract_experiment is not None
        else None
    )
    from mrpc_sim.proposal.expansion import load_proposal_catalog

    catalog = load_proposal_catalog(args.proposal_root)
    definition = catalog["proposals"].get(args.proposal)
    if definition is None:
        parser.error(f"unknown proposal {args.proposal!r}")
    if args.dimension != "all":
        def experiment_dimensions(entry):
            fixed = dict(definition.get("fixed", {}))
            axes = dict(definition.get("axes", {}))
            fixed.update(entry.get("fixed", {}))
            for alias, values in entry.get("axes", {}).items():
                fixed.pop(alias, None)
                axes[alias] = values
            for alias in entry.get("fixed", {}):
                axes.pop(alias, None)
            if "dimension" in axes:
                return {str(value).upper() for value in axes["dimension"]}
            if "dimension" in fixed:
                return {str(fixed["dimension"]).upper()}
            return {
                str(entry.get("computational_dimension", definition.get("dimension", "2D"))).upper()
            }

        dimensions_by_experiment = {
            experiment_id: experiment_dimensions(entry)
            for experiment_id, entry in definition["abstract_experiments"].items()
        }
        available = set().union(*dimensions_by_experiment.values())
        matching = {
            experiment_id
            for experiment_id, dimensions in dimensions_by_experiment.items()
            if args.dimension in dimensions
        }
        if not matching:
            parser.error(
                f"proposal {args.proposal!r} has no {args.dimension} abstract experiments; "
                f"available dimensions: {', '.join(sorted(available))}"
            )
        if selected_abstract_experiments is not None:
            invalid = selected_abstract_experiments - matching
            if invalid:
                parser.error(
                    f"selected abstract experiments do not belong to {args.dimension}: "
                    + ", ".join(sorted(invalid))
                )
            matching &= selected_abstract_experiments
        selected_abstract_experiments = matching

    plan = build_proposal_plan(
        args.proposal_root,
        args.proposal,
        abstract_experiment_ids=selected_abstract_experiments,
        dimensions=None if args.dimension == "all" else {args.dimension},
    )
    if args.stop_after_steps is not None and args.stop_after_wall_seconds is not None:
        parser.error("--stop-after-steps and --stop-after-wall-seconds are mutually exclusive")
    if args.stop_after_steps is None and args.stop_after_wall_seconds is None:
        # Keep the existing 3D-default behavior for mixed-dimensional plans.
        # A 2D-only selection uses its explicitly declared budget, if present.
        dimensions = {str(point.dimension).upper() for point in plan.region.points}
        budget_dimension = "3D" if "3D" in dimensions else "2D"
        runtime = definition.get("runtime", {})
        if not isinstance(runtime, dict):
            parser.error("proposal runtime settings must be an object")
        limits = runtime.get("wall_clock_limit_s_by_dimension", {})
        if not isinstance(limits, dict):
            parser.error("runtime.wall_clock_limit_s_by_dimension must be an object")
        if budget_dimension in limits or budget_dimension == "3D":
            configured_limit = limits.get(budget_dimension, DEFAULT_3D_WALL_BUDGET_S)
            if (
                isinstance(configured_limit, bool)
                or not isinstance(configured_limit, (int, float))
                or not 0 < configured_limit < float("inf")
            ):
                parser.error(f"runtime {budget_dimension} wall-clock limit must be a positive finite number")
            args.stop_after_wall_seconds = float(configured_limit)
    if args.stop_after_steps is not None:
        plan = limit_proposal_plan_steps(plan, args.stop_after_steps)
    if args.stop_after_wall_seconds is not None:
        from mrpc_sim.proposal.plan import limit_proposal_plan_wall_clock

        plan = limit_proposal_plan_wall_clock(plan, args.stop_after_wall_seconds)
    if args.output is not None:
        output = args.output
    else:
        from datetime import datetime, timezone
        run_id = args.run_id
        if run_id is None:
            from datetime import datetime, timezone
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            prefix = (
                f"smoke_{args.stop_after_steps}_steps"
                if args.stop_after_steps is not None
                else f"wallclock_{args.stop_after_wall_seconds:g}s"
                if args.stop_after_wall_seconds is not None
                else "full"
            )
            selection_tag = (
                "_".join(sorted(selected_abstract_experiments))
                if args.abstract_experiment and selected_abstract_experiments
                else args.dimension.lower()
            )
            run_id = f"{args.proposal}_{selection_tag}_{prefix}_{timestamp}"
        try:
            output = managed_path((REPO / "results").resolve(), plan.proposal_id, run_id)
        except ValueError as error:
            parser.error(str(error))
    policy = plan.recording_policy

    print(f"proposal: {plan.proposal_id}")
    print(f"dimension: {(plan.region.metadata or {}).get('dimension', '2D')}")
    print(f"fixed experiments: {len(plan.region.points)}")
    abstract_experiments = (plan.region.metadata or {}).get("abstract_experiments", {})
    if abstract_experiments:
        print("abstract experiments:")
        for experiment_id, experiment in abstract_experiments.items():
            print(f"  {experiment_id}: {experiment['physical_setup']}")
            print(f"    computational: {experiment['computational_setup']}")
    stop_description = _describe_stop_policy(plan.stop_policy)
    operation_schedules = (
        list(plan.operation_schedule.values())
        if isinstance(plan.operation_schedule, dict)
        else ([plan.operation_schedule] if plan.operation_schedule is not None else [])
    )
    cutoffs = [
        schedule.equilibrium_stop_after_hv_off
        for schedule in operation_schedules
        if schedule.equilibrium_stop_after_hv_off is not None
    ]
    if cutoffs:
        cutoff = cutoffs[0]
        stop_description += (
            "; earlier stop after HV-off when full-potential change over "
            f"{cutoff.window_s:g} s is below {100.0 * cutoff.relative_tolerance:g}% "
            "of nominal HV"
        )
    print(f"stop: {stop_description}")
    scope_warnings = (plan.region.metadata or {}).get(
        "physical_model_scope_warnings", ()
    )
    if scope_warnings:
        print("charge-closure support notes:")
        for warning in scope_warnings:
            print(f"  WARNING: {warning}")
    print(
        "operations: "
        + (
            json.dumps(
                {
                    key: value.as_dict()
                    for key, value in plan.operation_schedule.items()
                }
                if isinstance(plan.operation_schedule, dict)
                else plan.operation_schedule.as_dict(),
                sort_keys=True,
            )
            if plan.operation_schedule is not None
            else "static HV and flux"
        )
    )
    print(f"numerical policy: {plan.numerical_policy}")
    print(f"recording policy: {policy}")
    if policy.record_potential_history:
        print(
            "output size note: potential_history stores the full spatial potential "
            "at every accepted state (scales with mesh nodes × accepted steps)"
        )
    print(f"resume: {args.resume}")
    if args.initial_state_from is not None:
        print(f"initial potential seed: {args.initial_state_from.expanduser().resolve()}")
    print(f"output: {output}")

    if args.plan_only or args.ask_for_confirm or not args.yes:
        _print_point_plan(plan)
    if args.plan_only:
        print("plan-only: no simulation executed and no output written")
        return
    if not args.yes and not _confirm_execution():
        raise SystemExit("proposal run aborted; no fixed experiments were executed")

    last_pct = -1

    def report(fraction: float, fixed_experiment_id: str) -> None:
        nonlocal last_pct
        pct = int(100.0 * fraction)
        if pct != last_pct:
            print(f"[{pct:3d}%] {fixed_experiment_id}")
            last_pct = pct

    run = execute_proposal_to_store(
        plan,
        output,
        recording_policy=policy,
        progress=report,
        resume=args.resume,
        initial_state_from=args.initial_state_from,
    )
    print(
        f"completed={run.completed}; "
        f"persisted_fixed_experiments={len(run.fixed_experiment_directories)}"
    )
    if not run.completed:
        raise SystemExit("proposal run is incomplete; analysis was not started")
    print("Proposal simulation and persistence finished; run analysis separately.")


if __name__ == "__main__":
    main()
