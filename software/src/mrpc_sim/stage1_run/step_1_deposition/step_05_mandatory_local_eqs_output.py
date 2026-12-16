"""Mandatory output binding for the native matched-support local limit.

An explicit inspection/equivalence adapter and lightweight action,
not yet a production Newton hot-path replacement. Use the actual model's gap-node pairs and active patch areas,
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
from .step_01_optional_electric_field import _signed_gap_field, _readonly
from .step_02_optional_charge_response import _charge_response_values
from .step_03_optional_deposition_profiles import (
    ZeroSpreadProfile, SourceDepositionProfiles, paired_charge_profiles,
)
from .step_05_mandatory_kernel_projection import _finite


@dataclass(frozen=True, eq=False)
class LocalEQSAction:
    """Detached numerical result, without full electrical or kernel snapshot.

    Charge and magnitude derivative are evaluated on all physical sources,
    including unirradiated ones, to preserve the constitutive contract.
    residual_jacobian_S is None for an explicitly current-only request.
    """
    field_sign: np.ndarray
    charge_C_per_event: np.ndarray
    dcharge_dfield_C_m_V: np.ndarray
    source_event_rate_Hz: np.ndarray
    current_A: np.ndarray
    residual_jacobian_S: object | None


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


def _jacobian_stencil(lower, upper, mapping):
    """Fixed COO pattern for B_f diag(w) B_f.T, with fixed nodes omitted."""
    lo, hi = mapping[lower], mapping[upper]
    row = np.concatenate((lo,lo,hi,hi))
    col = np.concatenate((lo,hi,lo,hi))
    source = np.tile(np.arange(len(lo)),4)
    orientation = np.repeat([1.,-1.,-1.,1.],len(lo))
    keep = (row>=0)&(col>=0)
    # Duplicate contributions are intentional and are summed by COO -> CSC.
    return tuple(_readonly(a[keep]) for a in (row,col,source,orientation))


def _assemble_local_jacobian(stencil, weight, n_free):
    row,col,source,orientation = stencil
    values = orientation*weight[source]
    matrix = coo_matrix((values,(row,col)),shape=(n_free,n_free)).tocsc()
    matrix.eliminate_zeros()
    return _finite(matrix,"local residual Jacobian")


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
        self._jacobian_stencil = _jacobian_stencil(
            self._lower,self._upper,self._mapping)
        # Exact Stage 01 support, independent of operation flux.
        # All underlying native arrays are checked on each evaluation.
        self._shape = self._input.gap_geometry.patch_area_m2.shape
        self._active = _readonly((~self._blocked)&(self._area>0)).reshape(self._shape)
        self._has_active = bool(np.any(self._active))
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

    def _evaluate_action(self, drops, flux_Hz_m2, *, with_jacobian):
        """Shared numerical action for diagnostic and lightweight paths."""
        # Stage 00 validates drops and operation flux. Cached geometry,
        # gap and physical support are validated at construction and the
        # actual native mapping/mesh checks precede this method.
        shape = self._shape
        if drops.shape != shape:
            raise DepositionError("native gap voltage drop shape changed")
        E = _signed_gap_field(drops,self._gap)
        q, dq = np.zeros(shape),np.zeros(shape)
        if self._has_active:
            qa,dqa = _charge_response_values(np.abs(E[self._active]),self._model.cfg)
            q[self._active] = qa
            dq[self._active] = dqa
        _finite(q,"local charge"); _finite(dq,"local charge slope")
        if np.any(q<0):
            raise DepositionError("local paired charge magnitude must be nonnegative")
        sign = np.sign(E)
        flux = np.broadcast_to(flux_Hz_m2,shape).ravel()
        rates = _finite(self._area*flux,"native source event rates")
        source_current = _finite(sign.ravel()*q.ravel()*rates,"local source current")
        current = _finite(self._B @ source_current,"assembled local current")

        jac = None
        if with_jacobian:
            # At q(0)>0 the signed current is discontinuous; use the
            # established zero Newton slope, not the magnitude slope.
            slope = np.where((sign==0)&(q!=0),0.,dq).ravel()
            weight = _finite(slope*rates/self._gap,"local residual slope")
            jac = _assemble_local_jacobian(self._jacobian_stencil,weight,len(self._free))
        action = LocalEQSAction(_readonly(sign),_readonly(q),_readonly(dq),
            _readonly(rates.reshape(shape)),_readonly(current),jac)
        return action,source_current

    def evaluate_action(self, voltage, *, with_jacobian=True):
        """Read one actual trial state and evaluate without diagnostic K.

        Synchronous borrowed input, detached numerical output. No full
        voltage snapshot, terminal-command export, profile objects or
        physical receiver-kernel construction. Current-only mode also
        omits sparse Jacobian assembly. All geometry/operation checks and
        charge/zero-field conventions remain. Not a production callback.
        """
        if not isinstance(with_jacobian,(bool,np.bool_)):
            raise DepositionError("with_jacobian must be boolean")
        self._check_mapping()
        drops,flux = self._input.sample_local_inputs(voltage)
        result,_ = self._evaluate_action(drops,flux,with_jacobian=with_jacobian)
        return result

    def evaluate(self, voltage, *, time_s, state_id, state_kind):
        """Evaluate the same action and materialize an owned diagnostic state."""
        self._check_mapping()
        m = self._model
        bound = self._input.capture(voltage,time_s=time_s,state_id=state_id,
                                    state_kind=state_kind)
        action,source_current = self._evaluate_action(
            bound.gap_voltage_drop_V,bound.state.flux_Hz_m2,with_jacobian=True)
        sign,q,dq = action.field_sign,action.charge_C_per_event,action.dcharge_dfield_C_m_V
        shape = q.shape
        q_eff = np.where(sign!=0,q,0.)
        gap_ids = tuple(f"{m.deposition_geometry.surface_id_prefix}:gap{i}"
                        for i in range(shape[0]))
        delta = ZeroSpreadProfile()
        profiles = paired_charge_profiles(
            lateral_xy_m=bound.gap_geometry.lateral_xy_m,gap_ids=gap_ids,
            event_basis="incident_per_gap",charge_C_per_event=q_eff,
            ion_shape=delta,electron_shape=delta)
        flux = np.broadcast_to(bound.state.flux_Hz_m2,shape).ravel()
        receiver_current = np.r_[source_current,-source_current]
        current = action.current_A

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
            bound,profiles,sign,q,dq,action.source_event_rate_Hz,
            _readonly(receiver_current),current,action.residual_jacobian_S,kernel)
