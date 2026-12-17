from __future__ import annotations

"""Numerical assembly of physical spacer-surface K receivers into EQS nodes.

Step 1 owns the physical deposition operator K. Finite-spread K providers can
send charge to spacer side surfaces. Those surfaces are physically distinct
receivers; this module performs the numerical surface-to-node assembly needed
by the current structured EQS discretization.

For rectangular disk spacers the x mesh conforms to the vertical side faces, so
an intercepted side current is distributed over the nodes on that face using
nodal dual surface areas. For a circular fishing-line spacer the current K
surrogate already collapses a curved half-surface into a left/right receiver;
we therefore inject that receiver at the two z nodes bracketing the circle
mid-plane (or one node if the mid-plane is present exactly), preserving the
receiver's total physical area and current.

No additional surface-charge state is introduced here. Once assembled, the
current enters the ordinary EQS nodal balance and the existing spacer epsilon
and sigma determine the subsequent response.
"""

from dataclasses import replace

import numpy as np
from scipy.sparse import csc_matrix, diags, vstack

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import (
    DepositionError,
    DepositionResult,
    SurfaceDepositionComponent,
    SurfaceDepositionKernel,
)


def spacer_side_area_m2(
    spacer_shape: str,
    *,
    gap_m: float,
    fishing_line_diameter_m: float,
    depth_m: float,
) -> float:
    """Return one left/right gas-facing spacer area in the 2D unit-depth model."""

    gap_m = float(gap_m)
    depth_m = float(depth_m)
    fishing_line_diameter_m = float(fishing_line_diameter_m)
    if gap_m <= 0.0 or depth_m <= 0.0:
        raise DepositionError("gap and depth must be positive for spacer I_dep")
    if spacer_shape == "disk":
        return gap_m * depth_m
    if spacer_shape == "fishing_line":
        if fishing_line_diameter_m <= 0.0:
            raise DepositionError("fishing-line diameter must be positive")
        radius = 0.5 * fishing_line_diameter_m
        return np.pi * radius * depth_m
    raise DepositionError(f"unsupported spacer shape {spacer_shape!r}")


def _dual_widths_on_span(nodes_m: np.ndarray, lo_m: float, hi_m: float) -> np.ndarray:
    nodes = np.asarray(nodes_m, dtype=float)
    if nodes.ndim != 1 or nodes.size < 2 or np.any(np.diff(nodes) <= 0.0):
        raise DepositionError("surface assembly nodes must be strictly increasing")
    lo_m = float(lo_m)
    hi_m = float(hi_m)
    if not lo_m < hi_m:
        raise DepositionError("surface assembly span must have positive extent")

    edges = np.empty(nodes.size + 1, dtype=float)
    edges[1:-1] = 0.5 * (nodes[:-1] + nodes[1:])
    edges[0] = nodes[0] - 0.5 * (nodes[1] - nodes[0])
    edges[-1] = nodes[-1] + 0.5 * (nodes[-1] - nodes[-2])
    left = np.maximum(edges[:-1], lo_m)
    right = np.minimum(edges[1:], hi_m)
    return np.maximum(0.0, right - left)


def _disk_side_patches(*, metadata, z_m, nx, gap_bounds_z_m, depth_m):
    g = int(metadata["gap_index"])
    side = str(metadata["side"])
    x_index = int(metadata["x_index_lo"] if side == "left" else metadata["x_index_hi"])
    gap_lo, gap_hi = gap_bounds_z_m[g]
    widths = _dual_widths_on_span(np.asarray(z_m, dtype=float), gap_lo, gap_hi)
    rows = np.flatnonzero(widths > 0.0)
    return [
        (int(j) * int(nx) + x_index, float(widths[j]) * float(depth_m))
        for j in rows
    ]


def _fishing_line_side_patches(*, metadata, z_m, nx, gap_bounds_z_m, total_area_m2):
    g = int(metadata["gap_index"])
    side = str(metadata["side"])
    x_index = int(metadata["x_index_lo"] if side == "left" else metadata["x_index_hi"])
    gap_lo, gap_hi = gap_bounds_z_m[g]
    z_mid = 0.5 * (float(gap_lo) + float(gap_hi))
    z = np.asarray(z_m, dtype=float)

    exact = np.where(np.isclose(z, z_mid, rtol=0.0, atol=1e-14))[0]
    if exact.size:
        return [(int(exact[0]) * int(nx) + x_index, float(total_area_m2))]

    hi = int(np.searchsorted(z, z_mid, side="right"))
    if hi <= 0 or hi >= z.size:
        raise DepositionError("fishing-line midpoint lies outside z mesh")
    lo = hi - 1
    span = float(z[hi] - z[lo])
    w_hi = float((z_mid - z[lo]) / span)
    w_lo = 1.0 - w_hi
    return [
        (lo * int(nx) + x_index, float(total_area_m2) * w_lo),
        (hi * int(nx) + x_index, float(total_area_m2) * w_hi),
    ]


def _receiver_patches(*, kind, node, area_m2, metadata, spacer_shape, z_m, nx, gap_bounds_z_m, depth_m):
    if int(node) >= 0 or kind != "spacer_gas_face":
        return [(int(node), float(area_m2))]

    if spacer_shape == "disk":
        patches = _disk_side_patches(
            metadata=metadata,
            z_m=z_m,
            nx=nx,
            gap_bounds_z_m=gap_bounds_z_m,
            depth_m=depth_m,
        )
    elif spacer_shape == "fishing_line":
        patches = _fishing_line_side_patches(
            metadata=metadata,
            z_m=z_m,
            nx=nx,
            gap_bounds_z_m=gap_bounds_z_m,
            total_area_m2=area_m2,
        )
    else:
        raise DepositionError(f"unsupported spacer shape {spacer_shape!r}")

    if not patches:
        raise DepositionError("spacer receiver produced no EQS assembly patches")
    patch_area = float(sum(area for _, area in patches))
    if not np.isclose(patch_area, float(area_m2), rtol=1e-10, atol=1e-18):
        raise DepositionError(
            "spacer EQS patch areas do not reproduce the physical receiver area"
        )
    return patches


def assemble_spacer_idep_to_eqs(
    result: DepositionResult,
    *,
    local_flux_Hz_cm2,
    x_m,
    z_m,
    nx: int,
    gap_bounds_z_m,
    spacer_shape: str,
    depth_m: float,
) -> DepositionResult:
    """Resolve unassembled spacer K receivers into the structured EQS mesh."""

    kernel = result.kernel
    spacer_rows = np.asarray(
        [
            i
            for i, (kind, node) in enumerate(zip(kernel.receiver_kinds, kernel.receiver_nodes))
            if kind == "spacer_gas_face" and int(node) < 0
        ],
        dtype=int,
    )
    if spacer_rows.size == 0:
        return result

    new_nodes = []
    new_areas = []
    new_surface_ids = []
    new_kinds = []
    new_metadata = []
    source_rows = []

    for old_row in range(kernel.K_sigma_C_m2_per_event.shape[0]):
        kind = kernel.receiver_kinds[old_row]
        metadata = dict(kernel.receiver_metadata[old_row])
        patches = _receiver_patches(
            kind=kind,
            node=int(kernel.receiver_nodes[old_row]),
            area_m2=float(kernel.receiver_area_m2[old_row]),
            metadata=metadata,
            spacer_shape=spacer_shape,
            z_m=np.asarray(z_m, dtype=float),
            nx=int(nx),
            gap_bounds_z_m=gap_bounds_z_m,
            depth_m=float(depth_m),
        )
        for patch_index, (node, patch_area) in enumerate(patches):
            if node < 0 or node >= kernel.n_eqs_nodes:
                raise DepositionError("resolved spacer receiver node lies outside EQS vector")
            source_rows.append(old_row)
            new_nodes.append(int(node))
            new_areas.append(float(patch_area))
            new_surface_ids.append(kernel.receiver_surface_ids[old_row])
            new_kinds.append(kind)
            patch_metadata = dict(metadata)
            patch_metadata["assembled_to_eqs"] = True
            patch_metadata["eqs_patch_index"] = int(patch_index)
            patch_metadata["eqs_node"] = int(node)
            new_metadata.append(patch_metadata)

    new_K = vstack(
        [kernel.K_sigma_C_m2_per_event[row, :] for row in source_rows],
        format="csc",
    )
    new_components = tuple(
        SurfaceDepositionComponent(
            component.component_id,
            vstack(
                [component.K_sigma_C_m2_per_event[row, :] for row in source_rows],
                format="csc",
            ),
        )
        for component in kernel.components
    )

    resolved_kernel = SurfaceDepositionKernel(
        K_sigma_C_m2_per_event=new_K,
        receiver_nodes=np.asarray(new_nodes, dtype=int),
        receiver_area_m2=np.asarray(new_areas, dtype=float),
        source_area_m2=kernel.source_area_m2,
        n_eqs_nodes=kernel.n_eqs_nodes,
        source_shape=kernel.source_shape,
        backend_id=kernel.backend_id,
        components=new_components,
        receiver_surface_ids=tuple(new_surface_ids),
        receiver_kinds=tuple(new_kinds),
        receiver_metadata=tuple(new_metadata),
    )

    if not np.allclose(
        resolved_kernel.column_charge_balance_C(),
        kernel.column_charge_balance_C(),
        rtol=1e-12,
        atol=1e-24,
    ):
        raise DepositionError("spacer I_dep assembly changed physical K charge balance")

    flux_x = np.asarray(local_flux_Hz_cm2, dtype=float)
    if flux_x.shape != (kernel.source_shape[1],):
        raise DepositionError("spacer I_dep assembly flux has incompatible x shape")
    flux_Hz_m2 = np.broadcast_to(flux_x[None, :], kernel.source_shape) * 1e4
    accounting = resolved_kernel.integrate_flux_accounting_Hz_m2(flux_Hz_m2)
    current_A = np.asarray(accounting["nodal_current_A"], dtype=float)
    receiver_current_A = np.asarray(accounting["receiver_current_A"], dtype=float)

    # Assemble the derivative on exactly the same receiver patches as K.
    # Scaling the physical current by dq/q is undefined at q=0 and loses
    # the common signed derivative at zero field even when it exists.
    derivative = result.derivative_kernel
    resolved_derivative = None
    if derivative is not None:
        if (derivative.source_shape != kernel.source_shape
                or derivative.n_eqs_nodes != kernel.n_eqs_nodes
                or derivative.K_sigma_C_m2_per_event.shape != kernel.K_sigma_C_m2_per_event.shape
                or not np.array_equal(derivative.receiver_nodes, kernel.receiver_nodes)
                or not np.array_equal(derivative.receiver_area_m2, kernel.receiver_area_m2)
                or not np.array_equal(derivative.source_area_m2, kernel.source_area_m2)
                or derivative.receiver_surface_ids != kernel.receiver_surface_ids
                or derivative.receiver_kinds != kernel.receiver_kinds
                or derivative.receiver_metadata != kernel.receiver_metadata):
            raise DepositionError("spacer derivative receiver layout differs from physical K")
        resolved_derivative = replace(
            resolved_kernel,
            K_sigma_C_m2_per_event=derivative.K_sigma_C_m2_per_event[source_rows, :],
            components=(),
            backend_id=derivative.backend_id,
        )
        dcurrent_dfield = resolved_derivative.nodal_current_operator_A_per_source(flux_Hz_m2)
    else:
        # Compatibility for external/legacy result providers that do not
        # supply physical derivative rows. Never divide by zero.
        q = np.asarray(result.charge_C_per_event, dtype=float).reshape(-1)
        dq = np.asarray(result.dcharge_dfield_C_m_V, dtype=float).reshape(-1)
        scale = np.zeros_like(q)
        positive = np.abs(q) > 0.0
        scale[positive] = dq[positive] / q[positive]
        problematic = (~positive) & (np.abs(dq) > 0.0)
        if np.any(problematic):
            raise DepositionError(
                "cannot assemble spacer Newton derivative for a q(E) column with q=0 but dq!=0"
            )
        source_current_operator = resolved_kernel.nodal_current_operator_A_per_source(
            flux_Hz_m2
        )
        dcurrent_dfield = (
            source_current_operator @ diags(scale, offsets=0, format="csc")
        ).tocsc()

    return replace(
        result,
        current_A=current_A,
        dcurrent_dfield_A_m_V_per_source=csc_matrix(dcurrent_dfield),
        kernel=resolved_kernel,
        receiver_current_A=receiver_current_A,
        derivative_kernel=resolved_derivative,
    )
