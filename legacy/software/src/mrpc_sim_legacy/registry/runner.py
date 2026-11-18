from __future__ import annotations

"""Registry-aware construction of concrete simulation models."""

from copy import deepcopy
from typing import Any

from mrpc_sim_legacy.midplane_hv import build_midplane_hv_model
from mrpc_sim_legacy.registry.registry import ProjectRegistry, RegistryError
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import WorldRPCSpec, build_model


WORLD_MRPC_BACKENDS = {"world_mrpc", "legacy_mrpc"}
MIDPLANE_HV_BACKENDS = {"world_mrpc_midplane_hv", "legacy_mrpc_midplane_hv"}


def build_case_point_model(
    point: dict[str, Any],
    registry: ProjectRegistry | None = None,
):
    """Build one registry-expanded 2D run point.

    The registry remains responsible for resolving detector/material/environment
    metadata. Ordinary MRPC points are handed directly to the canonical
    simulation model builder; compatibility runners are intentionally bypassed.

    The ``legacy_mrpc*`` backend strings remain accepted only as registry-file
    compatibility aliases. New detector definitions should use ``world_mrpc``
    or ``world_mrpc_midplane_hv``.
    """

    registry = registry or ProjectRegistry()
    detector_id = str(point["detector_id"])
    detector = registry.detector(detector_id)
    params = point.get("parameters", {})

    try:
        rho_ohm_cm = float(params["rho_ohm_cm"])
        rate_hz_cm2 = float(params["rate_Hz_cm2"])
    except KeyError as exc:
        raise RegistryError(
            "2D registry run points currently require rho_ohm_cm and "
            "rate_Hz_cm2 parameters"
        ) from exc

    spacer = detector.get("geometry", {}).get("spacer", {})
    layout = str(spacer.get("layout", params.get("layout", "staggered")))
    shape = str(spacer.get("shape", params.get("spacer_shape", "disk")))

    cfg = registry.materialize_case_point_config(point)
    cfg["environment"] = deepcopy(point.get("environment", {}))
    backend = str(detector.get("backend", ""))

    if backend in WORLD_MRPC_BACKENDS:
        spec = WorldRPCSpec(
            cfg=cfg,
            point_id=str(point.get("point_id", detector_id)),
            label=str(point.get("label", detector.get("display_name", detector_id))),
            rho_ohm_cm=rho_ohm_cm,
            rate_hz_cm2=rate_hz_cm2,
            layout=layout,
            spacer_shape=shape,
        )
        return build_model(spec)

    if backend in MIDPLANE_HV_BACKENDS:
        return build_midplane_hv_model(
            cfg,
            rho_ohm_cm,
            rate_hz_cm2,
            layout,
            shape,
        )

    raise RegistryError(
        f"Detector {detector_id!r} backend {backend!r} is not supported by "
        "build_case_point_model"
    )
