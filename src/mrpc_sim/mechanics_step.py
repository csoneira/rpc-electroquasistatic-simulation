from __future__ import annotations

"""Step 3 of the slow RPC superstep: WORLD electromechanical response.

This module promotes the existing one-way electromechanical utilities into an
explicit Step-3 interface.  It deliberately separates three operations:

1. derive the mechanical traction carried by the media adjacent to each
   resistive plate from the current WORLD environment and EQS potential;
2. solve a selectable small-deflection structural backend;
3. return a geometry-update proposal that a later remeshing/coupling layer can
   apply without hiding an approximation inside the EQS solver.

The current structural backend is the existing unit-depth beam model.  It is a
mechanism/architecture backend, not a full finite-width plate/contact model.
Mechanics is disabled unless ``cfg['mechanics']['enabled']`` is true.
"""

from dataclasses import dataclass
from typing import Mapping

import numpy as np

from .electromechanics import (
    BeamSolution,
    gaussian_regularize_profile,
    maxwell_quantities_pa,
    solve_simply_supported_beam,
)
from .geometry2d import spacer_centers_by_gap_mm
from .world import World2D, WorldDefinitionError, WorldRegion2D
from .world_environment import WORLD_FILL_REGION_ID, RegionEnvironmentState


OUTSIDE_WORLD_REGION_ID = "__outside_world_not_modelled__"


@dataclass(frozen=True)
class WorldMechanicalLoadMap2D:
    """Element-centred mechanical stress terms derived from WORLD + V."""

    maxwell_Tzz_Pa: np.ndarray
    pressure_Pa: np.ndarray
    pressure_known: np.ndarray
    total_sigma_zz_Pa: np.ndarray


@dataclass(frozen=True)
class PlateLoadProfile:
    """Signed +z load on one resistive plate as a function of x."""

    plate_region_id: str
    plate_index: int
    x_m: np.ndarray
    bottom_medium_region_id: np.ndarray
    top_medium_region_id: np.ndarray
    maxwell_bottom_Pa: np.ndarray
    maxwell_top_Pa: np.ndarray
    pressure_bottom_Pa: np.ndarray
    pressure_top_Pa: np.ndarray
    pressure_known: np.ndarray
    electrostatic_line_load_N_m: np.ndarray
    pressure_line_load_N_m: np.ndarray
    total_line_load_N_m: np.ndarray


@dataclass(frozen=True)
class PlateBeamResponse:
    """Small-deflection beam response of one plate between two supports."""

    plate_region_id: str
    plate_index: int
    support_positions_m: tuple[float, float]
    x_m: np.ndarray
    line_load_raw_N_m: np.ndarray
    line_load_regularized_N_m: np.ndarray
    euler_bernoulli: BeamSolution
    timoshenko: BeamSolution
    selected_theory: str

    @property
    def selected(self) -> BeamSolution:
        if self.selected_theory == "euler_bernoulli":
            return self.euler_bernoulli
        if self.selected_theory == "timoshenko":
            return self.timoshenko
        raise ValueError(f"unknown selected beam theory {self.selected_theory!r}")


@dataclass(frozen=True)
class WorldGeometryUpdateProposal:
    """Piecewise vertical displacement proposed for one WORLD region.

    The present WORLD rasterizer represents the canonical RPC with axis-aligned
    material regions.  A bent plate is therefore returned as an explicit
    proposal instead of being approximated as a rigidly translated box.
    """

    region_id: str
    x_m: np.ndarray
    displacement_z_m: np.ndarray
    reference_z_min_m: float
    reference_z_max_m: float
    preserve_thickness: bool = True

    @property
    def max_abs_displacement_m(self) -> float:
        return float(np.max(np.abs(self.displacement_z_m)))


@dataclass(frozen=True)
class MechanicalStepResult:
    """Output boundary of Step 3."""

    enabled: bool
    reference_world: World2D
    load_map: WorldMechanicalLoadMap2D | None
    plate_loads: tuple[PlateLoadProfile, ...]
    beam_responses: tuple[PlateBeamResponse, ...]
    geometry_updates: tuple[WorldGeometryUpdateProposal, ...]
    remesh_required: bool
    potential_transfer_required: bool
    notes: tuple[str, ...] = ()



def _state_pressure_for_mechanics(
    state: RegionEnvironmentState,
) -> tuple[float, bool]:
    """Return pressure contribution and whether it is physically specified.

    Solids carry no thermodynamic fluid pressure, so their contribution is
    exactly zero.  Gas/liquid pressure is known only when explicitly supplied.
    An unspecified phase with no pressure remains unknown rather than becoming
    an implicit atmosphere or vacuum.
    """

    if state.phase == "solid":
        return 0.0, True
    if state.pressure_Pa is not None:
        return float(state.pressure_Pa), True
    if state.phase in {"gas", "liquid", "unspecified"}:
        return np.nan, False
    return np.nan, False



def mechanical_load_map(model, potential_V: np.ndarray) -> WorldMechanicalLoadMap2D:
    """Compute Maxwell and pressure normal stresses over the full meshed WORLD."""

    V = np.asarray(potential_V, dtype=float)
    if V.shape != (model.N,):
        raise ValueError("mechanics potential must be the model nodal vector")
    ex, ez, _ = model.field_elements(V)
    _, maxwell_Tzz, _ = maxwell_quantities_pa(ex, ez, model.epsr_elem)

    pressure = np.full(maxwell_Tzz.shape, np.nan, dtype=float)
    known = np.zeros(maxwell_Tzz.shape, dtype=bool)
    environment = model.world.environment
    if environment is None:
        total = np.full(maxwell_Tzz.shape, np.nan, dtype=float)
        return WorldMechanicalLoadMap2D(maxwell_Tzz, pressure, known, total)

    for region_id in np.unique(model.world_region_id_elem):
        region_id = str(region_id)
        state = environment.state_for_region(region_id)
        value, is_known = _state_pressure_for_mechanics(state)
        mask = model.world_region_id_elem == region_id
        pressure[mask] = value
        known[mask] = is_known

    total = np.where(known, maxwell_Tzz - pressure, np.nan)
    return WorldMechanicalLoadMap2D(maxwell_Tzz, pressure, known, total)



def _outside_face_arrays(n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    region = np.full(n, OUTSIDE_WORLD_REGION_ID, dtype=object)
    maxwell = np.zeros(n, dtype=float)
    pressure = np.zeros(n, dtype=float)
    known = np.ones(n, dtype=bool)
    return region, maxwell, pressure, known



def _adjacent_face_arrays(
    model,
    loads: WorldMechanicalLoadMap2D,
    *,
    z_face_m: float,
    side: str,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Sample the WORLD element immediately outside one horizontal plate face."""

    z_elem = 0.5 * (model.z[:-1] + model.z[1:])
    if side == "bottom":
        candidates = np.flatnonzero(z_elem < z_face_m - 1e-15)
        if not len(candidates):
            return _outside_face_arrays(model.nx - 1)
        row = int(candidates[-1])
    elif side == "top":
        candidates = np.flatnonzero(z_elem > z_face_m + 1e-15)
        if not len(candidates):
            return _outside_face_arrays(model.nx - 1)
        row = int(candidates[0])
    else:
        raise ValueError("side must be 'bottom' or 'top'")

    return (
        np.asarray(model.world_region_id_elem[row], dtype=object),
        np.asarray(loads.maxwell_Tzz_Pa[row], dtype=float),
        np.asarray(loads.pressure_Pa[row], dtype=float),
        np.asarray(loads.pressure_known[row], dtype=bool),
    )



def _resistive_plates(world: World2D) -> list[WorldRegion2D]:
    plates = [region for region in world.regions if region.role == "resistive_plate"]
    plates.sort(key=lambda region: int(region.metadata.get("plate_index", 0)))
    return plates



def plate_load_profiles(
    model,
    potential_V: np.ndarray,
    *,
    include_pressure: bool = True,
) -> tuple[WorldMechanicalLoadMap2D, tuple[PlateLoadProfile, ...]]:
    """Return the signed global-z load profile of every resistive plate.

    For each plate the media immediately above and below are sampled from WORLD.
    The mechanical Cauchy normal stress represented here is

        sigma_zz = T_zz - p,

    and the net +z plate load per unit x length is

        q_z = (sigma_zz_top - sigma_zz_bottom) * beam_width.

    ``model.depth`` is the current 2D out-of-plane width.
    """

    loads = mechanical_load_map(model, potential_V)
    x_elem = 0.5 * (model.x[:-1] + model.x[1:])
    width_m = float(model.depth)
    profiles: list[PlateLoadProfile] = []

    for plate in _resistive_plates(model.world):
        bottom_id, bottom_T, bottom_p, bottom_known = _adjacent_face_arrays(
            model, loads, z_face_m=plate.bounds.z_min_m, side="bottom"
        )
        top_id, top_T, top_p, top_known = _adjacent_face_arrays(
            model, loads, z_face_m=plate.bounds.z_max_m, side="top"
        )
        on_plate = (
            (x_elem >= plate.bounds.x_min_m - 1e-15)
            & (x_elem <= plate.bounds.x_max_m + 1e-15)
        )
        electrostatic = width_m * (top_T - bottom_T)
        pressure_known = top_known & bottom_known
        pressure_line = width_m * (-top_p + bottom_p)
        if include_pressure:
            total = electrostatic + pressure_line
            total = np.where(pressure_known, total, np.nan)
        else:
            total = electrostatic.copy()
            pressure_line = np.zeros_like(total)
            pressure_known = np.ones_like(pressure_known)

        # Outside the physical plate span there is no plate load to solve.
        electrostatic = np.where(on_plate, electrostatic, 0.0)
        pressure_line = np.where(on_plate, pressure_line, 0.0)
        total = np.where(on_plate, total, 0.0)
        pressure_known = np.where(on_plate, pressure_known, True)

        profiles.append(
            PlateLoadProfile(
                plate_region_id=plate.region_id,
                plate_index=int(plate.metadata.get("plate_index", len(profiles))),
                x_m=x_elem.copy(),
                bottom_medium_region_id=bottom_id,
                top_medium_region_id=top_id,
                maxwell_bottom_Pa=bottom_T,
                maxwell_top_Pa=top_T,
                pressure_bottom_Pa=bottom_p,
                pressure_top_Pa=top_p,
                pressure_known=pressure_known,
                electrostatic_line_load_N_m=electrostatic,
                pressure_line_load_N_m=pressure_line,
                total_line_load_N_m=total,
            )
        )

    return loads, tuple(profiles)



def _support_positions_m(model, mechanics: Mapping[str, object], gap_index: int) -> tuple[float, float]:
    explicit = mechanics.get("support_positions_mm")
    if explicit is not None:
        values = np.asarray(explicit, dtype=float)
        if values.shape != (2,) or not np.all(np.isfinite(values)):
            raise WorldDefinitionError("mechanics.support_positions_mm must contain two finite values")
        supports = tuple(np.sort(values * 1e-3 + model.detector_origin_x_m))
    else:
        centers = np.asarray(
            spacer_centers_by_gap_mm(model.cfg, model.layout)[gap_index], dtype=float
        )
        if centers.shape != (2,):
            raise WorldDefinitionError(
                "beam mechanics requires exactly two supports in the selected gap, "
                "or explicit mechanics.support_positions_mm"
            )
        supports = tuple(np.sort(centers * 1e-3 + model.detector_origin_x_m))
    if not supports[1] > supports[0]:
        raise WorldDefinitionError("mechanical support positions must be distinct")
    return float(supports[0]), float(supports[1])



def _beam_response(
    model,
    profile: PlateLoadProfile,
    plate: WorldRegion2D,
    mechanics: Mapping[str, object],
    supports_m: tuple[float, float],
) -> PlateBeamResponse:
    raw = np.asarray(profile.total_line_load_N_m, dtype=float)
    selected = (profile.x_m >= supports_m[0]) & (profile.x_m <= supports_m[1])
    if not np.all(np.isfinite(raw[selected])):
        raise WorldDefinitionError(
            f"plate {plate.region_id!r} has unknown pressure within the mechanical span; "
            "specify the WORLD environment or use load_model='maxwell_normal'"
        )

    sigma_mm = float(mechanics.get("pressure_regularization_sigma_mm", 0.25))
    if not np.isfinite(sigma_mm) or sigma_mm <= 0.0:
        raise WorldDefinitionError("mechanical pressure regularization sigma must be positive")
    regularized = gaussian_regularize_profile(
        profile.x_m,
        raw,
        np.diff(model.x),
        sigma_m=sigma_mm * 1e-3,
        preserve_between_m=supports_m,
    )

    n_nodes = int(mechanics.get("beam_nodes", 401))
    if n_nodes < 3:
        raise WorldDefinitionError("mechanics.beam_nodes must be at least 3")
    beam_x = np.linspace(supports_m[0], supports_m[1], n_nodes)
    beam_load = np.interp(beam_x, profile.x_m, regularized)

    E = float(mechanics.get("youngs_modulus_Pa", 70e9))
    nu = float(mechanics.get("poisson_ratio", 0.22))
    width = float(mechanics.get("beam_width_m", model.depth))
    kappa = float(mechanics.get("shear_correction_factor", 5.0 / 6.0))
    thickness = float(plate.bounds.height_m)
    if not (-1.0 < nu < 0.5):
        raise WorldDefinitionError("mechanics.poisson_ratio must lie between -1 and 0.5")
    G = E / (2.0 * (1.0 + nu))

    eb = solve_simply_supported_beam(beam_x, beam_load, E, width, thickness)
    timo = solve_simply_supported_beam(
        beam_x,
        beam_load,
        E,
        width,
        thickness,
        shear_modulus_pa=G,
        shear_correction_factor=kappa,
    )
    theory = str(mechanics.get("beam_theory", "timoshenko"))
    if theory not in {"euler_bernoulli", "timoshenko"}:
        raise WorldDefinitionError(
            "mechanics.beam_theory must be 'euler_bernoulli' or 'timoshenko'"
        )
    return PlateBeamResponse(
        plate_region_id=plate.region_id,
        plate_index=profile.plate_index,
        support_positions_m=supports_m,
        x_m=beam_x,
        line_load_raw_N_m=np.interp(beam_x, profile.x_m, raw),
        line_load_regularized_N_m=beam_load,
        euler_bernoulli=eb,
        timoshenko=timo,
        selected_theory=theory,
    )



def run_step3_mechanics(model, potential_V: np.ndarray) -> MechanicalStepResult:
    """Run the currently implemented Step-3 mechanical backend.

    Absence of a ``mechanics`` block is equivalent to ``enabled=false``.  When
    enabled, ``gap_index`` selects the two plates bounding one gap and the two
    spacer/support locations used by the present beam backend.
    """

    mechanics = model.cfg.get("mechanics", {}) or {}
    if not bool(mechanics.get("enabled", False)):
        return MechanicalStepResult(
            enabled=False,
            reference_world=model.world,
            load_map=None,
            plate_loads=(),
            beam_responses=(),
            geometry_updates=(),
            remesh_required=False,
            potential_transfer_required=False,
            notes=("mechanics disabled",),
        )

    backend = str(mechanics.get("backend", "beam_2d"))
    if backend != "beam_2d":
        raise WorldDefinitionError("only mechanics.backend='beam_2d' is currently implemented")
    load_model = str(mechanics.get("load_model", "maxwell_plus_pressure"))
    if load_model not in {"maxwell_normal", "maxwell_plus_pressure"}:
        raise WorldDefinitionError(
            "mechanics.load_model must be 'maxwell_normal' or 'maxwell_plus_pressure'"
        )
    include_pressure = load_model == "maxwell_plus_pressure"

    load_map, profiles = plate_load_profiles(
        model, potential_V, include_pressure=include_pressure
    )
    gap_index = int(mechanics.get("gap_index", 0))
    if not 0 <= gap_index < model.n_gaps:
        raise WorldDefinitionError("mechanics.gap_index lies outside the detector gap range")
    selected_plate_indices = {gap_index, gap_index + 1}
    supports = _support_positions_m(model, mechanics, gap_index)

    profile_by_index = {profile.plate_index: profile for profile in profiles}
    plate_by_index = {
        int(plate.metadata.get("plate_index", -1)): plate
        for plate in _resistive_plates(model.world)
    }
    responses: list[PlateBeamResponse] = []
    updates: list[WorldGeometryUpdateProposal] = []
    for plate_index in sorted(selected_plate_indices):
        if plate_index not in profile_by_index or plate_index not in plate_by_index:
            raise WorldDefinitionError(
                f"mechanics could not resolve resistive plate index {plate_index}"
            )
        response = _beam_response(
            model,
            profile_by_index[plate_index],
            plate_by_index[plate_index],
            mechanics,
            supports,
        )
        responses.append(response)
        selected_solution = response.selected
        plate = plate_by_index[plate_index]
        updates.append(
            WorldGeometryUpdateProposal(
                region_id=plate.region_id,
                x_m=selected_solution.x_m.copy(),
                displacement_z_m=selected_solution.deflection_m.copy(),
                reference_z_min_m=plate.bounds.z_min_m,
                reference_z_max_m=plate.bounds.z_max_m,
                preserve_thickness=True,
            )
        )

    max_disp = max((update.max_abs_displacement_m for update in updates), default=0.0)
    min_gap = min((hi - lo for lo, hi in model.gap_bounds_z_m), default=np.inf)
    small_limit = float(mechanics.get("small_deflection_limit_fraction_of_gap", 0.10))
    notes = [
        "geometry updates are piecewise plate deflections; they are not yet rasterized back into the canonical axis-aligned RPC source geometry",
        "applying a nonzero geometry update requires remeshing and transfer/reconstruction of V before the next electrical superstep",
    ]
    if np.isfinite(min_gap) and max_disp > small_limit * min_gap:
        notes.append(
            "selected beam response exceeds the configured small-deflection fraction of the gas gap"
        )

    changed = bool(max_disp > 0.0)
    return MechanicalStepResult(
        enabled=True,
        reference_world=model.world,
        load_map=load_map,
        plate_loads=profiles,
        beam_responses=tuple(responses),
        geometry_updates=tuple(updates),
        remesh_required=changed,
        potential_transfer_required=changed,
        notes=tuple(notes),
    )
