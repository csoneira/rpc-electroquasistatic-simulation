from __future__ import annotations

"""Configured charge-closure and transport evaluations for Step 1."""

import numpy as np

from mrpc_sim.stage1_run.step_1_deposition.charge_closures import (
    configured_charge_closure_id, evaluate_active_charge_closure,
)
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import (
    DepositionError, DepositionResult, LocalGapColumnGeometry,
    SurfaceDepositionComponent, SurfaceDepositionKernel,
)
from mrpc_sim.stage1_run.step_1_deposition.deposition_geometry import (
    _append_sparse_entry, _build_sparse,
    _extended_receiver_layout,
    _gaussian_destination_weights, _mc_destination_weights, _plate_row,
)


ZERO_SPREAD_BACKEND = "local_gap_column_qE_zero_spread"

GAUSSIAN_SPECIES_SPREAD_BACKEND = "local_gap_column_qE_gaussian_species_spread"

LIGHTWEIGHT_MONTE_CARLO_BACKEND = "local_gap_column_qE_lightweight_monte_carlo"

def configured_deposition_backend(cfg: dict) -> str:
    block = cfg.get("deposition", {}) or {}
    return str(block.get("backend", ZERO_SPREAD_BACKEND))

def validate_deposition_geometry_compatibility(
    cfg: dict, *, spacer_shape: str
) -> None:
    """Reject geometry/transport combinations unsupported by Step 1.

    WORLD construction remains independent of the deposition model. This
    compatibility check belongs at the model boundary where both inputs are
    available.
    """

    geometry = cfg.get("geometry", {}) or {}
    profile = str(geometry.get("disk_profile", "flat")).strip().lower()
    if (
        spacer_shape == "disk"
        and profile == "trapezoid"
        and configured_deposition_backend(cfg) != ZERO_SPREAD_BACKEND
    ):
        raise DepositionError(
            "trapezoidal disk spacers currently support only the zero-spread "
            "deposition backend; finite-spread spacer receivers still assume "
            "vertical disk side faces"
        )

def _species_spread_settings(cfg: dict) -> tuple[float, float, float, bool]:
    block = cfg.get("deposition", {}) or {}
    spread = block.get("gaussian_species_spread", {}) or {}

    electron_sigma_m = float(spread.get("electron_sigma_mm", 0.20)) * 1e-3
    ion_sigma_m = float(spread.get("ion_sigma_mm", 0.05)) * 1e-3
    truncate_sigma = float(spread.get("truncate_sigma", 4.0))
    respect_blocked_segments = bool(spread.get("respect_blocked_segments", True))

    if (
        not np.isfinite(electron_sigma_m)
        or not np.isfinite(ion_sigma_m)
        or electron_sigma_m < 0.0
        or ion_sigma_m < 0.0
    ):
        raise DepositionError("electron/ion spread sigmas must be finite and non-negative")
    if not np.isfinite(truncate_sigma) or truncate_sigma <= 0.0:
        raise DepositionError("deposition spread truncate_sigma must be finite and positive")
    return (
        electron_sigma_m,
        ion_sigma_m,
        truncate_sigma,
        respect_blocked_segments,
    )

def _light_mc_settings(cfg: dict) -> tuple[float, float, float, bool, int, int]:
    dep = cfg.get("deposition", {}) or {}
    block = dep.get("lightweight_monte_carlo", {}) or {}
    gaussian = dep.get("gaussian_species_spread", {}) or {}

    electron_sigma_m = float(
        block.get("electron_sigma_mm", gaussian.get("electron_sigma_mm", 0.20))
    ) * 1e-3
    ion_sigma_m = float(
        block.get("ion_sigma_mm", gaussian.get("ion_sigma_mm", 0.05))
    ) * 1e-3
    truncate_sigma = float(
        block.get("truncate_sigma", gaussian.get("truncate_sigma", 4.0))
    )
    respect = bool(
        block.get(
            "respect_blocked_segments",
            gaussian.get("respect_blocked_segments", True),
        )
    )
    samples = int(block.get("samples_per_species", 256))
    seed = int(block.get("seed", 1729))

    if electron_sigma_m < 0.0 or ion_sigma_m < 0.0:
        raise DepositionError("Monte-Carlo species sigmas must be non-negative")
    if not np.isfinite(electron_sigma_m) or not np.isfinite(ion_sigma_m):
        raise DepositionError("Monte-Carlo species sigmas must be finite")
    if not np.isfinite(truncate_sigma) or truncate_sigma <= 0.0:
        raise DepositionError("Monte-Carlo truncate_sigma must be finite and positive")
    if samples <= 0:
        raise DepositionError("samples_per_species must be positive")
    if seed < 0:
        raise DepositionError("Monte-Carlo seed must be non-negative")
    return (
        electron_sigma_m,
        ion_sigma_m,
        truncate_sigma,
        respect,
        samples,
        seed,
    )

def _local_gap_species_kernel(
    *,
    geometry: LocalGapColumnGeometry,
    field_sign: np.ndarray,
    amplitude_C_per_event: np.ndarray,
    backend_id: str,
    electron_sigma_m: float,
    ion_sigma_m: float,
    truncate_sigma: float,
    respect_blocked_segments: bool,
    include_components: bool,
    transport: str,
    mc_samples: int = 256,
    mc_seed: int = 1729,
) -> SurfaceDepositionKernel:
    """Build a local-gap K with explicit physical surface receivers."""

    sign = np.asarray(field_sign, dtype=float)
    amplitude = np.asarray(amplitude_C_per_event, dtype=float)
    if sign.shape != geometry.source_shape or amplitude.shape != geometry.source_shape:
        raise DepositionError("field sign and event amplitude must share source shape")
    if np.any(~np.isfinite(sign)) or np.any(~np.isfinite(amplitude)):
        raise DepositionError("field sign and event amplitude must be finite")
    if np.any(~np.isin(sign, (-1.0, 0.0, 1.0))):
        raise DepositionError("field sign entries must be -1, 0, or +1")
    if include_components and np.any(amplitude < 0.0):
        raise DepositionError("physical deposition component amplitudes must be non-negative")

    if geometry.fractional_patch_area_m2 is not None and transport != "zero":
        raise DepositionError("fractional patches currently support only zero-spread transport")
    finite_transport = (
        electron_sigma_m > 0.0 or ion_sigma_m > 0.0 or transport == "monte_carlo"
    )
    include_spacers = finite_transport and np.any(geometry.spacer_columns)
    (
        source_area,
        receiver_nodes,
        receiver_area,
        surface_ids,
        receiver_kinds,
        receiver_metadata,
        spacer_rows,
    ) = _extended_receiver_layout(
        geometry,
        include_spacer_surfaces=include_spacers,
    )

    n_sources = int(np.prod(geometry.source_shape))
    nx = geometry.source_shape[1]
    n_receivers = len(receiver_nodes)

    total_rows: list[int] = []
    total_cols: list[int] = []
    total_vals: list[float] = []
    ion_rows: list[int] = []
    ion_cols: list[int] = []
    ion_vals: list[float] = []
    electron_rows: list[int] = []
    electron_cols: list[int] = []
    electron_vals: list[float] = []

    def destinations(
        *,
        g: int,
        i: int,
        sigma: float,
        endpoint_side: str,
        species_code: int,
    ) -> dict[int, float]:
        if transport == "zero":
            return {
                _plate_row(
                    geometry,
                    gap_index=g,
                    x_index=i,
                    side=endpoint_side,
                ): 1.0
            }
        if transport == "gaussian":
            return _gaussian_destination_weights(
                geometry,
                gap_index=g,
                source_i=i,
                sigma_m=sigma,
                truncate_sigma=truncate_sigma,
                respect_blocked_segments=respect_blocked_segments,
                spacer_rows=spacer_rows,
                endpoint_side=endpoint_side,
            )
        if transport == "monte_carlo":
            return _mc_destination_weights(
                geometry,
                gap_index=g,
                source_i=i,
                sigma_m=sigma,
                truncate_sigma=truncate_sigma,
                respect_blocked_segments=respect_blocked_segments,
                spacer_rows=spacer_rows,
                endpoint_side=endpoint_side,
                samples=mc_samples,
                seed=mc_seed,
                species_code=species_code,
            )
        raise DepositionError(f"unsupported transport mode {transport!r}")

    for g in range(geometry.source_shape[0]):
        for i in range(nx):
            source = g * nx + i
            value = float(amplitude[g, i])
            source_sign = int(sign[g, i])
            if value == 0.0 or source_sign == 0:
                continue
            if source_area[source] == 0.0 or geometry.blocked_columns[g, i]:
                raise DepositionError(
                    "inactive/zero-area source bins must have zero event amplitude"
                )

            ion_side = "lower" if source_sign > 0 else "upper"
            electron_side = "upper" if source_sign > 0 else "lower"
            ion_dest = destinations(
                g=g,
                i=i,
                sigma=ion_sigma_m,
                endpoint_side=ion_side,
                species_code=1,
            )
            electron_dest = destinations(
                g=g,
                i=i,
                sigma=electron_sigma_m,
                endpoint_side=electron_side,
                species_code=2,
            )

            for row, fraction in ion_dest.items():
                entry = value * float(fraction) / receiver_area[row]
                _append_sparse_entry(total_rows, total_cols, total_vals, row, source, entry)
                if include_components:
                    _append_sparse_entry(ion_rows, ion_cols, ion_vals, row, source, entry)

            for row, fraction in electron_dest.items():
                entry = -value * float(fraction) / receiver_area[row]
                _append_sparse_entry(total_rows, total_cols, total_vals, row, source, entry)
                if include_components:
                    _append_sparse_entry(
                        electron_rows,
                        electron_cols,
                        electron_vals,
                        row,
                        source,
                        entry,
                    )

    shape = (n_receivers, n_sources)
    total = _build_sparse(total_rows, total_cols, total_vals, shape)
    components: tuple[SurfaceDepositionComponent, ...] = ()
    if include_components:
        components = (
            SurfaceDepositionComponent(
                "positive_ion",
                _build_sparse(ion_rows, ion_cols, ion_vals, shape),
            ),
            SurfaceDepositionComponent(
                "electron",
                _build_sparse(electron_rows, electron_cols, electron_vals, shape),
            ),
        )

    return SurfaceDepositionKernel(
        K_sigma_C_m2_per_event=total,
        receiver_nodes=receiver_nodes,
        receiver_area_m2=receiver_area,
        source_area_m2=source_area,
        n_eqs_nodes=geometry.n_eqs_nodes,
        source_shape=geometry.source_shape,
        backend_id=backend_id,
        components=components,
        receiver_surface_ids=surface_ids,
        receiver_kinds=receiver_kinds,
        receiver_metadata=receiver_metadata,
    )

def _evaluate_qe_backend(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
    backend_id: str,
    electron_sigma_m: float,
    ion_sigma_m: float,
    truncate_sigma: float,
    respect_blocked_segments: bool,
    transport: str,
    mc_samples: int = 256,
    mc_seed: int = 1729,
    structural_polarity: int | None = None,
) -> DepositionResult:
    E = np.asarray(E_V_m, dtype=float)
    if E.shape != geometry.source_shape:
        raise DepositionError(
            f"E shape {E.shape} does not match local source shape {geometry.source_shape}"
        )
    if not np.isfinite(E0_V_m) or E0_V_m <= 0.0:
        raise DepositionError("E0_V_m must be finite and positive")
    flux_x = np.asarray(local_flux_Hz_cm2, dtype=float)
    if flux_x.shape != (geometry.source_shape[1],):
        raise DepositionError("local flux must have one value per x column")
    if np.any(~np.isfinite(flux_x)) or np.any(flux_x < 0.0):
        raise DepositionError("local flux must be finite and non-negative")

    if structural_polarity is None:
        ratio = np.abs(E) / float(E0_V_m)
        charge_C, dcharge_C = evaluate_active_charge_closure(ratio, cfg, geometry.blocked_columns)
        charge_C = np.asarray(charge_C, dtype=float).copy()
        dcharge_C = np.asarray(dcharge_C, dtype=float).copy()
        sign = np.sign(E)
    else:
        if structural_polarity not in (-1, 1):
            raise DepositionError("structural polarity must be -1 or +1")
        # A unit amplitude on every enabled source exposes its transport
        # connections even if the physical closure is zero at the seed.
        charge_C = ((flux_x[None, :] > 0.0) & (geometry.patch_area_m2 > 0.0)).astype(float)
        dcharge_C = np.zeros_like(charge_C)
        sign = np.full(geometry.source_shape, structural_polarity)
    charge_C[geometry.blocked_columns] = 0.0
    dcharge_C[geometry.blocked_columns] = 0.0

    kernel = _local_gap_species_kernel(
        geometry=geometry,
        field_sign=sign,
        amplitude_C_per_event=charge_C,
        backend_id=backend_id,
        electron_sigma_m=electron_sigma_m,
        ion_sigma_m=ion_sigma_m,
        truncate_sigma=truncate_sigma,
        respect_blocked_segments=respect_blocked_segments,
        include_components=True,
        transport=transport,
        mc_samples=mc_samples,
        mc_seed=mc_seed,
    )

    # At zero signed field, the right and left derivatives coincide when
    # q(0)=0 and the negative-polarity transport column is the negative of
    # the positive-polarity column. This holds for local transport, both
    # zero-width species (including MC), and equal-width deterministic
    # Gaussian transport. Equal nonzero MC widths do not guarantee this:
    # independent species seeds can yield different sampled destinations.
    # Encode the common slope with positive orientation in D only.
    # Otherwise retain the zero Newton-linearization convention.
    symmetric_transport = (
        transport == "zero"
        or electron_sigma_m == ion_sigma_m == 0.0
        or (transport == "gaussian" and electron_sigma_m == ion_sigma_m)
    )
    derivative_sign = sign
    if symmetric_transport:
        derivative_sign = np.where((sign == 0.0) & (charge_C == 0.0)
                                   & (dcharge_C != 0.0), 1.0, sign)
    derivative_kernel = _local_gap_species_kernel(
        geometry=geometry,
        field_sign=derivative_sign,
        amplitude_C_per_event=dcharge_C,
        backend_id=f"{backend_id}:dq_dratio",
        electron_sigma_m=electron_sigma_m,
        ion_sigma_m=ion_sigma_m,
        truncate_sigma=truncate_sigma,
        respect_blocked_segments=respect_blocked_segments,
        include_components=False,
        transport=transport,
        mc_samples=mc_samples,
        mc_seed=mc_seed,
    )

    flux_Hz_cm2 = np.broadcast_to(flux_x[None, :], geometry.source_shape)
    flux_Hz_m2 = flux_Hz_cm2 * 1e4
    accounting = kernel.integrate_flux_accounting_Hz_m2(flux_Hz_m2)
    current_A = np.asarray(accounting["nodal_current_A"], dtype=float)
    receiver_current_A = np.asarray(accounting["receiver_current_A"], dtype=float)
    dcurrent_dratio = derivative_kernel.nodal_current_operator_A_per_source(
        flux_Hz_m2
    )

    gap_j_A_cm2 = sign * flux_Hz_cm2 * charge_C
    dgap_j_dratio_A_cm2 = flux_Hz_cm2 * dcharge_C

    return DepositionResult(
        current_A=current_A,
        gap_current_density_A_cm2=gap_j_A_cm2,
        charge_C_per_event=charge_C,
        dcharge_dratio_C=dcharge_C,
        dcurrent_density_dratio_A_cm2=dgap_j_dratio_A_cm2,
        dcurrent_dratio_A_per_source=dcurrent_dratio,
        field_sign=sign,
        kernel=kernel,
        closure_id=configured_charge_closure_id(cfg),
        receiver_current_A=receiver_current_A,
        derivative_kernel=(derivative_kernel if np.any(kernel.unassembled_receiver_mask)
                           else None),
    )

def evaluate_local_gap_column_deposition(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
    structural_polarity: int | None = None,
) -> DepositionResult:
    """Evaluate the historical local q(E), zero-spread compatibility backend."""

    return _evaluate_qe_backend(
        E_V_m=E_V_m,
        E0_V_m=E0_V_m,
        local_flux_Hz_cm2=local_flux_Hz_cm2,
        geometry=geometry,
        cfg=cfg,
        structural_polarity=structural_polarity,
        backend_id=ZERO_SPREAD_BACKEND,
        electron_sigma_m=0.0,
        ion_sigma_m=0.0,
        truncate_sigma=1.0,
        respect_blocked_segments=True,
        transport="zero",
    )

def evaluate_gaussian_species_spread_deposition(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
    structural_polarity: int | None = None,
) -> DepositionResult:
    """Evaluate q(E) with deterministic species spreading and spacer interception.

    The Gaussian distribution is normalized before spacer interception. Charge
    whose trajectory enters/crosses a spacer is assigned to the corresponding
    first-hit spacer side receiver; it is never redistributed onto remaining
    glass surface.
    """

    electron_sigma_m, ion_sigma_m, truncate_sigma, respect = (
        _species_spread_settings(cfg)
    )
    return _evaluate_qe_backend(
        E_V_m=E_V_m,
        E0_V_m=E0_V_m,
        local_flux_Hz_cm2=local_flux_Hz_cm2,
        geometry=geometry,
        cfg=cfg,
        structural_polarity=structural_polarity,
        backend_id=GAUSSIAN_SPECIES_SPREAD_BACKEND,
        electron_sigma_m=electron_sigma_m,
        ion_sigma_m=ion_sigma_m,
        truncate_sigma=truncate_sigma,
        respect_blocked_segments=respect,
        transport="gaussian",
    )

def evaluate_lightweight_monte_carlo_deposition(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
    structural_polarity: int | None = None,
) -> DepositionResult:
    """Evaluate q(E) using a fixed-seed extremely lightweight transport MC.

    For each active source bin and carrier species, a small number of lateral
    endpoint displacements is sampled from a truncated Gaussian. Samples that
    encounter a spacer are assigned to the first spacer side hit. The fixed seed
    makes the generated K deterministic across Newton evaluations, so the
    analytic q(E) derivative remains usable.
    """

    (
        electron_sigma_m,
        ion_sigma_m,
        truncate_sigma,
        respect,
        samples,
        seed,
    ) = _light_mc_settings(cfg)
    return _evaluate_qe_backend(
        E_V_m=E_V_m,
        E0_V_m=E0_V_m,
        local_flux_Hz_cm2=local_flux_Hz_cm2,
        geometry=geometry,
        cfg=cfg,
        structural_polarity=structural_polarity,
        backend_id=LIGHTWEIGHT_MONTE_CARLO_BACKEND,
        electron_sigma_m=electron_sigma_m,
        ion_sigma_m=ion_sigma_m,
        truncate_sigma=truncate_sigma,
        respect_blocked_segments=respect,
        transport="monte_carlo",
        mc_samples=samples,
        mc_seed=seed,
    )

def evaluate_gap_column_deposition(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
    structural_polarity: int | None = None,
) -> DepositionResult:
    """Dispatch the configured local-gap Step-1 K generator."""

    backend = configured_deposition_backend(cfg)
    kwargs = dict(
        E_V_m=E_V_m,
        E0_V_m=E0_V_m,
        local_flux_Hz_cm2=local_flux_Hz_cm2,
        geometry=geometry,
        cfg=cfg,
        structural_polarity=structural_polarity,
    )
    if backend == ZERO_SPREAD_BACKEND:
        return evaluate_local_gap_column_deposition(**kwargs)
    if backend == GAUSSIAN_SPECIES_SPREAD_BACKEND:
        return evaluate_gaussian_species_spread_deposition(**kwargs)
    if backend == LIGHTWEIGHT_MONTE_CARLO_BACKEND:
        return evaluate_lightweight_monte_carlo_deposition(**kwargs)
    raise DepositionError(
        f"unsupported deposition backend {backend!r}; choose "
        f"{ZERO_SPREAD_BACKEND!r}, {GAUSSIAN_SPECIES_SPREAD_BACKEND!r}, "
        f"or {LIGHTWEIGHT_MONTE_CARLO_BACKEND!r}"
    )
