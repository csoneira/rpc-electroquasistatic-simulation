from __future__ import annotations

"""Translate the existing scan catalog into canonical phase-space execution.

The scan catalog already separates physical coordinates (``fixed``, ``axes`` and
``coupled_axes``) from paper/study-specific ``analysis`` settings. This module
reuses that schema and produces an executable region while preserving a separate
:class:`NumericalPolicy`. Analysis configuration is intentionally not interpreted
here.
"""

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from .phase_space import NumericalPolicy
from .scan2d import (
    config_for_point,
    expand_scan,
    load_scan_catalog,
    resolve_base_config,
)
from .simulation import (
    EquilibriumStop,
    FixedTimeStop,
    PhaseSpaceRegion,
    StopPolicy,
    WorldRPCSpec,
)


@dataclass(frozen=True)
class ScanRegionPlan:
    """Catalog-derived region plus provenance and separate numerical policy."""

    scan_id: str
    region: PhaseSpaceRegion
    physical_coordinates_by_point: Mapping[str, Mapping[str, object]]
    numerical_policy: NumericalPolicy
    base_config_path: Path
    stop_policy: StopPolicy


@dataclass(frozen=True)
class ScanRegionSummary:
    """Cheap catalog metadata for planning/listing without executing physics."""

    scan_id: str
    display_name: str
    description: str
    point_count: int


def list_scan_region_summaries(
    catalog_path: str | Path,
) -> tuple[ScanRegionSummary, ...]:
    """List catalog regions and expanded point counts without building solvers."""

    catalog = load_scan_catalog(Path(catalog_path))
    summaries = []
    for scan_id, definition in catalog["scans"].items():
        _, expanded = expand_scan(catalog, scan_id)
        summaries.append(
            ScanRegionSummary(
                scan_id=str(scan_id),
                display_name=str(definition.get("display_name", scan_id)),
                description=str(definition.get("description", "")),
                point_count=len(expanded),
            )
        )
    return tuple(summaries)


def numerical_policy_from_config(cfg: dict) -> NumericalPolicy:
    """Extract numerical choices without promoting them to physical coordinates."""

    temporal = deepcopy(cfg.get("temporal2d", {}))
    return NumericalPolicy(
        mesh=deepcopy(temporal.get("mesh", {})),
        time_integration=deepcopy(temporal.get("adaptive_time", {})),
        coupling={"mode": "implicit_newton"},
        solver=deepcopy(temporal.get("newton", {})),
    )


def stop_policy_from_definition(definition: Mapping[str, object]) -> StopPolicy:
    """Resolve one explicit campaign stopping rule.

    Existing scan entries that only define ``end_time_s`` retain their historical
    fixed-time behavior. New scans may instead provide a ``stop`` mapping with
    ``mode='fixed_time'`` or ``mode='equilibrium'``. The returned dataclass is
    persisted in the region manifest, so all resolved tolerances/horizons remain
    explicit in the raw campaign output.
    """

    raw = definition.get("stop")
    if raw is None:
        if "end_time_s" not in definition:
            raise ValueError("scan definition needs end_time_s or an explicit stop block")
        return FixedTimeStop(float(definition["end_time_s"]))
    if not isinstance(raw, Mapping):
        raise TypeError("scan stop block must be a mapping")

    mode = str(raw.get("mode", "")).strip().lower()
    if mode == "fixed_time":
        if "end_time_s" in raw:
            end_time_s = raw["end_time_s"]
        elif "end_time_s" in definition:
            end_time_s = definition["end_time_s"]
        else:
            raise ValueError("fixed_time stop needs end_time_s")
        return FixedTimeStop(float(end_time_s))

    if mode == "equilibrium":
        defaults = EquilibriumStop()
        return EquilibriumStop(
            residual_inf_A=float(raw.get("residual_inf_A", defaults.residual_inf_A)),
            min_time_s=float(raw.get("min_time_s", defaults.min_time_s)),
            max_time_s=float(raw.get("max_time_s", defaults.max_time_s)),
            consecutive_steps=int(raw.get("consecutive_steps", defaults.consecutive_steps)),
        )

    raise ValueError("scan stop mode must be 'fixed_time' or 'equilibrium'")


def build_scan_region_plan(
    catalog_path: str | Path,
    scan_id: str,
) -> ScanRegionPlan:
    """Expand one catalog entry into independent executable points.

    ``physical_coordinates_by_point`` contains only the catalog coordinates that
    define the selected physical/operating point. Mesh, timestep and nonlinear
    solver settings remain in ``numerical_policy`` even though the current legacy
    config object passed to the model still contains both categories internally.
    """

    catalog_path = Path(catalog_path)
    catalog = load_scan_catalog(catalog_path)
    definition, expanded = expand_scan(catalog, scan_id)
    base_path, base_cfg = resolve_base_config(catalog_path, definition)
    numerical_policy = numerical_policy_from_config(base_cfg)

    points = []
    coordinates: dict[str, Mapping[str, object]] = {}
    for entry in expanded:
        point_id = str(entry["point_id"])
        parameters = deepcopy(dict(entry["parameters"]))
        cfg = config_for_point(base_cfg, parameters)
        points.append(
            WorldRPCSpec(
                cfg=cfg,
                point_id=point_id,
                label=f"{scan_id}/{point_id}",
                rho_ohm_cm=float(parameters["rho_ohm_cm"]),
                rate_hz_cm2=float(parameters["rate_Hz_cm2"]),
                layout=str(parameters["layout"]),
                spacer_shape=str(parameters["spacer_shape"]),
            )
        )
        coordinates[point_id] = MappingProxyType(parameters)

    region = PhaseSpaceRegion(
        region_id=scan_id,
        points=tuple(points),
        metadata=MappingProxyType(
            {
                "display_name": definition.get("display_name", scan_id),
                "description": definition.get("description", ""),
            }
        ),
    )
    return ScanRegionPlan(
        scan_id=scan_id,
        region=region,
        physical_coordinates_by_point=MappingProxyType(coordinates),
        numerical_policy=numerical_policy,
        base_config_path=base_path,
        stop_policy=stop_policy_from_definition(definition),
    )
