from __future__ import annotations

"""Registry-aware construction of concrete simulation models."""

from copy import deepcopy
from typing import Any

from .midplane_hv import build_midplane_hv_model
from .registry import ProjectRegistry, RegistryError
from .runner2d_nodal_adaptive import build_operating_point_model


def build_case_point_model(
    point: dict[str, Any],
    registry: ProjectRegistry | None = None,
):
    """Build one registry-expanded 2D run point.

    This function intentionally keeps *case* as the phase-space concept. The
    detector codename selects geometry/material/boundary-condition backend;
    rate and resistivity remain operating-point coordinates of the case.

    The registry's validated/resolved environment is copied into the legacy
    configuration bridge so WORLD construction can spatialize it. This keeps
    environment as a physical case coordinate rather than a numerical option.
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

    if backend == "legacy_mrpc":
        return build_operating_point_model(
            cfg,
            rho_ohm_cm,
            rate_hz_cm2,
            layout,
            shape,
        )

    if backend == "legacy_mrpc_midplane_hv":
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
