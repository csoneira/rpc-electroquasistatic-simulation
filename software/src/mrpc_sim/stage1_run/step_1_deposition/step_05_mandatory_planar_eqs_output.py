"""Mandatory A: independent finite-resolution physical K -> actual EQS nodes.

First explicit external F-to-A evaluation, on a native, unobstructed,
single-gap 3D rectangular detector. Not a Newton callback: no derivative
or structural connectivity is inferred from a numeric kernel. Imported
cell-pair-constant K is not an analytic Dirac descriptor.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

import numpy as np

from .deposition_contracts import DepositionError
from .step_00_mandatory_input import MicrophysicsInputAdapter, BoundMicrophysicsInput
from .step_01_optional_electric_field import _readonly
from .step_04_optional_physical_kernel_assembly import (
    planar_gap_support, represented_delta_gap_support,
)
from .step_05_mandatory_physical_kernel import (
    PhysicalPlanarKernel, PlanarPatchLayout, RectangularPatch,
    planar_surface_overlap,
)
from .step_05_mandatory_matched_delta import MatchedDeltaKernel
from .step_05_mandatory_kernel_projection import (
    _finite, receiver_current_from_input_rates_A,
)


def _dual_edges(nodes):
    # Same uncut node-centred control volumes as the native 3D geometry.
    return np.r_[nodes[0], .5*(nodes[:-1]+nodes[1:]), nodes[-1]]


def _check_balance(actual, expected, scale, label):
    _finite(np.asarray(actual), label)
    _finite(np.asarray(expected), label)
    _finite(np.asarray(scale), label)
    if np.any(np.abs(actual-expected)>1e-12*scale):
        raise DepositionError(label+" failed")


@dataclass(frozen=True, eq=False)
class ReceivedKernelCurrent:
    """Only received charge is known for an imported K, not emitted charge.

    Column charge and source current use the provider's source order;
    receiver current uses actual EQS receiver patch order, current_A
    the complete native nodal vector including prescribed nodes.
    """
    received_C_per_event: np.ndarray
    source_received_current_A: np.ndarray
    receiver_current_A: np.ndarray
    current_A: np.ndarray


@dataclass(frozen=True, eq=False)
class PlanarEQSOutput:
    input: BoundMicrophysicsInput
    kernel: PhysicalPlanarKernel | MatchedDeltaKernel
    source: PlanarPatchLayout
    receiver: PlanarPatchLayout
    receiver_nodes: np.ndarray
    native_flux_Hz_m2: np.ndarray
    input_event_rate_Hz: np.ndarray
    total: ReceivedKernelCurrent
    components: object

    @property
    def current_A(self):
        return self.total.current_A

    @property
    def receiver_current_A(self):
        return self.total.receiver_current_A


class PlanarEQSOutputBinding:
    """Authenticate actual native rectangular support once, recheck mapping.

    Full plate coverage required, no obstructed or multi-gap supports.
    A synchronous provider receives the actual owned F snapshot. It must
    return state-labelled K for that snapshot, not mutate the model or
    reuse a state identity for different electrical conditions. Identity
    and declarations are checked, not the scientific validity of K.
    """
    def __init__(self, model, *, represented_strip=False):
        self._input = MicrophysicsInputAdapter(model)
        self._model = model
        if not isinstance(represented_strip,bool):
            raise DepositionError("represented_strip must be boolean")
        self._represented_strip = represented_strip
        if represented_strip:
            if model.dimension!="2D" or model.n_gaps!=1:
                raise DepositionError("represented delta requires single-gap native 2D")
        elif model.dimension!="3D" or model.n_gaps!=1:
            raise DepositionError("planar EQS output requires a single-gap native 3D model")
        domain = self._input.domain_geometry
        if len(domain.gas_gaps)!=1:
            raise DepositionError("require exactly one resolved gas gap")
        support = (represented_delta_gap_support(domain,domain.gas_gaps[0]["region_id"])
                   if represented_strip else planar_gap_support(domain,domain.gas_gaps[0]["region_id"]))
        self._support = support
        self._n = model.N
        self._area = _readonly(model.deposition_geometry.patch_area_m2.ravel())
        self._blocked = _readonly(model.deposition_geometry.blocked_columns.ravel())
        self._lower = _readonly(model.deposition_geometry.lower_nodes.ravel())
        self._upper = _readonly(model.deposition_geometry.upper_nodes.ravel())
        nx,ny,nz = len(model.x), (1 if represented_strip else len(model.y)), len(model.z)
        if (self._n!=nx*ny*nz or model.deposition_geometry.n_eqs_nodes!=self._n
                or any(a.shape!=(nx*ny,) for a in (
                    self._area,self._blocked,self._lower,self._upper))
                or np.any(self._lower<0) or np.any(self._upper>=self._n)
                or np.any(self._lower>=self._upper)):
            raise DepositionError("inconsistent native gap node layout")
        slots = np.arange(nx*ny)
        if (not np.array_equal(self._lower%(nx*ny),slots)
                or not np.array_equal(self._upper%(nx*ny),slots)
                or not np.allclose(model.z[self._lower//(nx*ny)],
                                   support.lower_chart.origin_m[2],rtol=0.,atol=1e-12)
                or not np.allclose(model.z[self._upper//(nx*ny)],
                                   support.upper_chart.origin_m[2],rtol=0.,atol=1e-12)):
            raise DepositionError("native nodes do not lie on physical gap interfaces")
        x0,x1,y0,y1 = support.footprint_xy_m
        xe = _dual_edges(model.x)
        ye = np.array([y0,y1]) if represented_strip else _dual_edges(model.y)
        bounds,indices = [],[]
        reconstructed = np.zeros(nx*ny)
        for j in range(ny):
            for i in range(nx):
                b = (max(x0,xe[i]),min(x1,xe[i+1]),
                     max(y0,ye[j]),min(y1,ye[j+1]))
                if b[0]<b[1] and b[2]<b[3]:
                    slot = j*nx+i
                    reconstructed[slot]=(b[1]-b[0])*(b[3]-b[2])
                    bounds.append(b)
                    indices.append(slot)
        if (not bounds or not np.allclose(reconstructed,self._area,rtol=1e-12,atol=0.)
                or not np.array_equal(self._blocked,reconstructed==0.)):
            raise DepositionError("native active areas differ from unobstructed rectangular support")
        self._slots = _readonly(np.asarray(indices,dtype=int))
        self._source = PlanarPatchLayout(support.geometry_id,"source",tuple(
            RectangularPatch(f"eqs:source:{i}",support.source_chart,b)
            for i,b in zip(indices,bounds)))
        self._receiver = PlanarPatchLayout(support.geometry_id,"receiver",tuple(
            RectangularPatch(f"eqs:{side}:{i}",chart,b)
            for side,chart in (("lower",support.lower_chart),("upper",support.upper_chart))
            for i,b in zip(indices,bounds)))
        self._nodes = _readonly(np.r_[self._lower[self._slots],self._upper[self._slots]])
        # Establish complete DOMAIN coverage independently of matching area
        # sums or the geometry labels on a provider's layouts.
        for layout,charts in ((self._source,(support.source_chart,)),
                              (self._receiver,(support.lower_chart,support.upper_chart))):
            full = PlanarPatchLayout(support.geometry_id,layout.role,tuple(
                RectangularPatch("full:"+str(i),chart,support.footprint_xy_m)
                for i,chart in enumerate(charts)))
            planar_surface_overlap(full,layout)
        # Exact identity overlap is certified by construction: the lower
        # and upper patches reuse the source rectangles in the same order.
        self._matched_area = _readonly(self._source.area_m2)
        if not np.array_equal(self._receiver.area_m2,np.tile(self._matched_area,2)):
            raise DepositionError("matched receiving areas differ from source")

    @property
    def source(self):
        return self._source

    @property
    def receiver(self):
        return self._receiver

    @property
    def receiver_nodes(self):
        return self._nodes

    def _check_mapping(self):
        m = self._model
        g = m.deposition_geometry
        if (m.N!=self._n or m.n_gaps!=1 or g.n_eqs_nodes!=self._n
                or not np.array_equal(g.patch_area_m2.ravel(),self._area)
                or not np.array_equal(g.blocked_columns.ravel(),self._blocked)
                or not np.array_equal(g.lower_nodes.ravel(),self._lower)
                or not np.array_equal(g.upper_nodes.ravel(),self._upper)):
            raise DepositionError("native planar support changed; rebuild output binding")

    def _capture_provider(self, voltage, *, time_s, state_id, state_kind, provider):
        """Shared explicit F boundary and synchronous operation check."""
        if not callable(provider):
            raise DepositionError("external provider must be callable")
        self._check_mapping()
        inp = self._input.capture(voltage,time_s=time_s,state_id=state_id,state_kind=state_kind)
        kernel = provider(inp)
        self._check_mapping()
        # A provider receives only a snapshot, but may close over model
        # objects. Reject changes to actual sampled state/operation.
        after = self._input.capture(voltage,time_s=time_s,state_id=state_id,state_kind=state_kind)
        a,b = inp.state,after.state
        if (a.HV_V!=b.HV_V or not np.array_equal(a.flux_Hz_m2,b.flux_Hz_m2)
                or not np.array_equal(a.potential.reference_V,b.potential.reference_V)
                or not np.array_equal(a.potential.correction_V,b.potential.correction_V)):
            raise DepositionError("electrical input changed during external provider evaluation")
        return inp,kernel

    def evaluate(self, voltage, *, time_s, state_id, state_kind, provider):
        """One external provider evaluation and conservative nodal assembly.

        No implicit advance, solver derivative, normalization or exterior
        transport. Provider K must use the single-gap incident event basis
        and cover both complete physical receiving surfaces and the source.
        """
        inp,kernel = self._capture_provider(voltage,time_s=time_s,state_id=state_id,
                                            state_kind=state_kind,provider=provider)
        a = inp.state
        if not isinstance(kernel,PhysicalPlanarKernel):
            raise DepositionError("external provider must return a physical planar kernel")
        if kernel.state_id!=a.state_id:
            raise DepositionError("kernel state identity differs from actual input")
        if kernel.event_basis!="incident_per_gap":
            raise DepositionError("planar EQS output requires per-gap incident event basis")
        if self._represented_strip:
            # This opt-in is the internal exact-delta reference, not an
            # arbitrary external finite-spread or independent-mesh 2D API.
            if kernel.source is not self._source or kernel.receiver is not self._receiver:
                raise DepositionError("represented delta requires matched native layouts")
            n = len(self._slots)
            for k in (kernel.K_sigma_C_m2_per_event,
                      *(kernel.component_matrix(c) for c in kernel.component_ids)):
                row,col = k.nonzero()
                if np.any(row % n != col):
                    raise DepositionError("represented strip supports exact zero spread only")
        sr = planar_surface_overlap(kernel.source,self._source)
        rr = planar_surface_overlap(kernel.receiver,self._receiver)
        flux = a.flux_Hz_m2.ravel()[self._slots]
        rates = sr.input_event_rates_Hz(flux)
        total_events = _finite(self._source.area_m2@flux,"native event rate")
        _check_balance(rates.sum(),total_events,total_events,"source event conservation")

        def integrate(k):
            area = kernel.receiver.area_m2
            q = _finite(np.asarray(area@k).ravel(),"received column charge")
            source_current = _finite(q*rates,"received source current")
            receiver_current = receiver_current_from_input_rates_A(
                k,receiver=rr,input_event_rate_Hz=rates)
            nodal = np.bincount(self._nodes,weights=receiver_current,minlength=self._n)
            scale = _finite(float(area@(abs(k)@rates)),"absolute received current")
            _check_balance(receiver_current.sum(),source_current.sum(),scale,
                           "physical receiver current conservation")
            _check_balance(nodal.sum(),receiver_current.sum(),scale,
                           "nodal current conservation")
            unsigned_q = np.asarray(area@abs(k)).ravel()
            unsigned_receiver = receiver_current_from_input_rates_A(
                abs(k),receiver=rr,input_event_rate_Hz=rates)
            unsigned_nodal = np.bincount(self._nodes,weights=unsigned_receiver,minlength=self._n)
            return (ReceivedKernelCurrent(*(_readonly(v) for v in (
                q,source_current,receiver_current,nodal))),
                (unsigned_q,unsigned_q*rates,unsigned_receiver,unsigned_nodal))

        total, total_scale = integrate(kernel.K_sigma_C_m2_per_event)
        pieces = {name:integrate(kernel.component_matrix(name))
                  for name in kernel.component_ids}
        components = {name:pair[0] for name,pair in pieces.items()}
        if components:
            for i,field in enumerate(("received_C_per_event","source_received_current_A",
                                     "receiver_current_A","current_A")):
                expected = getattr(total,field)
                values = [getattr(c,field) for c in components.values()]
                summed = np.sum(values,axis=0)
                scale = total_scale[i]+np.sum([pair[1][i] for pair in pieces.values()],axis=0)
                _check_balance(summed,expected,scale,"component "+field)
        return PlanarEQSOutput(inp,kernel,self._source,self._receiver,self._nodes,
                               _readonly(flux),_readonly(rates),total,
                               MappingProxyType(components))

    def matched_delta_kernel(self, *, charge_C_per_event, field_sign, state_id):
        """Create lazy physical K on this binding's certified identity support."""
        return MatchedDeltaKernel(self._source,self._receiver,state_id,
                                  charge_C_per_event,field_sign,self._matched_area)

    def evaluate_matched_delta(self, voltage, *, time_s, state_id, state_kind, provider):
        """Explicit F/A path; no overlap reconstruction or K materialization.

        Accept only this binding's ordered, authenticated matched layouts.
        Nonmatching physical K must use the general evaluate method instead.
        All state, native support and conservation checks remain active.
        """
        inp,kernel = self._capture_provider(voltage,time_s=time_s,state_id=state_id,
                                            state_kind=state_kind,provider=provider)
        if not isinstance(kernel,MatchedDeltaKernel):
            raise DepositionError("matched output requires structured delta kernel")
        if (kernel.source is not self._source or kernel.receiver is not self._receiver
                or not np.array_equal(kernel._area_m2,self._matched_area)):
            raise DepositionError("matched delta kernel not bound to certified support")
        if kernel.state_id!=inp.state.state_id:
            raise DepositionError("kernel state identity differs from actual input")
        if kernel.event_basis!="incident_per_gap":
            raise DepositionError("planar EQS output requires per-gap incident event basis")
        flux = inp.state.flux_Hz_m2.ravel()[self._slots]
        rates = _finite(self._matched_area*flux,"matched source event rates")
        total_events = _finite(self._matched_area@flux,"native event rate")
        _check_balance(rates.sum(),total_events,total_events,"source event conservation")

        def integrate(component=None):
            lo,hi = kernel.receiving_charge_blocks_C(component)
            q = _finite(lo+hi,"received column charge")
            source_current = _finite(q*rates,"received source current")
            receiver_current = _finite(np.r_[lo*rates,hi*rates],"receiver current")
            nodal = _finite(np.bincount(self._nodes,weights=receiver_current,
                                        minlength=self._n),"nodal current")
            scale = _finite(np.sum(np.abs(receiver_current)),"absolute received current")
            _check_balance(receiver_current.sum(),source_current.sum(),scale,
                           "physical receiver current conservation")
            _check_balance(nodal.sum(),receiver_current.sum(),scale,
                           "nodal current conservation")
            return ReceivedKernelCurrent(*(_readonly(v) for v in (
                q,source_current,receiver_current,nodal)))

        total = integrate()
        components = {name:integrate(name) for name in kernel.component_ids}
        for name in ("received_C_per_event","source_received_current_A",
                     "receiver_current_A","current_A"):
            expected = getattr(total,name)
            values = [getattr(c,name) for c in components.values()]
            scale = _finite(np.abs(expected)+np.sum(np.abs(values),axis=0),
                            "component scale")
            _check_balance(np.sum(values,axis=0),expected,scale,"component "+name)
        return PlanarEQSOutput(inp,kernel,self._source,self._receiver,self._nodes,
                               _readonly(flux),_readonly(rates),total,
                               MappingProxyType(components))
