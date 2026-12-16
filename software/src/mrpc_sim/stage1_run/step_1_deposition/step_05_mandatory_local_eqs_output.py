"""Mandatory output binding for the native matched-support local limit.

An explicit inspection/equivalence adapter, not yet a Newton hot-path
replacement. Use the actual model's gap-node pairs and active patch areas,
including its declared represented 2D depth or fractional patch rule.
No inferred subcell footprint, nonlocal transport or mesh reconstruction.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix, diags, vstack

from .deposition_contracts import (
    DepositionError, SurfaceDepositionComponent, SurfaceDepositionKernel,
)
from .deposition_geometry import _base_plate_receiver_layout
from .deposition_models import ZERO_SPREAD_BACKEND, configured_deposition_backend
from .step_00_mandatory_input import MicrophysicsInputAdapter, BoundMicrophysicsInput
from .step_01_optional_electric_field import evaluate_gap_electric_field, _readonly
from .step_01_optional_source_activity import evaluate_source_activity
from .step_02_optional_charge_response import evaluate_charge_response
from .step_03_optional_deposition_profiles import (
    ZeroSpreadProfile, SourceDepositionProfiles, paired_charge_profiles,
)
from .step_05_mandatory_kernel_projection import _finite


@dataclass(frozen=True, eq=False)
class LocalEQSOutput:
    """Physical local result with actual native state/mesh association.

    Native arrays retain (gap,*lateral_shape). Receiver currents use
    lower-then-upper order with flattened C-order source index. Profiles
    contain the *effective* deposited species charge (zero at zero signed
    field), whereas charge_C_per_event retains the constitutive magnitude.
    The residual Jacobian is restricted to the native free-node order.
    """
    input: BoundMicrophysicsInput
    profiles: SourceDepositionProfiles
    field_sign: np.ndarray
    charge_C_per_event: np.ndarray
    dcharge_dfield_C_m_V: np.ndarray
    source_event_rate_Hz: np.ndarray
    receiver_current_A: np.ndarray
    current_A: np.ndarray
    residual_jacobian_S: object
    kernel: SurfaceDepositionKernel


def _incidence(lower, upper, n):
    """Signed receiving-node incidence, including repeated-node summation."""
    source = np.arange(len(lower))
    B = coo_matrix((np.r_[np.ones(len(lower)), -np.ones(len(lower))],
                    (np.r_[lower, upper], np.r_[source, source])),
                   shape=(n,len(source))).tocsc()
    B.eliminate_zeros()
    return B


def _native_free_mapping(model):
    """Use the actual native mapping, whose name differs between backends."""
    if model.dimension == "2D":
        return model.global_to_free
    if model.dimension == "3D":
        return model._global_to_free
    raise DepositionError("unsupported native EQS dimension")


class LocalEQSOutputBinding:
    """Bind the zero-spread convenience chain to one actual native model.

    The native model and input adapter supply geometry/mesh identity and
    operation state. Borrow no caller-provided node indices. Cache immutable
    copies of the structural mapping and check it on every explicit
    evaluation. Geometry is the existing authoritative discretization,
    not independently reconstructed continuous receiver charts.
    """
    def __init__(self, model):
        self._input = MicrophysicsInputAdapter(model)
        self._model = model
        self._check_backend()
        g = model.deposition_geometry
        self._lower = _readonly(g.lower_nodes.ravel())
        self._upper = _readonly(g.upper_nodes.ravel())
        self._area = _readonly(g.patch_area_m2.ravel())
        self._blocked = _readonly(g.blocked_columns.ravel())
        self._free = _readonly(np.asarray(model.free_idx,dtype=int))
        self._gap = float(model.gap)
        self._n = model.N
        if (g.n_eqs_nodes != self._n or not np.isfinite(self._gap)
                or self._gap<=0 or np.any(self._area<0)
                or not np.all(np.isfinite(self._area))
                or np.any((self._area==0)&~self._blocked)
                or np.any(self._lower==self._upper)):
            raise DepositionError("invalid native local receiving support")
        if (np.any(self._free<0) or np.any(self._free>=self._n)
                or len(np.unique(self._free))!=len(self._free)):
            raise DepositionError("invalid native free-node order")
        expected = np.full(self._n,-1,dtype=int)
        expected[self._free] = np.arange(len(self._free))
        if not np.array_equal(expected,_native_free_mapping(model)):
            raise DepositionError("inconsistent native free-node mapping")
        self._mapping = _readonly(expected)
        self._B = _incidence(self._lower,self._upper,self._n)
        self._B_free = self._B[self._free,:].tocsc()
        _,nodes,areas,ids,kinds,metadata = _base_plate_receiver_layout(g)
        self._receiver_nodes = _readonly(np.asarray(nodes,dtype=int))
        self._receiver_area = _readonly(np.asarray(areas,dtype=float))
        self._surface_ids = tuple(ids)
        self._kinds = tuple(kinds)
        self._metadata = tuple(metadata)

    def _check_backend(self):
        if configured_deposition_backend(self._model.cfg)!=ZERO_SPREAD_BACKEND:
            raise DepositionError("native local output requires zero-spread backend")

    def _check_mapping(self):
        self._check_backend()
        m = self._model
        g = m.deposition_geometry
        if (m.N!=self._n or g.n_eqs_nodes!=self._n or m.gap!=self._gap
                or not np.array_equal(self._lower,g.lower_nodes.ravel())
                or not np.array_equal(self._upper,g.upper_nodes.ravel())
                or not np.array_equal(self._area,g.patch_area_m2.ravel())
                or not np.array_equal(self._blocked,g.blocked_columns.ravel())
                or not np.array_equal(self._free,m.free_idx)
                or not np.array_equal(self._mapping,_native_free_mapping(m))):
            raise DepositionError("native local support changed; rebuild output binding")

    def evaluate(self, voltage, *, time_s, state_id, state_kind):
        """Evaluate stages 00/01/02 and the exact matched local 03/04/05 limit.

        A zero-field nonzero charge has zero realized current and zero
        selected Newton slope (existing discontinuous convention). For
        q(0)=0 the common signed-field slope is retained. Flux applies
        once to physical source area. No nominal field enters.
        """
        self._check_mapping()
        m = self._model
        bound = self._input.capture(voltage,time_s=time_s,state_id=state_id,
                                    state_kind=state_kind)
        g = bound.gap_geometry
        f = evaluate_gap_electric_field(
            gap_voltage_drop_V=bound.gap_voltage_drop_V,
            gap_length_m=g.gap_length_m,lateral_xy_m=g.lateral_xy_m)
        shape = f.E_eff_V_m.shape
        mask = evaluate_source_activity(
            E_eff_V_m=f.E_eff_V_m,flux_Hz_m2=bound.state.flux_Hz_m2,
            patch_area_m2=g.patch_area_m2,blocked=g.blocked)
        active = mask.physical_support
        q, dq = np.zeros(shape),np.zeros(shape)
        if np.any(active):
            response = evaluate_charge_response(E_abs_V_m=f.E_abs_V_m[active],cfg=m.cfg)
            q[active] = response.charge_C_per_event
            dq[active] = response.dcharge_dfield_C_m_V
        _finite(q,"local charge"); _finite(dq,"local charge slope")
        if np.any(q<0):
            raise DepositionError("local paired charge magnitude must be nonnegative")
        sign = f.field_sign
        q_eff = np.where(sign!=0,q,0.)
        # Native labels intentionally retain the actual gap-column order.
        # This is not a continuous planar surface chart.
        gap_ids = tuple(f"{m.deposition_geometry.surface_id_prefix}:gap{i}"
                        for i in range(shape[0]))
        delta = ZeroSpreadProfile()
        profiles = paired_charge_profiles(
            lateral_xy_m=f.lateral_xy_m,gap_ids=gap_ids,
            event_basis="incident_per_gap",charge_C_per_event=q_eff,
            ion_shape=delta,electron_shape=delta)
        flux = np.broadcast_to(bound.state.flux_Hz_m2,shape).ravel()
        rates = _finite(self._area*flux,"native source event rates")
        signed = sign.ravel()*q.ravel()
        source_current = _finite(signed*rates,"local source current")
        receiver_current = np.r_[source_current,-source_current]
        current = _finite(self._B @ source_current,"assembled local current")

        # I = B (sign(E) q(|E|) Phi A); E = -B^T V / d.
        # At a common zero-field derivative use dq; at a discontinuity
        # use the established zero Newton linearization.
        slope = np.where((sign==0)&(q!=0),0.,dq).ravel()
        weight = _finite(slope*rates/self._gap,"local residual slope")
        jac = _finite((self._B_free @ diags(weight,format="csc")
                       @ self._B_free.T).tocsc(),"local residual Jacobian")
        jac.eliminate_zeros()

        # Explicit diagnostic K, independent of flux. Use native matched
        # support (equal source/receiver represented area), not a sampled
        # narrow Gaussian or a separately averaged coarse delta matrix.
        density = np.divide(q_eff.ravel(),self._area,
                            out=np.zeros_like(self._area),where=self._area>0.)
        _finite(density,"native local K density")
        pos,neg = sign.ravel()>0,sign.ravel()<0
        def stacked(lo,hi):
            return vstack((diags(lo,format="csc"),diags(hi,format="csc")),
                          format="csc")
        ion = stacked(np.where(pos,density,0.),np.where(neg,density,0.))
        electron = stacked(np.where(neg,-density,0.),np.where(pos,-density,0.))
        kernel = SurfaceDepositionKernel(
            ion+electron,self._receiver_nodes.copy(),self._receiver_area.copy(),
            self._area.copy(),self._n,shape,ZERO_SPREAD_BACKEND,
            components=(SurfaceDepositionComponent("positive_ion",ion),
                        SurfaceDepositionComponent("electron",electron)),
            receiver_surface_ids=self._surface_ids,receiver_kinds=self._kinds,
            receiver_metadata=self._metadata)
        # Re-evaluate the diagnostic kernel action to cross-check the
        # incidence calculation and physical receiver areas.
        accounting = kernel.integrate_flux_accounting_Hz_m2(flux.reshape(shape))
        scale = np.sum(np.abs(receiver_current))
        if (not np.all(np.isfinite(accounting["nodal_current_A"]))
                or not np.all(np.isfinite(accounting["receiver_current_A"]))
                or np.any(np.abs(accounting["nodal_current_A"]-current)>1e-12*scale)
                or np.any(np.abs(accounting["receiver_current_A"]-receiver_current)>1e-12*scale)):
            raise DepositionError("native local kernel and incidence action disagree")
        return LocalEQSOutput(
            bound,profiles,_readonly(sign),_readonly(q),_readonly(dq),
            _readonly(rates.reshape(shape)),_readonly(receiver_current),
            _readonly(current),jac,kernel)
