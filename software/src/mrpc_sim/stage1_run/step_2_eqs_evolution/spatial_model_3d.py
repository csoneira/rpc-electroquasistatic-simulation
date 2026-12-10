from __future__ import annotations

"""Structured x-y-z finite-volume model with local avalanche deposition."""

from collections import OrderedDict
from dataclasses import replace
from time import perf_counter

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import LinearOperator, cg, spilu, splu

from mrpc_sim.stage1_run.step_1_deposition.deposition_models import (
    ZERO_SPREAD_BACKEND,
    configured_deposition_backend,
    evaluate_local_gap_column_deposition,
    validate_deposition_geometry_compatibility,
)
from mrpc_sim.stage1_run.step_1_deposition.charge_closures import evaluate_active_charge_closure
from mrpc_sim.backends.api import BoundaryStateReport
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import (
    certify_ordinary_capacitive_jump, apply_split_capacitive_jump, SplitVoltageState,
    electrostatic_initial_charge_diagnostics, solve_split_electrostatic_state,
)
from mrpc_sim.stage0_setup.geometry_dimensions import detector_domain_y_mm
from mrpc_sim.stage0_setup.world import WorldDefinitionError
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d_geometry import RPC3DGeometryMixin
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d_network import RPC3DNetworkMixin
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d_linear_solver import RPC3DLinearSolverMixin
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    ordinary_step_report,
    newton_current_balanced,
    transient_newton_settings,
    TRANSIENT_NEWTON_MAX_LINE_SEARCH_TRIALS,
    TRANSIENT_NEWTON_LINE_SEARCH_SHRINK_FACTOR,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import (
    solve_sparse_system, verify_linear_solution,
)


class RPC3DSpatialModel(RPC3DGeometryMixin, RPC3DNetworkMixin, RPC3DLinearSolverMixin):
    dimension = "3D"

    def __init__(self, spec, setup):
        constructor_started = perf_counter()
        self._build_timing = {}
        self.cfg = spec.cfg
        self.setup = setup
        self.world = setup.active_world
        self.materials = dict(setup.materials)
        self.electrode_cfg = self.cfg.get("geometry3d", {}).get("electrode_model")
        self._install_electrode_materials()
        self.layout = spec.layout
        self.spacer_shape = spec.spacer_shape
        validate_deposition_geometry_compatibility(
            self.cfg, spacer_shape=self.spacer_shape
        )
        self.n_gaps = int(self.cfg["geometry"]["n_gaps"])
        self.gap = float(self.cfg["geometry"]["gap_mm"]) * 1e-3
        self.E0 = float(self.cfg["electrical"]["voltage_per_gap_V"]) / self.gap
        self._nominal_flux_Hz_cm2 = float(spec.rate_hz_cm2)
        self._flux_Hz_cm2 = self._nominal_flux_Hz_cm2
        if configured_deposition_backend(self.cfg) != ZERO_SPREAD_BACKEND:
            raise ValueError(
                "the 3D EQS backend currently supports local zero-spread charge deposition only"
            )
        profile = str(self.cfg.get("irradiation", {}).get("profile", "uniform"))
        if profile != "uniform":
            raise ValueError("the 3D EQS backend currently supports uniform irradiation only")

        world3d = self.cfg.get("world3d", {})
        if "y_min_mm" not in world3d or "y_max_mm" not in world3d:
            raise WorldDefinitionError("3D fixed experiments require world3d.y_min_mm and world3d.y_max_mm")
        self.y_min_m = float(world3d["y_min_mm"]) * 1e-3
        self.y_max_m = float(world3d["y_max_mm"]) * 1e-3
        if not self.y_max_m > self.y_min_m:
            raise WorldDefinitionError("3D WORLD requires y_max_mm > y_min_mm")
        detector_y_half = 0.5 * detector_domain_y_mm(self.cfg) * 1e-3
        if not isinstance(self.cfg.get("domain"), dict) and (
            self.y_min_m > -detector_y_half + 1e-12
            or self.y_max_m < detector_y_half - 1e-12
        ):
            raise WorldDefinitionError(
                "3D WORLD y bounds must contain the configured detector footprint"
            )

        mesh_cfg = self.cfg.get("temporal3d", {}).get("mesh", {})
        phase_started = perf_counter()
        self.x = self._build_x_axis(mesh_cfg)
        self.y = self._build_y_axis(mesh_cfg)
        self.z = self._build_z_axis(mesh_cfg)
        self.nx, self.ny, self.nz = len(self.x), len(self.y), len(self.z)
        self.N = self.nx * self.ny * self.nz
        self.dx, self.dy, self.dz = np.diff(self.x), np.diff(self.y), np.diff(self.z)
        self.wx, self.wy, self.wz = map(self._dual_widths, (self.x, self.y, self.z))
        self.depth = self.y_max_m - self.y_min_m
        self._build_timing["mesh_axes_s"] = perf_counter() - phase_started

        phase_started = perf_counter()
        self._rasterize_materials()
        self._validate_feed_mesh_connectivity()
        self._build_timing["material_rasterization_s"] = perf_counter() - phase_started

        phase_started = perf_counter()
        self._build_network()
        self._build_timing["network_assembly_s"] = perf_counter() - phase_started

        phase_started = perf_counter()
        self._setup_fixed_values()
        self._build_timing["fixed_node_reduction_s"] = perf_counter() - phase_started

        # This factor is only needed when a nonzero voltage redistribution is
        # requested. Campaign 1 starts with every electrode at zero, so defer
        # its potentially expensive 3D factorization until HV is applied.
        self._factorized_capacitance = None
        self._capacitance_factorization_s = 0.0
        self._step_factorization_dt = None
        self._step_factorization = None
        self._step_factorizations = OrderedDict()
        self._step_ilu_factors = OrderedDict()

        phase_started = perf_counter()
        gap_bounds = self.world.object("rpc_detector_0").metadata["gap_bounds_z_m"]
        self.gap_rows = []
        for lower, upper in gap_bounds:
            lo = int(np.argmin(np.abs(self.z - float(lower))))
            hi = int(np.argmin(np.abs(self.z - float(upper))))
            if not np.isclose(self.z[lo], lower, atol=1e-12) or not np.isclose(self.z[hi], upper, atol=1e-12):
                raise WorldDefinitionError("3D mesh misses a gas-gap interface")
            self.gap_rows.append((lo, hi))
        self._global_to_free = np.full(self.N, -1, dtype=int)
        self._global_to_free[self.free_idx] = np.arange(len(self.free_idx))
        self._deposition_geometry = self._build_deposition_geometry()
        self._deposition_patch_area = self._deposition_geometry.patch_area_m2.reshape(-1)
        self._deposition_lower_nodes = self._deposition_geometry.lower_nodes.reshape(-1)
        self._deposition_upper_nodes = self._deposition_geometry.upper_nodes.reshape(-1)
        self._deposition_lower_free = self._global_to_free[self._deposition_lower_nodes]
        self._deposition_upper_free = self._global_to_free[self._deposition_upper_nodes]
        self._build_timing["deposition_geometry_s"] = perf_counter() - phase_started
        profiled = sum(self._build_timing.values())
        self._build_timing["other_constructor_s"] = max(
            0.0, perf_counter() - constructor_started - profiled
        )









    @property
    def deposition_geometry(self):
        """Borrow the assembled gap-column geometry; do not mutate its arrays."""
        return self._deposition_geometry

    @property
    def flux_Hz_cm2(self) -> float:
        """Applied uniform incident flux in events/(s cm²)."""
        return self._flux_Hz_cm2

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
        if not np.any(self.fixed_V):
            voltage = self.full_from_free(np.zeros(len(self.free_idx), dtype=float))
            diagnostics.update(electrostatic_initial_charge_diagnostics(self, voltage))
            return voltage
        free_potential, solve_s = self._capacitance_solve(-self.Cfb @ self.fixed_V)
        voltage = self.full_from_free(free_potential)
        diagnostics.update({
            "capacitance_factorization_s": self._capacitance_factorization_s,
            "capacitance_solve_s": solve_s,
            **self._last_capacitance_solver_timing,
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
        factorization_s = solve_s = 0.
        def solve_free(rhs):
            nonlocal factorization_s, solve_s
            solution, elapsed = self._capacitance_solve(rhs)
            factorization_s += self._capacitance_factorization_s
            solve_s += elapsed
            return solution
        state, metrics = solve_split_electrostatic_state(
            self, solve_free, min_conductance_S=min_conductance_S,
        )
        diagnostics.update({
            **(self._last_capacitance_solver_timing if np.any(self.fixed_V) else {}),
            **metrics,
            "capacitance_factorization_s": factorization_s,
            "capacitance_solve_s": solve_s,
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
        operation_started = perf_counter()
        hv_scale = float(hv_scale)
        flux_scale = float(flux_scale)
        if not np.isfinite(hv_scale) or hv_scale < 0.0:
            raise ValueError("hv_scale must be finite and non-negative")
        if not np.isfinite(flux_scale) or flux_scale < 0.0:
            raise ValueError("flux_scale must be finite and non-negative")
        factorization_s = 0.0
        capacitance_solve_s = 0.0
        with np.errstate(over="ignore", invalid="ignore"):
            next_fixed = self._nominal_fixed_V * hv_scale
            next_flux = self._nominal_flux_Hz_cm2 * flux_scale
        if not np.all(np.isfinite(next_fixed)) or not np.isfinite(next_flux):
            raise ValueError("scaled operation setpoints must be finite")
        if potential_V is None:
            self._flux_Hz_cm2 = next_flux
            self.fixed_V = next_fixed
            diagnostics.update({
                "capacitance_factorization_s": 0.0,
                "capacitance_solve_s": 0.0,
                "operation_total_s": perf_counter() - operation_started,
            })
            return None
        if isinstance(potential_V, SplitVoltageState):
            def solve_free(rhs):
                nonlocal factorization_s, capacitance_solve_s
                solution, elapsed = self._capacitance_solve(rhs)
                factorization_s += self._capacitance_factorization_s
                capacitance_solve_s += elapsed
                return solution
            updated, certificate = apply_split_capacitive_jump(
                self, potential_V, next_fixed, solve_free,
                min_conductance_S=self.cfg.get("temporal3d", {}).get("newton", {}).get(
                    "split_reference_min_conductance_S"),
            )
            diagnostics.update({
                **(self._last_capacitance_solver_timing if np.any(next_fixed != self.fixed_V) else {}),
                **certificate,
                "capacitance_factorization_s": factorization_s,
                "capacitance_solve_s": capacitance_solve_s,
                "operation_total_s": perf_counter() - operation_started,
            })
            self._flux_Hz_cm2 = next_flux
            self.fixed_V = next_fixed
            return updated
        updated = np.asarray(potential_V, dtype=float).copy()
        if updated.shape != (self.N,) or not np.all(np.isfinite(updated)):
            raise ValueError("potential_V has incompatible shape or values for operation update")
        delta = next_fixed - self.fixed_V
        certificate = {}
        if np.any(delta):
            free_delta, capacitance_solve_s = self._capacitance_solve(-(self.Cfb @ delta))
            factorization_s = self._capacitance_factorization_s
            jump = np.zeros(self.N)
            jump[self.fixed_idx] = delta
            jump[self.free_idx] = free_delta
            certificate = certify_ordinary_capacitive_jump(self, jump)
            updated[self.free_idx] += free_delta
        updated[self.fixed_idx] = next_fixed
        if not np.all(np.isfinite(updated)):
            raise ValueError("operation update produced nonfinite potential")
        self._flux_Hz_cm2 = next_flux
        self.fixed_V = next_fixed
        diagnostics.update({
            "capacitance_factorization_s": factorization_s,
            "capacitance_solve_s": capacitance_solve_s,
            "operation_total_s": perf_counter() - operation_started,
            **certificate,
            **(
                self._last_capacitance_solver_timing
                if potential_V is not None and np.any(delta)
                else {}
            ),
        })
        return updated

    def implicit_step(self, old, dt, tol=None, max_iter=None):
        """Return the voltage only (legacy array-returning API)."""
        return self._implicit_step(old, dt, tol, max_iter, {})

    def implicit_step_report(self, potential_V, dt, tol=None, max_iter=None):
        return ordinary_step_report(self._implicit_step, potential_V, dt, tol, max_iter)

    def _implicit_step(self, old, dt, tol, max_iter, diagnostics):
        tol, max_iter = transient_newton_settings(self.cfg, "temporal3d", tol, max_iter)
        key = float(dt)
        result = np.asarray(old, dtype=float).copy()
        rhs = self.Cff @ result[self.free_idx] / key - self.Gfb @ self.fixed_V
        if self._flux_Hz_cm2 <= 0.0 and not np.any(rhs):
            # The exact passive solution to a zero right-hand side is zero at
            # all free nodes. Avoid an LU factorization during the initial
            # zero-HV interval, which otherwise factors a large matrix only
            # to return the unchanged zero state.
            result[self.free_idx] = 0.0
            result[self.fixed_idx] = self.fixed_V
            diagnostics.update({
                "factorization_rebuilt": False,
                "factorization_s": 0.0,
                "linear_solve_s": 0.0,
                "zero_rhs_shortcut": True,
            })
            return result

        base = (self.Cff / key + self.Gff).tocsc()
        if self._flux_Hz_cm2 <= 0.0:
            cache_size = int(
                self.cfg.get("temporal3d", {}).get("newton", {}).get(
                    "factorization_cache_size", 1
                )
            )
            if cache_size < 1 or cache_size > 4:
                raise ValueError(
                    "temporal3d.newton.factorization_cache_size must be between 1 and 4"
                )
            factor, factorization_s, factorization_rebuilt, factor_dt = self._step_factor_for_dt(
                base, key, cache_size
            )
            diagnostics.update({
                "factorization_rebuilt": factorization_rebuilt,
                "factorization_s": factorization_s,
                "factorization_cache_hit": not factorization_rebuilt and factor_dt == key,
                "preconditioner_reused_across_dt": factor_dt != key,
                "preconditioner_factor_dt_s": factor_dt,
                "factorization_cache_size": len(self._step_factorizations),
            })
            solve_started = perf_counter()
            solution = factor.solve(rhs)
            relative, backward = verify_linear_solution(
                base, rhs, solution, context="3D passive implicit step",
            )
            result[self.free_idx] = solution
            diagnostics.update(linear_relative_residual=relative,
                                          linear_backward_error_inf=backward)
            diagnostics["linear_solve_s"] = perf_counter() - solve_started
            result[self.fixed_idx] = self.fixed_V
            if not np.all(np.isfinite(result)):
                raise RuntimeError("3D passive EQS step produced a non-finite potential")
            return result

        nonlinear_solve_s = 0.0
        nonlinear_factorization_s = 0.0
        nonlinear_triangular_solve_s = 0.0
        nonlinear_krylov_solve_s = 0.0
        nonlinear_krylov_iterations = 0
        nonlinear_direct_fallbacks = 0
        nonlinear_linear_relative_residual = None
        deposition_evaluation_s = 0.0
        jacobian_assembly_s = 0.0
        line_search_s = 0.0
        nonlinear_iterations = 0
        preconditioner_builds = 0
        preconditioner_exact_cache_hits = 0
        preconditioner_stale_reuses = 0
        # Build the passive matrix factor only when needed: use it directly for
        # zero flux, or as a reusable preconditioner for the active Newton solves.
        diagnostics.update({
            "factorization_rebuilt": False,
            "factorization_s": 0.0,
        })
        newton_cfg = self.cfg.get("temporal3d", {}).get("newton", {})
        linear_solver = str(newton_cfg.get("linear_solver", "direct")).lower()
        if linear_solver not in {
            "direct", "base_preconditioned_gmres", "base_ilu_gmres"
        }:
            raise ValueError(
                "temporal3d.newton.linear_solver must be 'direct', "
                "'base_preconditioned_gmres', or 'base_ilu_gmres'"
            )
        gmres_rtol = float(
            newton_cfg.get(
                "ilu_gmres_rtol", 1e-7
            )
            if linear_solver == "base_ilu_gmres"
            else newton_cfg.get("gmres_rtol", 1e-8)
        )
        gmres_maxiter = int(
            newton_cfg.get("ilu_gmres_maxiter", 100)
            if linear_solver == "base_ilu_gmres"
            else newton_cfg.get("gmres_maxiter", 100)
        )
        factorization_cache_size = int(newton_cfg.get("factorization_cache_size", 1))
        preconditioner_max_dt_ratio = float(
            newton_cfg.get("preconditioner_max_dt_ratio", 1.0)
        )
        if not np.isfinite(gmres_rtol) or gmres_rtol <= 0.0:
            raise ValueError("temporal3d.newton.gmres_rtol must be finite and positive")
        if gmres_maxiter <= 0:
            raise ValueError("temporal3d.newton.gmres_maxiter must be positive")
        if factorization_cache_size < 1 or factorization_cache_size > 4:
            raise ValueError(
                "temporal3d.newton.factorization_cache_size must be between 1 and 4"
            )
        if not np.isfinite(preconditioner_max_dt_ratio) or preconditioner_max_dt_ratio < 1.0:
            raise ValueError(
                "temporal3d.newton.preconditioner_max_dt_ratio must be finite and at least 1"
            )
        preconditioner_factorization_s = 0.0
        ilu_preconditioner = None
        try:
            for _ in range(max_iter):
                nonlinear_iterations += 1
                deposition_started = perf_counter()
                terms = self._local_deposition_terms(result)
                current_A = self._local_deposition_current(terms)
                deposition_evaluation_s += perf_counter() - deposition_started
                residual = base @ result[self.free_idx] - rhs - current_A[self.free_idx]
                jacobian_started = perf_counter()
                jacobian = base + self._local_source_jacobian(terms[2])
                jacobian_assembly_s += perf_counter() - jacobian_started
                factorization_s = 0.0
                factorization_rebuilt = False
                factor_dt = key
                if linear_solver in {"base_preconditioned_gmres", "base_ilu_gmres"}:
                    if linear_solver == "base_ilu_gmres":
                        if ilu_preconditioner is None:
                            ilu_factor = self._step_ilu_factors.pop(key, None)
                            if ilu_factor is not None:
                                self._step_ilu_factors[key] = ilu_factor
                                factorization_s = 0.0
                                factorization_rebuilt = False
                            else:
                                ilu_drop_tol = float(newton_cfg.get("ilu_drop_tol", 1e-6))
                                ilu_fill_factor = float(newton_cfg.get("ilu_fill_factor", 30.0))
                                if (
                                    not np.isfinite(ilu_drop_tol)
                                    or ilu_drop_tol <= 0.0
                                    or not np.isfinite(ilu_fill_factor)
                                    or ilu_fill_factor < 1.0
                                ):
                                    raise ValueError("ILU drop tolerance and fill factor are invalid")
                                factor_started = perf_counter()
                                ilu_factor = spilu(
                                    base,
                                    drop_tol=ilu_drop_tol,
                                    fill_factor=ilu_fill_factor,
                                )
                                factorization_s = perf_counter() - factor_started
                                factorization_rebuilt = True
                                self._step_ilu_factors[key] = ilu_factor
                                while len(self._step_ilu_factors) > factorization_cache_size:
                                    self._step_ilu_factors.popitem(last=False)
                            preconditioner_factorization_s += factorization_s
                            ilu_preconditioner = LinearOperator(
                                base.shape,
                                matvec=ilu_factor.solve,
                                dtype=np.float64,
                            )
                        preconditioner = ilu_preconditioner
                        factor_dt = key
                    else:
                        factor, factorization_s, factorization_rebuilt, factor_dt = self._step_factor_for_dt(
                            base,
                            key,
                            factorization_cache_size,
                            preconditioner_max_dt_ratio=preconditioner_max_dt_ratio,
                        )
                        preconditioner_factorization_s += factorization_s
                        preconditioner = LinearOperator(
                            base.shape,
                            matvec=factor.solve,
                            dtype=np.float64,
                        )
                    if factorization_rebuilt:
                        preconditioner_builds += 1
                    elif factor_dt == key:
                        preconditioner_exact_cache_hits += 1
                    else:
                        preconditioner_stale_reuses += 1
                    diagnostics.update({
                        "factorization_rebuilt": preconditioner_builds > 0,
                        "factorization_s": preconditioner_factorization_s,
                        "factorization_cache_hit": preconditioner_exact_cache_hits > 0,
                        "preconditioner_reused_across_dt": preconditioner_stale_reuses > 0,
                        "preconditioner_builds_this_step": preconditioner_builds,
                        "preconditioner_exact_cache_hits": preconditioner_exact_cache_hits,
                        "preconditioner_stale_reuses": preconditioner_stale_reuses,
                        "preconditioner_factor_dt_s": factor_dt,
                        "factorization_cache_size": (
                            len(self._step_ilu_factors)
                            if linear_solver == "base_ilu_gmres"
                            else len(self._step_factorizations)
                        ),
                    })
                    solve_report = solve_sparse_system(
                        jacobian,
                        -residual,
                        method="gmres",
                        preconditioner_operator=preconditioner,
                        rtol=gmres_rtol,
                        maxiter=gmres_maxiter,
                        fallback_to_direct=linear_solver != "base_ilu_gmres",
                    )
                    delta = solve_report.solution
                    iteration_count = solve_report.iterations
                    krylov_elapsed = solve_report.iterative_s
                    nonlinear_krylov_solve_s += krylov_elapsed
                    nonlinear_krylov_iterations += iteration_count
                    nonlinear_solve_s += solve_report.solve_s
                    nonlinear_factorization_s += solve_report.factorization_s
                    nonlinear_triangular_solve_s += max(0.0, solve_report.solve_s - krylov_elapsed)
                    nonlinear_direct_fallbacks += int(solve_report.fallback_used)
                    nonlinear_linear_relative_residual = (solve_report.relative_residual if nonlinear_linear_relative_residual is None
                                                      else max(nonlinear_linear_relative_residual, solve_report.relative_residual))
                else:
                    solve_report = solve_sparse_system(jacobian, -residual, method="direct")
                    delta = solve_report.solution
                    nonlinear_factorization_s += solve_report.factorization_s
                    nonlinear_triangular_solve_s += solve_report.solve_s
                    nonlinear_solve_s += solve_report.solve_s
                    nonlinear_linear_relative_residual = (solve_report.relative_residual if nonlinear_linear_relative_residual is None
                                                      else max(nonlinear_linear_relative_residual, solve_report.relative_residual))
                if np.max(np.abs(delta)) <= tol and newton_current_balanced(
                    base, result[self.free_idx], rhs, current_A[self.free_idx], residual
                ):
                    result[self.fixed_idx] = self.fixed_V
                    return result
                old_norm = float(np.max(np.abs(residual)))
                scale = 1.0
                accepted = False
                line_search_started = perf_counter()
                for _ in range(TRANSIENT_NEWTON_MAX_LINE_SEARCH_TRIALS):
                    trial = result.copy()
                    trial[self.free_idx] += scale * delta
                    deposition_started = perf_counter()
                    trial_current_A = self._local_deposition_current(
                        self._local_deposition_terms(trial)
                    )
                    deposition_evaluation_s += perf_counter() - deposition_started
                    trial_residual = (
                        base @ trial[self.free_idx] - rhs - trial_current_A[self.free_idx]
                    )
                    if float(np.max(np.abs(trial_residual))) <= old_norm:
                        result = trial
                        accepted = True
                        break
                    scale *= TRANSIENT_NEWTON_LINE_SEARCH_SHRINK_FACTOR
                line_search_s += perf_counter() - line_search_started
                if not accepted:
                    raise RuntimeError("3D nonlinear EQS Newton line search failed")
                if np.max(np.abs(scale * delta)) <= tol and newton_current_balanced(
                    base, result[self.free_idx], rhs,
                    trial_current_A[self.free_idx], trial_residual,
                ):
                    result[self.fixed_idx] = self.fixed_V
                    return result
            raise RuntimeError("3D nonlinear EQS Newton solve did not converge")
        finally:
            diagnostics.update({
                "deposition_evaluation_s": deposition_evaluation_s,
                "jacobian_assembly_s": jacobian_assembly_s,
                "nonlinear_linear_solve_s": nonlinear_solve_s,
                "nonlinear_factorization_s": nonlinear_factorization_s,
                "nonlinear_triangular_solve_s": nonlinear_triangular_solve_s,
                "nonlinear_krylov_solve_s": nonlinear_krylov_solve_s,
                "nonlinear_krylov_iterations": nonlinear_krylov_iterations,
                "nonlinear_direct_fallbacks": nonlinear_direct_fallbacks,
                "preconditioner_factorization_s": preconditioner_factorization_s,
                "linear_solver": linear_solver,
                "line_search_s": line_search_s,
                "nonlinear_iterations": nonlinear_iterations,
            })
            if nonlinear_linear_relative_residual is not None:
                diagnostics.update(
                    nonlinear_linear_relative_residual=nonlinear_linear_relative_residual,
                    nonlinear_linear_residual_measured=True,
                )

    def gap_effective_fields(self, potential_V):
        grid = np.asarray(potential_V).reshape(self.nz, self.ny, self.nx)
        fields = np.empty((self.n_gaps, self.ny, self.nx))
        for index, (lower, upper) in enumerate(self.gap_rows):
            fields[index] = (grid[upper] - grid[lower]) / self.gap
        return fields

    def deposition_current_A(self, potential_V):
        """Return nodal currents without constructing the full local transport kernel."""
        return self._local_deposition_current(self._local_deposition_terms(potential_V))

    def deposition_result(self, potential_V, *, structural_polarity=None):
        return self.deposition_from_gap_fields(
            self.gap_effective_fields(potential_V), structural_polarity=structural_polarity
        )

    def deposition_from_gap_fields(self, fields, *, structural_polarity=None):
        """Evaluate Step 1 from signed gap fields without recombining voltages."""
        fields = np.asarray(fields).reshape(self.n_gaps, self.ny * self.nx)
        result = evaluate_local_gap_column_deposition(
            E_V_m=fields,
            E0_V_m=self.E0,
            local_flux_Hz_cm2=np.full(self.ny * self.nx, self._flux_Hz_cm2),
            geometry=self._deposition_geometry,
            cfg=self.cfg,
            structural_polarity=structural_polarity,
        )
        shape = (self.n_gaps, self.ny, self.nx)
        return replace(
            result,
            gap_current_density_A_cm2=result.gap_current_density_A_cm2.reshape(shape),
            charge_C_per_event=result.charge_C_per_event.reshape(shape),
            dcharge_dratio_C=result.dcharge_dratio_C.reshape(shape),
            dcurrent_density_dratio_A_cm2=result.dcurrent_density_dratio_A_cm2.reshape(shape),
            field_sign=result.field_sign.reshape(shape),
        )

    def deposition_connectivity_kernels(self, potential_V):
        """Generate transport operators for both allowed field polarities."""
        return tuple(
            self.deposition_result(potential_V, structural_polarity=polarity).kernel
            for polarity in (-1, 1)
        )

    def _local_deposition_terms(self, potential_V):
        """Evaluate q(E) terms for the supported local zero-spread 3D source."""
        geometry = self._deposition_geometry
        field = self.gap_effective_fields(potential_V).reshape(geometry.source_shape)
        charge, derivative = evaluate_active_charge_closure(
            np.abs(field) / self.E0, self.cfg, geometry.blocked_columns
        )
        charge = np.asarray(charge, dtype=float).reshape(geometry.source_shape).copy()
        derivative = np.asarray(derivative, dtype=float).reshape(geometry.source_shape).copy()
        charge[geometry.blocked_columns] = 0.0
        field_sign = np.sign(field)
        derivative[geometry.blocked_columns | ((field_sign == 0.0) & (charge != 0.0))] = 0.0
        return field_sign, charge, derivative

    def _local_deposition_current(self, terms):
        """Assemble the exact equal/opposite zero-spread source by node pairs."""
        field_sign, charge, _ = terms
        geometry = self._deposition_geometry
        source_current = (
            field_sign
            * charge
            * (self._flux_Hz_cm2 * 1e4)
            * self._deposition_patch_area.reshape(geometry.source_shape)
        ).reshape(-1)
        current_A = np.zeros(self.N, dtype=float)
        np.add.at(current_A, self._deposition_lower_nodes, source_current)
        np.add.at(current_A, self._deposition_upper_nodes, -source_current)
        return current_A

    def _local_source_jacobian(self, dcharge_dratio):
        """Assemble -dI_dep/dV from independent lower/upper gap-node pairs."""
        geometry = self._deposition_geometry
        weights = (
            np.asarray(dcharge_dratio, dtype=float)
            * (self._flux_Hz_cm2 * 1e4)
            * self._deposition_patch_area.reshape(geometry.source_shape)
            / (self.E0 * self.gap)
        ).reshape(-1)
        lower = self._deposition_lower_free
        upper = self._deposition_upper_free
        rows = np.concatenate((lower, lower, upper, upper))
        cols = np.concatenate((lower, upper, lower, upper))
        values = np.concatenate((weights, -weights, -weights, weights))
        free_entries = (rows >= 0) & (cols >= 0) & (values != 0.0)
        return coo_matrix(
            (values[free_entries], (rows[free_entries], cols[free_entries])),
            shape=(len(self.free_idx), len(self.free_idx)),
        ).tocsc()

    def deposition_residual_jacobian(self, deposition):
        """Assemble -dI_dep,f/dV_f (S) for supported local 3D transport."""
        derivative = np.asarray(deposition.dcharge_dratio_C).reshape(
            self._deposition_geometry.source_shape
        ).copy()
        sign = np.asarray(deposition.field_sign).reshape(self._deposition_geometry.source_shape)
        charge = np.asarray(deposition.charge_C_per_event).reshape(self._deposition_geometry.source_shape)
        derivative[(sign == 0.0) & (charge != 0.0)] = 0.0
        return self._local_source_jacobian(derivative)

    def potential_grid(self, potential_V):
        return np.asarray(potential_V).reshape(self.nz, self.ny, self.nx)

    def field_elements(self, potential_V):
        grid = self.potential_grid(potential_V)
        ex = -0.25 * sum((grid[:, :, 1:] - grid[:, :, :-1]) / self.dx[None, None, :]
                         for grid in (grid[:-1, :-1], grid[:-1, 1:], grid[1:, :-1], grid[1:, 1:]))
        ey = -0.25 * sum((grid[:, 1:, :] - grid[:, :-1, :]) / self.dy[None, :, None]
                         for grid in (grid[:-1, :, :-1], grid[:-1, :, 1:], grid[1:, :, :-1], grid[1:, :, 1:]))
        ez = -0.25 * sum((grid[1:, :, :] - grid[:-1, :, :]) / self.dz[:, None, None]
                         for grid in (grid[:, :-1, :-1], grid[:, 1:, :-1], grid[:, :-1, 1:], grid[:, 1:, 1:]))
        return ex, ey, ez, np.sqrt(ex**2 + ey**2 + ez**2)

