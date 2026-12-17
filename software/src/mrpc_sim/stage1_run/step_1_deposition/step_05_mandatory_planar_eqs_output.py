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
    planar_gap_support, represented_delta_gap_support, clear_x_intervals,
    PlanarProfileAssembly, assemble_planar_profiles,
)
from .step_05_mandatory_physical_kernel import (
    PhysicalPlanarKernel, PlanarPatchLayout, RectangularPatch, DiskExcludedPatch,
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

    Complete active support required. Multigap and fractional 2D obstruction support are explicit opt-ins.
    A synchronous provider receives the actual owned F snapshot. It must
    return state-labelled K for that snapshot, not mutate the model or
    reuse a state identity for different electrical conditions. Identity
    and declarations are checked, not the scientific validity of K.
    """
    def __init__(self, model, *, represented_strip=False, multigap_delta=False,
                 fractional_strip=False,node_mask_strip=False,disk_node_mask=False,
                 fractional_disk=False,external_fractional_disk_kernel=False):
        self._input = MicrophysicsInputAdapter(model)
        self._model = model
        if not isinstance(represented_strip,bool) or not isinstance(multigap_delta,bool):
            raise DepositionError("planar support options must be boolean")
        if not isinstance(fractional_strip,bool) or (fractional_strip and not represented_strip):
            raise DepositionError("fractional strip requires represented 2D support")
        if fractional_strip and model.deposition_geometry.fractional_patch_area_m2 is None:
            raise DepositionError("fractional strip requires native fractional areas")
        if (not isinstance(node_mask_strip,bool) or (node_mask_strip and
                (not represented_strip or fractional_strip or
                 model.deposition_geometry.fractional_patch_area_m2 is not None))):
            raise DepositionError("node mask requires native binary represented 2D support")
        if (not isinstance(disk_node_mask,bool) or (disk_node_mask and
                (represented_strip or model.dimension!="3D" or
                 model.deposition_geometry.fractional_patch_area_m2 is not None))):
            raise DepositionError("disk node mask requires native binary 3D support")
        if (not isinstance(fractional_disk,bool) or (fractional_disk and
                (represented_strip or disk_node_mask or model.dimension!="3D" or
                 model.deposition_geometry.fractional_patch_area_m2 is None))):
            raise DepositionError("fractional disk requires native fractional 3D support")
        if (not isinstance(external_fractional_disk_kernel,bool)
                or (external_fractional_disk_kernel and
                    (not fractional_disk or represented_strip or multigap_delta
                     or disk_node_mask or model.n_gaps!=1))):
            raise DepositionError("external fractional disk kernel requires single-gap native fractional disk support")
        self._external_fractional_disk_kernel = external_fractional_disk_kernel
        self._fractional_disk = fractional_disk
        self._disk_node_mask = disk_node_mask
        self._fractional_strip = fractional_strip
        self._node_mask_strip = node_mask_strip
        self._represented_strip = represented_strip
        self._multigap_delta = multigap_delta
        self._ngaps = model.n_gaps
        if represented_strip:
            if model.dimension!="2D" or (self._ngaps!=1 and not multigap_delta):
                raise DepositionError("represented delta requires single-gap native 2D unless explicitly multigap")
        elif model.dimension!="3D" or (self._ngaps!=1 and not multigap_delta):
            raise DepositionError("planar EQS output requires a single-gap native 3D model")
        domain = self._input.domain_geometry
        if self._ngaps<1 or len(domain.gas_gaps)!=self._ngaps:
            raise DepositionError("resolved and native gap counts differ")
        # Order by physical lower interface, then certify against every
        # native gap row. Never infer a gap identity from lateral position.
        key = "bounds_uz_m" if represented_strip else "bounds_xyz_m"
        gaps = sorted(domain.gas_gaps,key=lambda g:g[key][-2])
        self._node_mask_by_gap = None
        self._disk_mask_by_gap = None
        self._disk_active_by_gap = None
        if node_mask_strip:
            # Independently reproduce the native raster-to-node mask. The
            # dual intervals are numerical support, not physical shadows.
            if model.cfg.get("temporal2d",{}).get("mesh",{}).get(
                    "deposition_patch_rule","node_mask")!="node_mask":
                raise DepositionError("node mask requires native node_mask rule")
            xe = _dual_edges(model.x)
            masks = []
            for lo,hi in zip(model.lower_interface_rows,model.upper_interface_rows):
                blocked = ((model.x < model.detector_x_min_m-1e-15) |
                           (model.x > model.detector_x_max_m+1e-15))
                cells = np.any(np.isin(model.world_role_elem[int(lo):int(hi),:],
                                       ("spacer","side_closure")),axis=0)
                blocked[:-1] |= cells
                blocked[1:] |= cells
                masks.append(blocked)
            masks = np.asarray(masks)
            if not np.array_equal(masks,model.deposition_geometry.blocked_columns):
                raise DepositionError("native node mask differs from rasterized obstruction roles")
            self._node_mask_by_gap = MappingProxyType({gap["region_id"]:tuple(
                (max(gap["bounds_uz_m"][0],xe[i]),min(gap["bounds_uz_m"][1],xe[i+1]))
                for i in np.flatnonzero(mask)
                if max(gap["bounds_uz_m"][0],xe[i])<min(gap["bounds_uz_m"][1],xe[i+1]))
                for gap,mask in zip(gaps,masks)})
        if disk_node_mask:
            if (model.cfg.get("geometry3d",{}).get("spacer_geometry")!="disk"
                    or model.cfg.get("temporal3d",{}).get("mesh",{}).get(
                        "deposition_patch_rule","node_mask")!="node_mask"):
                raise DepositionError("disk node mask requires native disk node_mask rule")
            xe,ye = _dual_edges(model.x),_dual_edges(model.y)
            X,Y = np.meshgrid(model.x,model.y,indexing="xy")
            masks,areas,blocked_by_gap,active_by_gap = [],[],{},{}
            for gap in gaps:
                gid = gap["region_id"]
                support = planar_gap_support(domain,gid,disk_node_mask_rectangles=())
                x0,x1,y0,y1 = support.footprint_xy_m
                wx = np.maximum(0.,np.minimum(xe[1:],x1)-np.maximum(xe[:-1],x0))
                wy = np.maximum(0.,np.minimum(ye[1:],y1)-np.maximum(ye[:-1],y0))
                nominal = wy[:,None]*wx[None,:]
                mask = nominal==0.
                for disk in domain.spacers:
                    if disk["metadata"].get("gap_index")!=gap["metadata"].get("gap_index"):
                        continue
                    geom = disk["geometry"]
                    if geom.get("type")!="cylinder_z":
                        raise DepositionError("unsupported non-cylinder in native disk gap")
                    cx,cy = geom["center_xy_m"]
                    radius = geom["radius_m"]
                    mask |= (X-cx)**2+(Y-cy)**2<=radius**2+1e-18
                blocked_rects,active_rects = [],[]
                for j,i in zip(*np.nonzero(nominal>0.)):
                    rect = (max(x0,xe[i]),min(x1,xe[i+1]),
                            max(y0,ye[j]),min(y1,ye[j+1]))
                    (blocked_rects if mask[j,i] else active_rects).append(rect)
                masks.append(mask.ravel())
                areas.append(nominal.ravel())
                blocked_by_gap[gid] = tuple(blocked_rects)
                active_by_gap[gid] = tuple(active_rects)
            g = model.deposition_geometry
            if (not np.array_equal(np.asarray(masks),g.blocked_columns)
                    or not np.allclose(np.asarray(areas),g.patch_area_m2,rtol=1e-12,atol=0.)):
                raise DepositionError("native disk node mask or nominal areas differ from resolved DOMAIN")
            self._disk_mask_by_gap = MappingProxyType(blocked_by_gap)
            self._disk_active_by_gap = MappingProxyType(active_by_gap)
        if fractional_disk:
            if (model.cfg.get("geometry3d",{}).get("spacer_geometry")!="disk"
                    or model.cfg.get("temporal3d",{}).get("mesh",{}).get(
                        "deposition_patch_rule","node_mask")!="fractional"):
                raise DepositionError("fractional disk requires native disk fractional rule")
            from mrpc_sim.stage1_run.step_2_eqs_evolution.projected_area import active_patch_areas
            active_by_gap,areas = {},[]
            for gap in gaps:
                support = planar_gap_support(domain,gap["region_id"],fractional_disk=True)
                x0,x1,y0,y1 = support.footprint_xy_m
                xe = np.clip(_dual_edges(model.x),x0,x1)
                ye = np.clip(_dual_edges(model.y),y0,y1)
                area = active_patch_areas(xe,ye,disks=support.disks_uvr_m)
                areas.append(area.ravel())
                active_by_gap[support.gap_id] = tuple(
                    (xe[i],xe[i+1],ye[j],ye[j+1]) for j,i in zip(*np.nonzero(area>0.)))
            g = model.deposition_geometry
            if (not np.allclose(np.asarray(areas),g.patch_area_m2,rtol=1e-12,atol=0.)
                    or not np.array_equal(np.asarray(areas)==0.,g.blocked_columns)):
                raise DepositionError("native fractional disk areas or mask differ from resolved DOMAIN")
            self._disk_active_by_gap = MappingProxyType(active_by_gap)
        def derive(domain,gap_id):
            return (represented_delta_gap_support(domain,gap_id,fractional_strip=fractional_strip,
                        node_mask_intervals=None if self._node_mask_by_gap is None else self._node_mask_by_gap[gap_id])
                    if represented_strip else planar_gap_support(domain,gap_id,
                        disk_node_mask_rectangles=None if self._disk_mask_by_gap is None else self._disk_mask_by_gap[gap_id],
                        fractional_disk=fractional_disk))
        supports = tuple(derive(domain,g["region_id"]) for g in gaps)
        self._supports = supports
        self._support = supports[0]  # retained single-gap compatibility
        self._n = model.N
        self._area = _readonly(model.deposition_geometry.patch_area_m2.ravel())
        self._blocked = _readonly(model.deposition_geometry.blocked_columns.ravel())
        self._lower = _readonly(model.deposition_geometry.lower_nodes.ravel())
        self._upper = _readonly(model.deposition_geometry.upper_nodes.ravel())
        nx,ny,nz = len(model.x), (1 if represented_strip else len(model.y)), len(model.z)
        plane = nx*ny
        self._plane_size = plane
        count = self._ngaps*plane
        if (self._n!=plane*nz or model.deposition_geometry.n_eqs_nodes!=self._n
                or any(v.shape!=(count,) for v in (
                    self._area,self._blocked,self._lower,self._upper))
                or np.any(self._lower<0) or np.any(self._upper>=self._n)
                or np.any(self._lower>=self._upper)):
            raise DepositionError("inconsistent native gap node layout")
        slots = np.tile(np.arange(plane),self._ngaps)
        if (not np.array_equal(self._lower%plane,slots)
                or not np.array_equal(self._upper%plane,slots)
                or not np.allclose(model.z[self._lower//plane],
                    np.repeat([s.lower_chart.origin_m[2] for s in supports],plane),
                    rtol=0.,atol=1e-12)
                or not np.allclose(model.z[self._upper//plane],
                    np.repeat([s.upper_chart.origin_m[2] for s in supports],plane),
                    rtol=0.,atol=1e-12)):
            raise DepositionError("native nodes do not lie on physical gap interfaces")
        xe = _dual_edges(model.x)
        entries,indices = [],[]
        reconstructed = np.zeros(count)
        gap_slices = []
        for g,support in enumerate(supports):
            x0,x1,y0,y1 = support.footprint_xy_m
            ye = np.array([y0,y1]) if represented_strip else _dual_edges(model.y)
            first = len(indices)
            for j in range(ny):
                for i in range(nx):
                    bounds = (max(x0,xe[i]),min(x1,xe[i+1]),
                              max(y0,ye[j]),min(y1,ye[j+1]))
                    if bounds[0]<bounds[1] and bounds[2]<bounds[3]:
                        slot = g*plane+j*nx+i
                        if (disk_node_mask or fractional_disk) and self._blocked[slot]:
                            continue
                        if fractional_disk:
                            p = DiskExcludedPatch("measure",support.source_chart,bounds,support.disks_uvr_m)
                            reconstructed[slot] = p.area_m2
                            entries.append((support,slot,bounds))
                            indices.append(slot)
                            continue
                        for lo,hi in clear_x_intervals(bounds[0],bounds[1],
                                                       support.blocked_x_intervals_m):
                            piece=(lo,hi,*bounds[2:])
                            reconstructed[slot]+=(hi-lo)*(bounds[3]-bounds[2])
                            entries.append((support,slot,piece))
                            indices.append(slot)
            if len(indices)==first:
                raise DepositionError("gas gap has no native receiving support")
            gap_slices.append(slice(first,len(indices)))
        expected_area = np.where(self._blocked,0.,self._area) if (node_mask_strip or disk_node_mask) else self._area
        if (not np.allclose(reconstructed,expected_area,rtol=1e-12,atol=0.)
                or not np.array_equal(self._blocked,reconstructed==0.)):
            raise DepositionError("native active areas differ from certified rectangular support")
        self._gap_slices = tuple(gap_slices)
        self._slots = _readonly(np.asarray(indices,dtype=int))
        def physical_patch(pid,support,side,bounds):
            chart = getattr(support,side+"_chart")
            return (DiskExcludedPatch(pid,chart,bounds,support.disks_uvr_m)
                    if fractional_disk else RectangularPatch(pid,chart,bounds))
        self._source = PlanarPatchLayout(domain.geometry_id,"source",tuple(
            physical_patch(f"eqs:source:{i}:{piece}",support,"source",bounds)
            for piece,(support,i,bounds) in enumerate(entries)))
        self._receiver = PlanarPatchLayout(domain.geometry_id,"receiver",tuple(
            physical_patch(f"eqs:{side}:{i}:{piece}",support,side,bounds)
            for side in ("lower","upper")
            for piece,(support,i,bounds) in enumerate(entries)))
        self._nodes = _readonly(np.r_[self._lower[self._slots],self._upper[self._slots]])
        # Independent coverage certification on every distinct gap chart.
        for layout,sides in ((self._source,("source",)),
                             (self._receiver,("lower","upper"))):
            def expected_rectangles(support):
                if disk_node_mask or fractional_disk:
                    return self._disk_active_by_gap[support.gap_id]
                return tuple((lo,hi,*support.footprint_xy_m[2:]) for lo,hi in
                    clear_x_intervals(*support.footprint_xy_m[:2],support.blocked_x_intervals_m))
            full = PlanarPatchLayout(domain.geometry_id,layout.role,tuple(
                physical_patch(f"full:{g}:{side}:{piece}",support,side,rect)
                for side in sides for g,support in enumerate(supports)
                for piece,rect in enumerate(expected_rectangles(support))))
            planar_surface_overlap(full,layout)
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
        if (m.N!=self._n or m.n_gaps!=self._ngaps or g.n_eqs_nodes!=self._n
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

    def _validate_external_disk_layouts(self,kernel):
        support = self._support
        b = support.footprint_xy_m
        for layout in (kernel.source,kernel.receiver):
            for patch in layout.patches:
                if (not isinstance(patch,DiskExcludedPatch)
                        or patch.disks_uvr_m!=support.disks_uvr_m):
                    raise DepositionError("external disk kernel differs from resolved disk support")
                v = patch.bounds_uv_m
                if not all(b[i]<=v[i]<v[i+1]<=b[i+1] for i in (0,2)):
                    raise DepositionError("external disk kernel patch outside gap bounds")

    def evaluate_disk_delta_profiles(self, voltage, *, time_s, state_id, state_kind, provider):
        """Reassemble retained zero-spread profiles directly on EQS receivers.

        Single-gap external fractional disk opt-in, uniform native flux only.
        The provider returns a PlanarProfileAssembly for the captured state.
        Its retained profiles and explicit sides are authoritative; its coarse
        numerical K and accounting are not used to compute the new current.
        Both original layouts must completely cover native active support.
        Output K retains the provider source order and uses native receivers.
        No implicit advance, field resampling or finite-cell delta projection.
        """
        if not self._external_fractional_disk_kernel:
            raise DepositionError("descriptor-aware output requires external fractional disk opt-in")
        inp,assembly = self._capture_provider(voltage,time_s=time_s,state_id=state_id,
                                             state_kind=state_kind,provider=provider)
        if not isinstance(assembly,PlanarProfileAssembly):
            raise DepositionError("descriptor-aware output requires retained profile assembly")
        old = assembly.kernel
        if not isinstance(old,PhysicalPlanarKernel) or old.state_id!=inp.state.state_id:
            raise DepositionError("profile assembly state identity differs from actual input")
        if old.event_basis!="incident_per_gap":
            raise DepositionError("profile assembly requires per-gap incident event basis")
        flux = inp.state.flux_Hz_m2.ravel()
        if not np.all(flux==flux[0]):
            raise DepositionError("descriptor-aware disk output requires uniform native flux")
        self._validate_external_disk_layouts(old)
        planar_surface_overlap(old.source,self._source,allow_nonmatching_disk=True)
        planar_surface_overlap(old.receiver,self._receiver,allow_nonmatching_disk=True)
        rebuilt = assemble_planar_profiles(
            domain=inp.domain_geometry,gap_id=self._support.gap_id,
            profiles=assembly.profiles,source=old.source,receiver=self._receiver,
            receiver_sides=assembly.receiver_sides,provenance=old.provenance,
            validity=old.validity,state_id=inp.state.state_id,
            fractional_disk=True,allow_nonmatching_disk=True)
        return self._evaluate_kernel(inp,rebuilt.kernel)

    def evaluate(self, voltage, *, time_s, state_id, state_kind, provider):
        """One external provider evaluation and conservative nodal assembly.

        No implicit advance, solver derivative, normalization or exterior
        transport. Provider K must use the single-gap incident event basis
        and cover both complete physical receiving surfaces and the source.
        The external fractional disk opt-in interprets K as a finite-cell
        constant density, not an analytic Dirac descriptor. Independent
        provider layouts are checked against the actual active DOMAIN.
        """
        inp,kernel = self._capture_provider(voltage,time_s=time_s,state_id=state_id,
                                            state_kind=state_kind,provider=provider)
        return self._evaluate_kernel(inp,kernel)

    def _evaluate_kernel(self,inp,kernel):
        a = inp.state
        if not isinstance(kernel,PhysicalPlanarKernel):
            raise DepositionError("external provider must return a physical planar kernel")
        if kernel.state_id!=a.state_id:
            raise DepositionError("kernel state identity differs from actual input")
        if kernel.event_basis!="incident_per_gap":
            raise DepositionError("planar EQS output requires per-gap incident event basis")
        if self._external_fractional_disk_kernel:
            # Both charts and exclusion measures are authenticated again
            # by overlap. Also forbid nominal bounds outside the gap,
            # even if a hypothetical exterior piece has zero active area.
            self._validate_external_disk_layouts(kernel)
        elif self._represented_strip or self._multigap_delta or self._disk_node_mask or self._fractional_disk:
            # This opt-in is the internal exact-delta reference, not an
            # arbitrary external finite-spread or independent-mesh 2D API.
            if kernel.source is not self._source or kernel.receiver is not self._receiver:
                raise DepositionError("local delta requires matched native layouts")
            n = len(self._slots)
            for k in (kernel.K_sigma_C_m2_per_event,
                      *(kernel.component_matrix(c) for c in kernel.component_ids)):
                row,col = k.nonzero()
                if np.any(row % n != col):
                    raise DepositionError("local delta supports exact zero spread only")
        sr = planar_surface_overlap(kernel.source,self._source,
                                    allow_nonmatching_disk=self._external_fractional_disk_kernel)
        rr = planar_surface_overlap(kernel.receiver,self._receiver,
                                    allow_nonmatching_disk=self._external_fractional_disk_kernel)
        flux = a.flux_Hz_m2.ravel()[self._slots % self._plane_size]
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
        flux = inp.state.flux_Hz_m2.ravel()[self._slots % self._plane_size]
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
