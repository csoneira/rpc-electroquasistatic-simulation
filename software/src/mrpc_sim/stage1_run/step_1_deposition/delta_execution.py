"""Three realizations of one exact matched-support delta deposition law.

First comparison harness: actual unobstructed single-gap rectangular 3D.
Full executes F/E/D/C/B/A independently of the direct action.
Structured executes F/analytic diagonal K/A; direct uses the existing
lightweight local action. No solver advancement or default change.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix, diags, vstack

from .deposition_contracts import DepositionError
from .deposition_models import ZERO_SPREAD_BACKEND, configured_deposition_backend
from .step_01_optional_electric_field import (
    evaluate_gap_electric_field, _signed_gap_field, _readonly,
)
from .step_01_optional_source_activity import evaluate_source_activity
from .step_02_optional_charge_response import evaluate_charge_response, _charge_response_values
from .step_03_optional_deposition_profiles import ZeroSpreadProfile, paired_charge_profiles
from .step_04_optional_physical_kernel_assembly import assemble_planar_profiles
from .step_05_mandatory_physical_kernel import PhysicalPlanarKernel
from .step_05_mandatory_planar_eqs_output import PlanarEQSOutputBinding
from .step_05_mandatory_local_eqs_output import LocalEQSOutputBinding, LocalEQSAction
from .step_05_mandatory_kernel_projection import _finite

MODES = ("full", "delta_structured", "delta_direct")


@dataclass(frozen=True, eq=False)
class DeltaEvaluation:
    mode: str
    action: LocalEQSAction
    physical_output: object | None
    profile_assembly: object | None
    field: object | None = None

    @property
    def current_A(self):
        return self.action.current_A

    @property
    def residual_jacobian_S(self):
        return self.action.residual_jacobian_S


class DeltaExecution:
    """Compare modes on the same actual model and native source partition.

    Native nodal q is treated as constant over its authenticated dual
    rectangle. C/B use the rectangle centroid only to identify that
    support; do not resample the electrical field at the centroid.
    The structured first implementation materializes diagonal blocks;
    future lazy structured K is an optimization, not a different law.
    """
    def __init__(self, model):
        self._model = model
        self._planar = PlanarEQSOutputBinding(model)
        self._direct = LocalEQSOutputBinding(model)
        self._slots = self._planar._slots
        self._free = _readonly(np.asarray(model.free_idx,dtype=int))
        self._mapping = _readonly(np.asarray(model._global_to_free,dtype=int))
        self._gap = float(model.gap)
        self._n = model.N
        nodes = self._planar.receiver_nodes
        n = len(self._slots)
        columns = np.arange(n)
        # Independent incidence algebra, not the direct cached COO stencil.
        B = coo_matrix((np.r_[np.ones(n),-np.ones(n)],
                        (nodes,np.r_[columns,columns])),shape=(self._n,n)).tocsc()
        self._Bf = B[self._free,:].tocsc()
        self._centroids = _readonly(np.asarray([
            (x0+.5*(x1-x0),y0+.5*(y1-y0))
            for x0,x1,y0,y1 in (p.bounds_uv_m for p in self._planar.source.patches)
        ]))

    def _check(self):
        m = self._model
        if configured_deposition_backend(m.cfg)!=ZERO_SPREAD_BACKEND:
            raise DepositionError("delta execution requires zero-spread backend")
        if (m.N!=self._n or m.gap!=self._gap
                or not np.array_equal(m.free_idx,self._free)
                or not np.array_equal(m._global_to_free,self._mapping)):
            raise DepositionError("native delta mapping changed; rebuild execution")

    def evaluate(self, voltage, *, mode, time_s, state_id, state_kind,
                 with_jacobian=True):
        if mode not in MODES:
            raise DepositionError("unknown delta execution mode")
        if not isinstance(with_jacobian,(bool,np.bool_)):
            raise DepositionError("with_jacobian must be boolean")
        self._check()
        if mode=="delta_direct":
            return DeltaEvaluation(mode,self._direct.evaluate_action(
                voltage,with_jacobian=with_jacobian),None,None)

        assembly = None
        field = None
        q = dq = sign = None
        def provider(inp):
            nonlocal assembly,field,q,dq,sign
            g = inp.gap_geometry
            if mode=="full":
                field = evaluate_gap_electric_field(
                    gap_voltage_drop_V=inp.gap_voltage_drop_V,
                    gap_length_m=g.gap_length_m,lateral_xy_m=g.lateral_xy_m)
                activity = evaluate_source_activity(
                    E_eff_V_m=field.E_eff_V_m,flux_Hz_m2=inp.state.flux_Hz_m2,
                    patch_area_m2=g.patch_area_m2,blocked=g.blocked)
                active = activity.physical_support
                sign = field.field_sign
                E_abs = field.E_abs_V_m
            else:
                E = _signed_gap_field(inp.gap_voltage_drop_V,self._gap)
                sign = np.sign(E)
                E_abs = np.abs(E)
                active = (~g.blocked)&(g.patch_area_m2>0)
            q,dq = np.zeros(sign.shape),np.zeros(sign.shape)
            if np.any(active):
                if mode=="full":
                    response = evaluate_charge_response(E_abs_V_m=E_abs[active],cfg=self._model.cfg)
                    q[active],dq[active] = response.charge_C_per_event,response.dcharge_dfield_C_m_V
                else:
                    q[active],dq[active] = _charge_response_values(E_abs[active],self._model.cfg)
            _finite(q,"delta charge"); _finite(dq,"delta slope")
            if np.any(q<0):
                raise DepositionError("delta charge magnitude must be nonnegative")
            p = sign.ravel()[self._slots]
            mag = np.where(p!=0,q.ravel()[self._slots],0.)
            source,receiver = self._planar.source,self._planar.receiver
            domain = inp.domain_geometry
            if mode=="full":
                delta = ZeroSpreadProfile()
                profiles = paired_charge_profiles(lateral_xy_m=self._centroids,
                    gap_ids=(domain.gas_gaps[0]["region_id"],),event_basis="incident_per_gap",
                    charge_C_per_event=mag[None,:],ion_shape=delta,electron_shape=delta)
                ion = tuple("lower" if s>0 else "upper" if s<0 else "none" for s in p)
                electron = tuple("upper" if s>0 else "lower" if s<0 else "none" for s in p)
                assembly = assemble_planar_profiles(domain=domain,
                    gap_id=domain.gas_gaps[0]["region_id"],profiles=profiles,
                    source=source,receiver=receiver,receiver_sides={
                        "positive_ion":ion,"electron":electron},
                    provenance="independent full delta reference",
                    validity="matched native single-gap planar support",state_id=inp.state.state_id)
                return assembly.kernel

            density = _finite(mag/source.area_m2,"structured delta density")
            def blocks(lo,hi):
                return vstack((diags(lo,format="csc"),diags(hi,format="csc")),format="csc")
            ions = blocks(np.where(p>0,density,0.),np.where(p<0,density,0.))
            electrons = blocks(np.where(p<0,-density,0.),np.where(p>0,-density,0.))
            return PhysicalPlanarKernel(ions+electrons,source=source,receiver=receiver,
                event_basis="incident_per_gap",provenance="analytic matched delta",
                validity="matched native single-gap planar support",state_id=inp.state.state_id,
                components={"positive_ion":ions,"electron":electrons})

        # A computes the current from the independently constructed physical K.
        # Neither path calls the direct action to calculate its reference current.
        output = self._planar.evaluate(voltage,time_s=time_s,state_id=state_id,
                                       state_kind=state_kind,provider=provider)
        self._check()
        native_rates = np.zeros(q.size)
        native_rates[self._slots] = output.input_event_rate_Hz
        jac = None
        if with_jacobian:
            # Step 2 selected residual derivative for exact matched Dirac.
            # Both explicit modes use incidence multiplication, independent
            # of the direct numerical stencil; verify also by finite differences.
            slope = np.where((sign==0)&(q!=0),0.,dq).ravel()[self._slots]
            w = _finite(slope*output.input_event_rate_Hz/self._gap,"delta residual slope")
            jac = _finite((self._Bf@diags(w,format="csc")@self._Bf.T).tocsc(),
                          "delta residual Jacobian")
            jac.eliminate_zeros()
        action = LocalEQSAction(_readonly(sign),_readonly(q),_readonly(dq),
            _readonly(native_rates.reshape(q.shape)),output.current_A,jac)
        return DeltaEvaluation(mode,action,output,assembly,field)
