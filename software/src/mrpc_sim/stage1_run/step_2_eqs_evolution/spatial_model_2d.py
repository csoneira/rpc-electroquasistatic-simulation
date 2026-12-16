from __future__ import annotations

from collections.abc import Mapping
from time import perf_counter

import numpy as np

from mrpc_sim.backends.api import BoundaryStateReport
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import (
    certify_ordinary_capacitive_jump, apply_split_capacitive_jump, SplitVoltageState,
    electrostatic_initial_charge_diagnostics, solve_split_electrostatic_state,
)
from mrpc_sim.stage0_setup.geometry_dimensions import fishing_line_diameter_mm
from mrpc_sim.stage0_setup.mesh_policy import validate_mesh_configuration
from mrpc_sim.stage1_run.step_1_deposition.deposition_jacobian import local_gap_column_residual_jacobian
from mrpc_sim.stage1_run.step_1_deposition.deposition_models import (
    evaluate_gap_column_deposition,
    validate_deposition_geometry_compatibility,
)
from mrpc_sim.stage0_setup.geometry2d import spacer_centers_by_gap_mm
from mrpc_sim.stage1_run.step_1_deposition.spacer_idep import assemble_spacer_idep_to_eqs
from mrpc_sim.stage0_setup.world import RPC_OBJECT_ID, World2D, WorldDefinitionError
from mrpc_sim.stage0_setup.world_mesh import EQSMaterial2D
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d_geometry import RPC2DGeometryMixin
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d_geometry import (
    REGION_GAS, REGION_GLASS, REGION_OTHER, REGION_SPACER,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d_network import RPC2DNetworkMixin
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d_linear_solver import RPC2DLinearSolverMixin

from .capacitance_reporting import CapacitanceSolveHistory


class RPC2DSpatialModel(RPC2DGeometryMixin, RPC2DNetworkMixin, RPC2DLinearSolverMixin):
    """Full-WORLD x-z electroquasistatic nodal finite-volume model.

    The entire WORLD supplied to the model is meshed and enters the passive EQS
    matrices. The RPC is one object embedded inside WORLD. For the historical
    zoomed configuration, RPC and WORLD bounds coincide and the numerical model
    is unchanged. For an enlarged WORLD, surrounding material participates in C
    and G while detector electrodes remain explicit internal Dirichlet surfaces.

    Microscopic/rate-loading physics is delegated to Step 1. The compatibility
    backend remains the local zero-spread K model recovering

        j(x) = Phi(x) * q_dep(E_eff(x)).

    Finite-spread K backends may also deposit charge on spacer gas-facing
    surfaces. Those physical receivers are conservatively split onto the
    corresponding spacer-boundary EQS nodes before Step 2 consumes I_dep.

    The legacy integer region masks are retained for analysis scripts, but they
    are derived from WORLD region roles rather than used to construct physics.
    """

    dimension = "2D"

    def __init__(
        self,
        x_nodes_m,
        z_nodes_m,
        layout,
        spacer_shape,
        rho_ohm_m,
        flux_Hz_cm2,
        cfg,
        world: World2D,
        materials: Mapping[str, EQSMaterial2D],
    ):
        constructor_started = perf_counter()
        validate_mesh_configuration(cfg, "2D")
        self._build_timing = {}
        validate_deposition_geometry_compatibility(
            cfg, spacer_shape=spacer_shape
        )
        self.cfg = cfg
        self.x = np.asarray(x_nodes_m, float)
        self.z = np.asarray(z_nodes_m, float)
        self.nx = len(self.x)
        self.nz = len(self.z)
        self.N = self.nx * self.nz
        self.dx = np.diff(self.x)
        self.dz = np.diff(self.z)
        self.layout = layout
        self.spacer_shape = spacer_shape
        self.rho = float(rho_ohm_m)
        self._flux_Hz_cm2 = float(flux_Hz_cm2)
        if not np.isfinite(self._flux_Hz_cm2) or self._flux_Hz_cm2 < 0.0:
            raise ValueError("incident flux must be finite and non-negative")
        self.depth = 1.0

        g = cfg["geometry"]
        e = cfg["electrical"]
        self.n_gaps = int(g["n_gaps"])
        self.n_plates = self.n_gaps + 1
        self.gap = float(g["gap_mm"]) * 1e-3
        self.glass_t = float(g["glass_thickness_mm"]) * 1e-3
        self.spacer_width = float(g["spacer_width_mm"]) * 1e-3
        t2 = cfg["temporal2d"]
        self.fishing_line_diameter = fishing_line_diameter_mm(cfg) * 1e-3
        self.domain = float(g["domain_mm"]) * 1e-3
        self.epsr_glass = float(e["epsilon_r_glass"])
        self.epsr_gas = float(e["epsilon_r_gas"])
        self.epsr_spacer = float(e["epsilon_r_spacer"])
        self.sigma_gas = float(e.get("sigma_gas_S_m", 0.0))
        self.sigma_spacer = float(e.get("sigma_spacer_S_m", 0.0))
        if (
            not np.isfinite(self.sigma_gas)
            or not np.isfinite(self.sigma_spacer)
            or self.sigma_gas < 0.0
            or self.sigma_spacer < 0.0
        ):
            raise ValueError(
                "gas/spacer bulk conductivities must be finite and non-negative"
            )
        self.V_per_gap = float(e["voltage_per_gap_V"])
        self.V_HV = self.n_gaps * self.V_per_gap
        self.E0 = self.V_per_gap / self.gap

        self.world = world
        self.materials = dict(materials)
        try:
            self.detector_object = self.world.object(RPC_OBJECT_ID)
        except KeyError as exc:
            raise WorldDefinitionError(
                f"WORLD must contain detector object {RPC_OBJECT_ID!r}"
            ) from exc

        detector_meta = self.detector_object.metadata
        self.detector_origin_x_m = float(detector_meta["origin_x_m"])
        self.detector_origin_z_m = float(detector_meta["origin_z_m"])
        self.detector_x_min_m = self.detector_origin_x_m
        self.detector_x_max_m = self.detector_origin_x_m + float(
            detector_meta["width_m"]
        )
        self.gap_bounds_z_m = tuple(
            (float(lo), float(hi))
            for lo, hi in detector_meta["gap_bounds_z_m"]
        )
        if len(self.gap_bounds_z_m) != self.n_gaps:
            raise WorldDefinitionError(
                "RPC WORLD object gap metadata does not match configuration"
            )

        self.spacer_centers_by_gap = [
            self.detector_origin_x_m + centers_mm * 1e-3
            for centers_mm in spacer_centers_by_gap_mm(cfg, layout)
        ]
        if all(len(centers) == 1 for centers in self.spacer_centers_by_gap):
            self.spacer_centers = np.asarray(
                [centers[0] for centers in self.spacer_centers_by_gap]
            )

        phase_started = perf_counter()
        self._build_elements()
        self._identify_interface_rows()
        self._build_dual_widths()
        self._build_timing["material_and_geometry_setup_s"] = perf_counter() - phase_started
        phase_started = perf_counter()
        self._build_deposition_geometry()
        self._refresh_irradiation_profile()
        self._build_timing["deposition_geometry_setup_s"] = perf_counter() - phase_started
        phase_started = perf_counter()
        self.C, self.G = self._build_matrices()
        self._build_timing["matrix_assembly_s"] = perf_counter() - phase_started
        phase_started = perf_counter()
        self._setup_fixed()
        self._build_timing["boundary_reduction_and_capacitance_s"] = perf_counter() - phase_started
        self._experimental_local_action = None
        self._experimental_delta_binding = None
        self._step_factorization_dt = None
        self._step_factorization = None
        self._build_timing["model_constructor_total_s"] = perf_counter() - constructor_started

    @property
    def flux_Hz_cm2(self) -> float:
        """Scalar reference incident flux used to scale the spatial profile."""

        return self._flux_Hz_cm2

    @flux_Hz_cm2.setter
    def flux_Hz_cm2(self, value: float) -> None:
        value = float(value)
        if not np.isfinite(value) or value < 0.0:
            raise ValueError("incident flux must be finite and non-negative")
        self._flux_Hz_cm2 = value
        if hasattr(self, "deposition_wx"):
            self._refresh_irradiation_profile()


    def node(self, j, i):
        return j * self.nx + i









    @property
    def nominal_flux_Hz_cm2(self) -> float:
        """Nominal reference incident flux before operation scaling."""
        return self._nominal_flux_Hz_cm2

    @property
    def nominal_fixed_V(self) -> np.ndarray:
        """Return nominal Dirichlet setpoints in V, independent of HV scale."""
        return self._nominal_fixed_V.copy()

    def construction_diagnostics(self) -> dict[str, float]:
        """Return a detached snapshot of measured construction phases (s)."""
        return dict(self._build_timing)

    def initial_state(self):
        return self._initial_state({})

    def initial_state_report(self) -> BoundaryStateReport:
        diagnostics = {}
        state = self._initial_state(diagnostics)
        return BoundaryStateReport(state, diagnostics)

    def _initial_state(self, diagnostics):
        solves = CapacitanceSolveHistory(self._solve_capacitance)
        vf = solves(-self.Cfb @ self.fixed_V)
        voltage = self.full_from_free(vf)
        diagnostics.update({
            **solves.diagnostics(),
            **electrostatic_initial_charge_diagnostics(self, voltage),
        })
        return voltage

    def initial_split_state(self, *, min_conductance_S=None):
        return self._initial_split_state({}, min_conductance_S=min_conductance_S)

    def initial_split_state_report(self, *, min_conductance_S=None) -> BoundaryStateReport:
        diagnostics = {}
        state = self._initial_split_state(diagnostics, min_conductance_S=min_conductance_S)
        return BoundaryStateReport(state, diagnostics)

    def _initial_split_state(self, diagnostics, *, min_conductance_S=None):
        solves = CapacitanceSolveHistory(self._solve_capacitance)
        state, metrics = solve_split_electrostatic_state(
            self, solves, min_conductance_S=min_conductance_S,
        )
        diagnostics.update({
            **solves.diagnostics(),
            **metrics,
        })
        return state

    def apply_operations(self, *, hv_scale, flux_scale, potential_V=None):
        return self._apply_operations({}, hv_scale=hv_scale, flux_scale=flux_scale,
                                      potential_V=potential_V)

    def apply_operations_report(self, *, hv_scale, flux_scale, potential_V=None) -> BoundaryStateReport:
        diagnostics = {}
        state = self._apply_operations(diagnostics, hv_scale=hv_scale, flux_scale=flux_scale,
                                       potential_V=potential_V)
        return BoundaryStateReport(state, diagnostics)

    def _apply_operations(self, diagnostics, *, hv_scale, flux_scale, potential_V=None):
        """Apply setpoints and the capacitive jump from an ideal HV step."""

        hv_scale = float(hv_scale)
        flux_scale = float(flux_scale)
        if not np.isfinite(hv_scale) or hv_scale < 0.0:
            raise ValueError("hv_scale must be finite and non-negative")
        if not np.isfinite(flux_scale) or flux_scale < 0.0:
            raise ValueError("flux_scale must be finite and non-negative")
        with np.errstate(over="ignore", invalid="ignore"):
            next_fixed = self._nominal_fixed_V * hv_scale
            next_flux = self._nominal_flux_Hz_cm2 * flux_scale
        if not np.all(np.isfinite(next_fixed)) or not np.isfinite(next_flux):
            raise ValueError("scaled operation setpoints must be finite")
        if potential_V is None:
            self.flux_Hz_cm2 = next_flux
            self.fixed_V = next_fixed
            return None
        solves = CapacitanceSolveHistory(self._solve_capacitance)
        if isinstance(potential_V, SplitVoltageState):
            updated, certificate = apply_split_capacitive_jump(
                self, potential_V, next_fixed, solves,
                min_conductance_S=self.cfg.get("temporal2d", {}).get("newton", {}).get(
                    "split_reference_min_conductance_S"),
            )
            diagnostics.update({
                **solves.diagnostics(),
                **certificate,
            })
            self.flux_Hz_cm2 = next_flux
            self.fixed_V = next_fixed
            return updated
        V = np.asarray(potential_V, dtype=float).copy()
        if V.shape != (self.N,) or not np.all(np.isfinite(V)):
            raise ValueError("potential_V has incompatible shape or values for operation update")
        fixed_delta = next_fixed - self.fixed_V
        if np.any(fixed_delta):
            free_delta = solves(-(self.Cfb @ fixed_delta))
            jump = np.zeros(self.N)
            jump[self.fixed_idx] = fixed_delta
            jump[self.free_idx] = free_delta
            certificate = certify_ordinary_capacitive_jump(self, jump)
            diagnostics.update({
                **solves.diagnostics(), **certificate,
            })
            V[self.free_idx] += free_delta
        V[self.fixed_idx] = next_fixed
        if not np.all(np.isfinite(V)):
            raise ValueError("operation update produced nonfinite potential")
        self.flux_Hz_cm2 = next_flux
        self.fixed_V = next_fixed
        return V

    def potential_grid(self, V):
        return np.asarray(V).reshape(
            self.nz,
            self.nx,
        )

    def gap_effective_fields(self, V):
        grid = self.potential_grid(V)
        out = np.empty(
            (self.n_gaps, self.nx)
        )
        for g, (lo, hi) in enumerate(
            zip(
                self.lower_interface_rows,
                self.upper_interface_rows,
            )
        ):
            out[g] = (
                grid[hi] - grid[lo]
            ) / self.gap
        return out

    def enable_experimental_local_action(self):
        """Opt in to the local ordinary transient Newton action for this model.

        In-memory verification only; not a persisted configuration option.
        The diagnostic, stationary and split paths remain native. Rebuild
        the binding explicitly if geometry changes; unsupported transport
        raises rather than silently falling back.
        """
        from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_local_eqs_output import (
            LocalEQSOutputBinding,
        )
        if self._experimental_delta_binding is not None:
            raise ValueError("disable experimental delta mode before enabling local action")
        self._experimental_local_action = LocalEQSOutputBinding(self)

    def disable_experimental_local_action(self):
        """Restore the native ordinary transient deposition evaluation."""
        self._experimental_local_action = None

    def enable_experimental_delta_mode(self, mode):
        """Cache one verified three-path binding for ordinary 2D steps.

        Explicit in-memory opt-in; each step requires caller-supplied
        physical end time. No persistent configuration or diagnostic change.
        """
        from mrpc_sim.stage1_run.step_1_deposition.delta_execution import (
            DeltaExecution, MODES,
        )
        if mode not in MODES:
            raise ValueError("unknown experimental delta mode")
        if self._experimental_local_action is not None:
            raise ValueError("disable experimental local action before enabling delta mode")
        self._experimental_delta_binding = (mode, DeltaExecution(self))

    def disable_experimental_delta_mode(self):
        """Restore native ordinary transient deposition."""
        self._experimental_delta_binding = None

    def deposition_current_A(self, potential_V):
        """Return the signed nodal deposition current using the configured transport."""
        return self.deposition_result(potential_V).current_A

    def deposition_result(self, V, *, structural_polarity=None):
        """Run Step 1 and assemble all physical receivers into EQS I_dep."""

        return self.deposition_from_gap_fields(
            self.gap_effective_fields(V), structural_polarity=structural_polarity
        )

    def deposition_from_gap_fields(self, fields, *, structural_polarity=None):
        """Evaluate Step 1 from signed gap fields without recombining voltages."""
        result = evaluate_gap_column_deposition(
            E_V_m=fields,
            local_flux_Hz_cm2=self.local_flux_Hz_cm2,
            geometry=self.deposition_geometry,
            cfg=self.cfg,
            structural_polarity=structural_polarity,
        )
        return assemble_spacer_idep_to_eqs(
            result,
            local_flux_Hz_cm2=self.local_flux_Hz_cm2,
            x_m=self.x,
            z_m=self.z,
            nx=self.nx,
            gap_bounds_z_m=self.gap_bounds_z_m,
            spacer_shape=self.spacer_shape,
            depth_m=self.depth,
        )

    def deposition_connectivity_kernels(self, potential_V):
        """Generate transport operators for both allowed field polarities."""
        return tuple(
            self.deposition_result(potential_V, structural_polarity=polarity).kernel
            for polarity in (-1, 1)
        )

    def source_vector(self, V):
        """Compatibility wrapper returning (I_dep, local gap j)."""

        deposition = self.deposition_result(V)
        return deposition.current_A, deposition.gap_current_density_A_cm2

    def deposition_residual_jacobian(self, deposition):
        """Assemble -dI_dep,f/dV_f (S) from the evaluated transport result."""
        return local_gap_column_residual_jacobian(
            result=deposition,
            geometry=self.deposition_geometry,
            gap_m=self.gap,
            global_to_free=self.global_to_free,
        )


    def field_elements(self, V):
        grid = self.potential_grid(V)
        Ex = -0.5 * (
            (
                grid[:-1, 1:]
                - grid[:-1, :-1]
            )
            / self.dx[None, :]
            + (
                grid[1:, 1:]
                - grid[1:, :-1]
            )
            / self.dx[None, :]
        )
        Ez = -0.5 * (
            (
                grid[1:, :-1]
                - grid[:-1, :-1]
            )
            / self.dz[:, None]
            + (
                grid[1:, 1:]
                - grid[:-1, 1:]
            )
            / self.dz[:, None]
        )
        return Ex, Ez, np.hypot(Ex, Ez)

    def gas_field_values(self, V):
        return self.field_elements(V)[2][
            self.gas_elem
        ]
