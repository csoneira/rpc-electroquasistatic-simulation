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
from .simulation import FixedTimeStop, PhaseSpaceRegion, WorldRPCSpec


@dataclass(frozen=True)
class ScanRegionPlan:
    """Catalog-derived region plus provenance and separate numerical policy."""

    scan_id: str
    region: PhaseSpaceRegion
    physical_coordinates_by_point: Mapping[str, Mapping[str, object]]
    numerical_policy: NumericalPolicy
    base_config_path: Path
    stop_policy: FixedTimeStop


def numerical_policy_from_config(cfg: dict) -> NumericalPolicy:
    """Extract numerical choices without promoting them to physical coordinates."""

    temporal = deepcopy(cfg.get("temporal2d", {}))
    return NumericalPolicy(
        mesh=deepcopy(temporal.get("mesh", {})),
        time_integration=deepcopy(temporal.get("adaptive_time", {})),
        coupling={"mode": "implicit_newton"},
        solver=deepcopy(temporal.get("newton", {})),
    )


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
        stop_policy=FixedTimeStop(float(definition["end_time_s"])),
    )
