"""Optional Stage 04: conservative assembly for unobstructed planar gaps.

Offline physical K only. No EQS nodes, flux or implicit solver integration.
Source profiles are constant within declared source rectangles (evaluated at
their centroids); the receiving integral retains the source-position
correlation. Only exported 3D rectangular gas/plate supports are accepted.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import fsum, sqrt
from types import MappingProxyType
import warnings

import numpy as np
from scipy.integrate import quad, IntegrationWarning
from scipy.sparse import coo_matrix, csc_matrix

from .deposition_contracts import DepositionError
from .step_00_mandatory_domain_geometry import DomainGeometry2D, DomainGeometry3D
from .step_03_optional_deposition_profiles import (
    SourceDepositionProfiles, ZeroSpreadProfile, TabulatedOffsetProfile,
    SeparableOffsetProfile,
)
from .step_05_mandatory_physical_kernel import (
    PlanarSurfaceChart, RectangularPatch, DiskExcludedPatch, PlanarPatchLayout, PhysicalPlanarKernel,
    planar_surface_overlap,
)
from .step_01_optional_electric_field import _readonly

_TOL = 1e-10


def _positive_overlap(a, b):
    return all(min(a[i+1], b[i+1]) > max(a[i], b[i])
               for i in range(0, len(a), 2))


def _contains(outer, inner):
    return all(outer[i] <= inner[i] < inner[i+1] <= outer[i+1]
               for i in range(0, len(outer), 2))


def _box(region):
    geometry = region["geometry"]
    return (geometry.get("type") == "box"
            or (geometry.get("type") == "xz_extrusion"
                and geometry.get("cross_section", {}).get("type") == "box"))


@dataclass(frozen=True)
class PlanarGapSupport:
    """Derived from a resolved DOMAIN export; not a new geometry builder.

    IDs name the physical gas/plate interface, independently of tessellation.
    The input export is assumed to originate from the trusted input adapter;
    this primitive does not cryptographically authenticate forged snapshots.
    """
    geometry_id: str
    gap_id: str
    footprint_xy_m: tuple
    domain_xy_m: tuple
    source_chart: PlanarSurfaceChart
    lower_chart: PlanarSurfaceChart
    upper_chart: PlanarSurfaceChart
    blocked_x_intervals_m: tuple = ()
    blocked_xy_rectangles_m: tuple = ()
    disks_uvr_m: tuple = ()


def planar_gap_support(domain, gap_id, *, disk_node_mask_rectangles=None,
                       fractional_disk=False):
    """Derive a single unobstructed rectangular gas gap and its two plates.

    Conservative rejection of overlapping region bounds, including any
    spacers/closures. Require actual adjacent, covering rectangular
    resistive plates and a complete gas interval in the exported DOMAIN.
    No extrapolation across clipped-away plates or inferred surfaces.
    """
    if not isinstance(domain, DomainGeometry3D):
        raise DepositionError("planar assembly requires resolved 3D DOMAIN geometry")
    matches = [g for g in domain.gas_gaps if g["region_id"] == gap_id]
    if len(matches) != 1 or not _box(matches[0]):
        raise DepositionError("require a unique rectangular gas gap")
    gap = matches[0]
    b = tuple(gap["bounds_xyz_m"])
    db = tuple(domain.bounds_xyz_m)
    if not _contains(db, b) or not db[4] < b[4] < b[5] < db[5]:
        raise DepositionError("gap and both interfaces must lie inside DOMAIN")
    obstacles = tuple(r for r in domain.regions if r is not gap
                      and _positive_overlap(b, tuple(r["bounds_xyz_m"])))
    if not isinstance(fractional_disk,bool) or (fractional_disk and disk_node_mask_rectangles is not None):
        raise DepositionError("fractional disk and binary disk support are mutually exclusive")
    disks = ()
    if disk_node_mask_rectangles is None and not fractional_disk:
        if obstacles:
            raise DepositionError("obstructed gas gap is outside planar assembly scope")
        rectangles = ()
    else:
        # Internal exact-delta numerical support, not continuous disk subtraction.
        # The native binding authenticates these rectangles against the node mask.
        if domain.clipped or not obstacles:
            raise DepositionError("disk node mask requires complete native disk gap")
        for r in obstacles:
            rb = tuple(r["bounds_xyz_m"])
            geom = r["geometry"]
            if (r["role"] != "spacer" or geom.get("type") != "cylinder_z"
                    or r["object_id"] != gap["object_id"] or not _contains(b, rb)
                    or rb[4:] != b[4:]
                    or r["metadata"].get("gap_index") != gap["metadata"].get("gap_index")):
                raise DepositionError("unsupported obstructed 3D disk node-mask support")
            center = np.asarray(geom["center_xy_m"], dtype=float)
            radius = float(geom["radius_m"])
            if center.shape != (2,) or not np.all(np.isfinite(center)) or not np.isfinite(radius) or radius <= 0.:
                raise DepositionError("invalid native disk descriptor")
        if fractional_disk:
            disks = tuple(sorted(set((*r["geometry"]["center_xy_m"],r["geometry"]["radius_m"])
                                     for r in obstacles)))
        rectangles = () if fractional_disk else tuple(tuple(v) for v in disk_node_mask_rectangles)
        if any(len(v)!=4 or not np.all(np.isfinite(v)) or not _contains(b[:4], v)
               for v in rectangles):
            raise DepositionError("invalid disk node-mask rectangles")
    plates = []
    for side, z, edge in (("lower", b[4], 5), ("upper", b[5], 4)):
        candidates = [r for r in domain.regions
                      if r["role"] == "resistive_plate" and _box(r)
                      and r["object_id"] == gap["object_id"]
                      and r["bounds_xyz_m"][edge] == z
                      and _contains(tuple(r["bounds_xyz_m"][:4]), b[:4])]
        if len(candidates) != 1:
            raise DepositionError("require one adjacent covering rectangular plate")
        plate = candidates[0]
        # Reject any competing solid at the interface, even if its volume
        # lies wholly outside the gap. Conservative bounds, not ray tracing.
        if any(r is not gap and r is not plate
               and not any(r is obstacle for obstacle in obstacles)
               and r["bounds_xyz_m"][4] <= z <= r["bounds_xyz_m"][5]
               and _positive_overlap(b[:4], tuple(r["bounds_xyz_m"][:4]))
               for r in domain.regions):
            raise DepositionError("ambiguous planar interface")
        plates.append(plate)

    def chart(sid, z):
        return PlanarSurfaceChart(domain.geometry_id, sid, (0., 0., z),
                                  (1., 0., 0.), (0., 1., 0.))

    return PlanarGapSupport(
        domain.geometry_id, gap_id, b[:4], db[:4],
        chart(gap_id+":incident", b[4]+.5*(b[5]-b[4])),
        chart(gap_id+":"+plates[0]["region_id"]+":lower", b[4]),
        chart(gap_id+":"+plates[1]["region_id"]+":upper", b[5]),
        blocked_xy_rectangles_m=rectangles,disks_uvr_m=disks,
    )


def _clipped_convex_polygon_shadow_2d(geometry,bounds):
    """Clip the actual convex x-z section to its resolved rectangle."""
    try:
        vertices=np.asarray(geometry["vertices_m"],dtype=float)
    except (KeyError,TypeError,ValueError) as exc:
        raise DepositionError("invalid convex spacer polygon") from exc
    if (vertices.ndim!=2 or vertices.shape[1]!=2 or len(vertices)<3
            or not np.all(np.isfinite(vertices))):
        raise DepositionError("invalid convex spacer polygon")
    # Certify convex boundary order, for either orientation. Normalize
    # only for this sign check; the physical coordinates are not changed.
    relative=vertices-vertices[0]
    scale=float(np.max(np.abs(relative)))
    if not np.isfinite(scale) or scale<=0.:
        raise DepositionError("invalid convex spacer polygon")
    normalized=relative/scale
    edges=np.roll(normalized,-1,axis=0)-normalized
    if np.any(np.all(edges==0.,axis=1)):
        raise DepositionError("invalid convex spacer polygon")
    rel=normalized[None,:,:]-normalized[:,None,:]
    cross=edges[:,0,None]*rel[:,:,1]-edges[:,1,None]*rel[:,:,0]
    # The two endpoints of each edge are exactly collinear by definition.
    ii=np.arange(len(vertices))
    cross[ii,ii]=0.
    cross[ii,(ii+1)%len(vertices)]=0.
    if not (np.all(cross>=0.) and np.any(cross>0.)
            or np.all(cross<=0.) and np.any(cross<0.)):
        raise DepositionError("invalid convex spacer polygon")
    points=list(vertices)
    lo,hi,zlo,zhi=bounds
    for axis,limit,lower in ((0,lo,True),(0,hi,False),
                             (1,zlo,True),(1,zhi,False)):
        if not points:
            return None
        clipped=[]
        previous=points[-1]
        previous_inside=(previous[axis]>=limit if lower else previous[axis]<=limit)
        for current in points:
            inside=(current[axis]>=limit if lower else current[axis]<=limit)
            if inside!=previous_inside:
                fraction=(limit-previous[axis])/(current[axis]-previous[axis])
                crossing=previous+fraction*(current-previous)
                crossing[axis]=limit
                clipped.append(crossing)
            if inside:
                clipped.append(current)
            previous,previous_inside=current,inside
        points=clipped
    if len(points)<3:
        return None
    clipped=np.asarray(points)
    shifted=clipped-clipped[0]
    following=np.roll(shifted,-1,axis=0)
    twice_area=fsum(shifted[:,0]*following[:,1]-shifted[:,1]*following[:,0])
    if twice_area==0.:
        return None
    left,right=max(lo,float(np.min(clipped[:,0]))),min(hi,float(np.max(clipped[:,0])))
    return (left,right) if left<right else None


def projected_spacer_shadow_2d(region):
    """Project a resolved box, circle or convex polygon within its bounds.

    The interval is a trajectory shadow, not a rectangular material
    approximation. Tangency has zero projected measure.
    """
    lo,hi,zlo,zhi = tuple(region["bounds_uz_m"])
    geometry = region["geometry"]
    if (not all(np.isfinite((lo,hi,zlo,zhi)))
            or not lo<hi or not zlo<zhi):
        raise DepositionError("invalid projected spacer bounds")
    if geometry.get("type")=="box":
        return lo,hi
    if geometry.get("type")=="convex_polygon":
        return _clipped_convex_polygon_shadow_2d(geometry,(lo,hi,zlo,zhi))
    if geometry.get("type")!="circle":
        raise DepositionError("unsupported fractional strip obstruction shape")
    try:
        cx,cz,radius = (float(geometry[name]) for name in
                        ("center_x_m","center_z_m","radius_m"))
    except (KeyError,TypeError,ValueError) as exc:
        raise DepositionError("invalid circular spacer descriptor") from exc
    if not all(np.isfinite((cx,cz,radius))) or radius<=0.:
        raise DepositionError("invalid circular spacer descriptor")
    offset=max(zlo-cz,cz-zhi,0.)
    if offset>=radius:
        return None
    half=sqrt(max(0.,radius*radius-offset*offset))
    left,right=max(lo,cx-half),min(hi,cx+half)
    return (left,right) if left<right else None


def represented_delta_gap_support(domain, gap_id, *, fractional_strip=False,
                                  node_mask_intervals=None):
    """Exact zero-spread support for a native x-z reduction.

    The second chart coordinate is an integration measure of represented
    depth, not a reconstruction of omitted 3D geometry. Only native x-z
    embedding is accepted here; sliced/oblique sections and nonlocal
    transport require separate contracts.
    """
    if (not isinstance(domain,DomainGeometry2D)
            or domain.frame.kind!="native_2d"
            or domain.frame.origin_xy_m!=(0.,0.)
            or domain.frame.axis_u_xy!=(1.,0.)):
        raise DepositionError("represented delta requires native x-z DOMAIN")
    matches = [g for g in domain.gas_gaps if g["region_id"]==gap_id]
    if len(matches)!=1 or not _box(matches[0]):
        raise DepositionError("require a unique rectangular gas gap")
    gap = matches[0]
    b = tuple(gap["bounds_uz_m"])
    db = tuple(domain.bounds_uz_m)
    if not _contains(db,b) or not db[2]<b[2]<b[3]<db[3]:
        raise DepositionError("gap and both interfaces must lie inside DOMAIN")
    obstacles = tuple(r for r in domain.regions if r is not gap
                      and _positive_overlap(b,tuple(r["bounds_uz_m"])))
    if node_mask_intervals is not None and fractional_strip:
        raise DepositionError("node mask and fractional support are mutually exclusive")
    if obstacles and not fractional_strip and node_mask_intervals is None:
        raise DepositionError("obstructed gas gap is outside represented delta scope")
    # Only resolved in-gap spacers and full-height box side closures.
    # Do not infer the role or geometry of arbitrary competing solids.
    for r in obstacles:
        rb=tuple(r["bounds_uz_m"])
        kind=r["geometry"].get("type")
        if (r["object_id"]!=gap["object_id"] or not _contains(b,rb)
                or r["metadata"].get("gap_index")!=gap["metadata"].get("gap_index")):
            raise DepositionError("fractional strip requires authenticated in-gap obstructions")
        if r["role"]=="spacer" and kind in ("box","circle","convex_polygon"):
            continue
        if r["role"]=="side_closure" and kind=="box" and rb[2:]==b[2:]:
            side=r["metadata"].get("side")
            if (side=="left" and rb[0]==b[0] or side=="right" and rb[1]==b[1]):
                continue
        raise DepositionError("unsupported fractional strip obstruction")
    if node_mask_intervals is None:
        shadows = tuple(s for s in (projected_spacer_shadow_2d(r) for r in obstacles)
                        if s is not None)
    else:
        # Mesh-dependent blocked dual intervals supplied by the native binding;
        # never substitute the continuous geometric obstruction projection.
        shadows = tuple(tuple(v) for v in node_mask_intervals)
        if any(len(v)!=2 or not np.all(np.isfinite(v)) or not _contains(b[:2],v)
               for v in shadows):
            raise DepositionError("invalid native node-mask intervals")
    plates = []
    for z,edge in ((b[2],3),(b[3],2)):
        candidates = [r for r in domain.regions
                      if r["role"]=="resistive_plate" and _box(r)
                      and r["object_id"]==gap["object_id"]
                      and r["bounds_uz_m"][edge]==z
                      and _contains(tuple(r["bounds_uz_m"][:2]),b[:2])]
        if len(candidates)!=1:
            raise DepositionError("require one adjacent covering rectangular plate")
        plate = candidates[0]
        if any(r is not gap and r is not plate
               and not any(r is obstacle for obstacle in obstacles)
               and r["bounds_uz_m"][2]<=z<=r["bounds_uz_m"][3]
               and _positive_overlap(b[:2],tuple(r["bounds_uz_m"][:2]))
               for r in domain.regions):
            raise DepositionError("ambiguous represented planar interface")
        plates.append(plate)
    depth = domain.represented_depth_m
    if not np.isfinite(depth) or depth<=0:
        raise DepositionError("invalid represented depth")
    transverse = (-.5*depth,.5*depth)
    def chart(sid,z):
        return PlanarSurfaceChart(domain.geometry_id,sid+":represented-strip",
                                  (0.,0.,z),(1.,0.,0.),(0.,1.,0.))
    return PlanarGapSupport(domain.geometry_id,gap_id,(*b[:2],*transverse),
        (*db[:2],*transverse),chart(gap_id+":incident",b[2]+.5*(b[3]-b[2])),
        chart(gap_id+":"+plates[0]["region_id"]+":lower",b[2]),
        chart(gap_id+":"+plates[1]["region_id"]+":upper",b[3]),shadows)


def clear_x_intervals(lo,hi,shadows):
    """Complement of a union of projected interval shadows in [lo,hi]."""
    if hi<=lo:
        return ()
    cursor=lo
    clear=[]
    for a,b in sorted(shadows):
        if b<=cursor or a>=hi:
            continue
        if a>cursor:
            clear.append((cursor,min(a,hi)))
        cursor=max(cursor,min(b,hi))
        if cursor>=hi:
            break
    if cursor<hi:
        clear.append((cursor,hi))
    return tuple(clear)


def _axis_delta(a, b):
    return max(0., min(a[1], b[1])-max(a[0], b[0]))/(a[1]-a[0])


def _axis_table(a, b, edges):
    """Exact mean destination fraction for a uniform offset cell.

    Integrate overlap length of source interval and translated destination
    over each offset interval. The integrand is piecewise linear, with
    breakpoints at the four differences of source/receiver edges.
    """
    out = []
    width = a[1]-a[0]
    breaks = sorted({v-u for v in b for u in a})
    for lo, hi in zip(edges[:-1], edges[1:]):
        points = [lo, *(v for v in breaks if lo < v < hi), hi]
        def overlap(d):
            return max(0., min(a[1], b[1]-d)-max(a[0], b[0]-d))/width
        out.append(fsum(.5*(overlap(x)+overlap(y))*((y-x)/(hi-lo))
                        for x, y in zip(points[:-1], points[1:])))
    return np.asarray(out)


def _axis_continuous(shape, axis, a, b):
    scale = shape.scale_xy_m[axis]
    norm = shape._norm[axis]
    half = (np.inf if shape.half_width_xy_m is None
            else shape.half_width_xy_m[axis])
    width = a[1]-a[0]

    def mass(t):
        pos = a[0]+width*t
        lo, hi = max(b[0]-pos, -half), min(b[1]-pos, half)
        if lo >= hi:
            return 0.
        with np.errstate(over="ignore", under="ignore", divide="ignore"):
            return shape._interval(np.float64(lo)/scale,
                                   np.float64(hi)/scale)/norm

    # Resolve boundary transitions in the dimensionless integration
    # coordinate, including narrow distributions and intrinsic caps.
    offsets = [0., -scale, scale, -4*scale, 4*scale, -8*scale, 8*scale]
    if np.isfinite(half):
        offsets.extend((-half, half))
    points = sorted({(edge+offset-a[0])/width for edge in b for offset in offsets
                     if a[0] < edge+offset < a[1]})
    with warnings.catch_warnings():
        warnings.simplefilter("error", IntegrationWarning)
        try:
            val, err = quad(mass, 0., 1., points=points, epsabs=1e-13,
                            epsrel=1e-10, limit=max(100, 4*len(points)))
        except IntegrationWarning as exc:
            raise DepositionError("continuous source averaging did not converge") from exc
    if not np.isfinite(val) or not np.isfinite(err) or err > _TOL:
        raise DepositionError("continuous source averaging did not converge")
    return val


def averaged_profile_mass(shape, source_bounds_xy_m, receiver_bounds_xy_m):
    """Unit-mass profile fraction averaged over a uniform source rectangle.

    Exact delta and piecewise-constant table integration; continuous
    separable quadrature. Rectangle limits are finite physical coordinates.
    No detector clipping/renormalization or independent point sampling.
    """
    def bounds(v):
        a = np.asarray(v)
        if a.shape != (4,) or a.dtype.kind not in "iuf":
            raise DepositionError("require finite real rectangle bounds")
        a = tuple(map(float, a))
        if not all(np.isfinite(a)) or not (a[0]<a[1] and a[2]<a[3]):
            raise DepositionError("require finite ordered rectangle bounds")
        if not all(np.isfinite(a[i+1]-a[i]) for i in (0, 2)):
            raise DepositionError("rectangle widths must be finite")
        return a
    s, r = bounds(source_bounds_xy_m), bounds(receiver_bounds_xy_m)
    if isinstance(shape, ZeroSpreadProfile):
        val = _axis_delta(s[:2], r[:2])*_axis_delta(s[2:], r[2:])
    elif isinstance(shape, TabulatedOffsetProfile):
        x = _axis_table(s[:2], r[:2], shape.x_edges_m)
        y = _axis_table(s[2:], r[2:], shape.y_edges_m)
        val = y @ shape.cell_mass @ x
    elif isinstance(shape, SeparableOffsetProfile):
        val = (_axis_continuous(shape, 0, s[:2], r[:2])
               * _axis_continuous(shape, 1, s[2:], r[2:]))
    else:
        raise DepositionError("unsupported intrinsic profile")
    if not np.isfinite(val) or not -_TOL <= val <= 1.+_TOL:
        raise DepositionError("invalid averaged profile fraction")
    return float(val)


def _disk_tabulated_mass(shape, source, receiver_bounds, receiver_area, receiver_disks=()):
    """Exact restricted tabulated integral, or reject unresolved transitions.

    On clear rectangles use the existing exact table integral. Otherwise
    require a constant intrinsic density throughout the nominal displacement
    envelope (including zero outside the table). Active source averaging
    then cancels its own measure, leaving density times active receiver area.
    This is endpoint accounting, not transport through solid material.
    """
    def clear(bounds, disks):
        x0,x1,y0,y1 = bounds
        return not any(cx-r<x1 and cx+r>x0 and cy-r<y1 and cy+r>y0
                       for cx,cy,r in disks)
    b = source.bounds_uv_m
    if clear(b,source.disks_uvr_m) and clear(receiver_bounds,receiver_disks):
        return averaged_profile_mass(shape,b,receiver_bounds)
    x0,x1,y0,y1 = receiver_bounds
    lo_x,hi_x,lo_y,hi_y = x0-b[1],x1-b[0],y0-b[3],y1-b[2]
    xe,ye = shape.x_edges_m,shape.y_edges_m
    ix = np.flatnonzero((xe[:-1]<hi_x)&(xe[1:]>lo_x))
    iy = np.flatnonzero((ye[:-1]<hi_y)&(ye[1:]>lo_y))
    if not len(ix) or not len(iy):
        return 0.
    density = shape.cell_density_per_m2[np.ix_(iy,ix)]
    if not np.any(density):
        return 0.
    if (lo_x<xe[0] or hi_x>xe[-1] or lo_y<ye[0] or hi_y>ye[-1]
            or not np.all(density==density[0,0])):
        raise DepositionError("tabulated disk displacement envelope crosses a density transition")
    fraction = float(density[0,0]*receiver_area)
    if not np.isfinite(fraction) or not 0.<=fraction<=1.+_TOL:
        raise DepositionError("invalid tabulated disk profile fraction")
    return fraction


@dataclass(frozen=True, eq=False)
class ComponentChargeAccounting:
    input_C_per_event: np.ndarray
    received_C_per_event: np.ndarray
    escaped_C_per_event: np.ndarray
    unassigned_C_per_event: np.ndarray


@dataclass(frozen=True, eq=False)
class PlanarProfileAssembly:
    kernel: PhysicalPlanarKernel
    accounting: object
    # Retain exact descriptor association for reassembly, not a claim that
    # generic finite-cell projection preserves a delta under refinement.
    profiles: SourceDepositionProfiles
    receiver_sides: object


def assemble_planar_profiles(*, domain, gap_id, profiles, source, receiver,
                             receiver_sides, provenance, validity, state_id,
                             represented_strip=False,fractional_strip=False,
                             node_mask_intervals=None,disk_node_mask_rectangles=None,
                             fractional_disk=False,allow_nonmatching_disk=False,
                             allow_tabulated_disk=False):
    """Assemble a single-gap offline K with signed per-component accounting.

    Caller explicitly maps each component/source to lower or upper receiver
    (or 'none' for zero charge). This is not a polarity inference. Source
    patches are in C order of the profile lateral axes; coordinates must
    match centroids. Only per-gap incident normalization is supported here.
    Receiver patches may omit coverage; within-DOMAIN omissions are
    unassigned, outside-DOMAIN fractions escaped. No silent redistribution.
    Independent disk-excluded delta is an explicit single-gap opt-in:
    both receiving roles must cover exactly the declared source support.
    A further tabulated-disk opt-in accepts only exactly integrable pairs
    under the restricted displacement-envelope contract.
    """
    if (not isinstance(allow_tabulated_disk,bool) or (allow_tabulated_disk and
            (not fractional_disk or not allow_nonmatching_disk))):
        raise DepositionError("tabulated disk profiles require independent fractional disk support")
    if not isinstance(allow_nonmatching_disk,bool) or (allow_nonmatching_disk and not fractional_disk):
        raise DepositionError("independent disk delta requires fractional disk support")
    if not isinstance(represented_strip,bool):
        raise DepositionError("represented_strip must be boolean")
    if not isinstance(fractional_strip,bool) or (fractional_strip and not represented_strip):
        raise DepositionError("fractional strip requires represented 2D support")
    if node_mask_intervals is not None and not represented_strip:
        raise DepositionError("node mask requires represented 2D support")
    if (disk_node_mask_rectangles is not None or fractional_disk) and represented_strip:
        raise DepositionError("disk support requires native 3D support")
    support = (represented_delta_gap_support(domain,gap_id,fractional_strip=fractional_strip,
                                             node_mask_intervals=node_mask_intervals)
               if represented_strip else planar_gap_support(domain,gap_id,
                    disk_node_mask_rectangles=disk_node_mask_rectangles,
                    fractional_disk=fractional_disk))
    if (not isinstance(profiles, SourceDepositionProfiles)
            or profiles.gap_ids != (gap_id,)
            or profiles.event_basis != "incident_per_gap"):
        raise DepositionError("require matching single-gap per-gap event profiles")
    allowed_shapes = ((ZeroSpreadProfile,TabulatedOffsetProfile) if allow_tabulated_disk
                      else (ZeroSpreadProfile,))
    if (represented_strip or disk_node_mask_rectangles is not None or fractional_disk) and any(
            not isinstance(shape,allowed_shapes)
            for c in profiles.components
            for shape in (c.shapes if isinstance(c.shapes,tuple) else (c.shapes,))):
        raise DepositionError("tabulated disk supports only zero spread and tabulated offsets" if allow_tabulated_disk
                              else "represented strip supports exact zero spread only")
    for layout, role in ((source, "source"), (receiver, "receiver")):
        if (not isinstance(layout, PlanarPatchLayout) or layout.role != role
                or layout.geometry_id != support.geometry_id):
            raise DepositionError("layout role or DOMAIN identity mismatch")
        charts = ((support.source_chart,) if role == "source"
                  else (support.lower_chart, support.upper_chart))
        for patch in layout.patches:
            if fractional_disk:
                if not isinstance(patch,DiskExcludedPatch) or patch.disks_uvr_m!=support.disks_uvr_m:
                    raise DepositionError("disk-excluded layout differs from resolved disk support")
            elif isinstance(patch,DiskExcludedPatch):
                raise DepositionError("disk-excluded profile assembly is not yet supported without fractional disk opt-in")
            if patch.chart not in charts or not _contains(
                    support.footprint_xy_m, patch.bounds_uv_m):
                raise DepositionError("patch outside derived physical support")
            if any(_positive_overlap(patch.bounds_uv_m[:2],s)
                   for s in support.blocked_x_intervals_m):
                raise DepositionError("patch intersects projected spacer")
            if any(_positive_overlap(patch.bounds_uv_m,s)
                   for s in support.blocked_xy_rectangles_m):
                raise DepositionError("patch intersects blocked native disk rectangle")
    disk_fractions = {}
    if allow_nonmatching_disk:
        # Relabel only the already authenticated planar lateral chart onto
        # each parallel receiving interface. No physical frame inference.
        # Both marginals must close; no renormalization or omitted coverage.
        for side,chart in (("lower",support.lower_chart),("upper",support.upper_chart)):
            indices = [i for i,p in enumerate(receiver.patches) if p.chart==chart]
            if not indices:
                raise DepositionError("independent disk delta requires both receiving roles")
            incident = PlanarPatchLayout(source.geometry_id,"receiver",tuple(
                replace(p,chart=chart) for p in source.patches))
            receiving = PlanarPatchLayout(receiver.geometry_id,"receiver",tuple(
                receiver.patches[i] for i in indices))
            overlap = planar_surface_overlap(incident,receiving,allow_nonmatching_disk=True)
            T = overlap.density_transfer().tocoo()
            As,Ar = incident.area_m2,receiving.area_m2
            columns = [[] for _ in incident.patches]
            for i,j,w in zip(T.row,T.col,T.data):
                frac = w*Ar[i]/As[j]
                if not np.isfinite(frac) or frac<=0.:
                    raise DepositionError("invalid active disk overlap fraction")
                columns[j].append((indices[i],frac))
            disk_fractions[side] = columns
    elif fractional_disk:
        # Exact Dirac action on the same curved partition only. Nominal
        # bounds identify a patch; the charge density uses active area.
        n = len(source.patches)
        if len(receiver.patches)!=2*n or any(
                receiver.patches[j].chart!=support.lower_chart
                or receiver.patches[j+n].chart!=support.upper_chart
                or receiver.patches[j].bounds_uv_m!=p.bounds_uv_m
                or receiver.patches[j+n].bounds_uv_m!=p.bounds_uv_m
                or receiver.patches[j].area_m2!=p.area_m2
                or receiver.patches[j+n].area_m2!=p.area_m2
                for j,p in enumerate(source.patches)):
            raise DepositionError("fractional disk delta requires ordered matched layouts")
    xy = profiles.lateral_xy_m.reshape(-1, 2)
    if len(source.patches) != len(xy):
        raise DepositionError("source count must match profile coordinates")
    for point, patch in zip(xy, source.patches):
        x0,x1,y0,y1 = patch.bounds_uv_m
        centroid = np.array([x0+.5*(x1-x0), y0+.5*(y1-y0)])
        if not np.array_equal(point, centroid):
            raise DepositionError("profile coordinates must match ordered source centroids")
    if set(receiver_sides) != {c.component_id for c in profiles.components}:
        raise DepositionError("explicit receiver side required for every component")
    n, m = len(source.patches), len(receiver.patches)
    area = receiver.area_m2
    mats, accounts, side_map = {}, {}, {}
    total = csc_matrix((m,n), dtype=float)
    for c in profiles.components:
        q = c.charge_C_per_event.ravel()
        sides = receiver_sides[c.component_id]
        sides = (sides,)*n if isinstance(sides, str) else tuple(sides)
        if len(sides)!=n or any(s not in ("lower","upper","none") for s in sides):
            raise DepositionError("receiver side must be lower, upper or none")
        if any(s=="none" and v!=0. for s,v in zip(sides,q)):
            raise DepositionError("nonzero component requires explicit receiver side")
        side_map[c.component_id] = sides
        rows,cols,data = [],[],[]
        received, escaped, unassigned = (np.zeros(n) for _ in range(3))
        for j, (patch, charge, side) in enumerate(zip(source.patches,q,sides)):
            if charge == 0.:
                continue
            index = np.unravel_index(j, c.charge_C_per_event.shape)
            shape = c.profile_at(index).shape
            b = patch.bounds_uv_m
            chart = support.lower_chart if side=="lower" else support.upper_chart
            finite_disk = allow_tabulated_disk and isinstance(shape,TabulatedOffsetProfile)
            if finite_disk:
                db = support.domain_xy_m
                mass_in = _disk_tabulated_mass(shape,patch,db,(db[1]-db[0])*(db[3]-db[2]))
            else:
                mass_in = 1. if fractional_disk else averaged_profile_mass(shape,b,support.domain_xy_m)
            fractions = []
            if finite_disk:
                candidates = ((i,_disk_tabulated_mass(shape,patch,target.bounds_uv_m,
                                target.area_m2,target.disks_uvr_m))
                              for i,target in enumerate(receiver.patches) if target.chart==chart)
            elif allow_nonmatching_disk:
                candidates = disk_fractions[side][j]
            else:
                targets = ((j if side=="lower" else j+n,receiver.patches[j if side=="lower" else j+n]),) if fractional_disk else enumerate(receiver.patches)
                candidates = ((i,1. if fractional_disk else averaged_profile_mass(shape,b,target.bounds_uv_m))
                              for i,target in targets if target.chart==chart)
            for i,frac in candidates:
                if frac < 0.:
                    raise DepositionError("negative receiver fraction")
                if frac:
                    value = charge*frac/area[i]
                    if not np.isfinite(value) or value==0.:
                        raise DepositionError("receiver density not representable")
                    rows.append(i); cols.append(j); data.append(value)
                    fractions.append(frac)
            assigned = fsum(fractions)
            if not -_TOL <= assigned <= mass_in+_TOL:
                raise DepositionError("receiver coverage exceeds in-DOMAIN fraction")
            received[j] = charge*assigned
            escaped[j] = charge*(1.-mass_in)
            unassigned[j] = charge*(mass_in-assigned)
        k = coo_matrix((data,(rows,cols)),shape=(m,n)).tocsc()
        actual = np.asarray(area @ k).ravel()
        if (np.any(~np.isfinite(actual))
                or np.any(np.abs(actual-received)>_TOL*np.abs(q))
                or np.any(np.abs(actual+escaped+unassigned-q)>_TOL*np.abs(q))):
            raise DepositionError("species charge accounting failed")
        mats[c.component_id] = k
        total = total+k
        accounts[c.component_id] = ComponentChargeAccounting(
            *(_readonly(v) for v in (q, actual, escaped, unassigned)))
    kernel = PhysicalPlanarKernel(total, source=source, receiver=receiver,
        event_basis=profiles.event_basis, provenance=provenance, validity=validity,
        state_id=state_id, components=mats)
    return PlanarProfileAssembly(kernel,MappingProxyType(accounts),profiles,
                                 MappingProxyType(side_map))


@dataclass(frozen=True, eq=False)
class MultigapDeltaAssembly:
    """One block-local physical K and independent per-gap profile ledgers.

    Gap assemblies are in native increasing-z order. Each retains its
    own emitted/received/escaped/unassigned species ledger and descriptor.
    No primary-event or inter-gap transport model is inferred.
    """
    kernel: PhysicalPlanarKernel
    gap_assemblies: tuple


def assemble_multigap_delta_profiles(*,domain,source,receiver,gap_profiles,
                                    gap_receiver_sides,provenance,validity,
                                    state_id,represented_strip=False,fractional_strip=False,
                                    node_mask_by_gap=None,disk_mask_by_gap=None,
                                    fractional_disk=False):
    """Assemble each actual gas gap independently, then embed its sparse K.

    The combined source order is gap-major; receiving order is all lower
    patches then all upper patches. Cross-gap entries are structurally
    absent. Require exact delta profiles and complete matched layouts.
    """
    if len(gap_profiles)<2 or len(gap_profiles)!=len(gap_receiver_sides):
        raise DepositionError("multigap delta requires explicit profiles for each gap")
    ids=tuple(p.gap_ids[0] for p in gap_profiles if len(p.gap_ids)==1)
    if (len(ids)!=len(gap_profiles) or len(set(ids))!=len(ids)
            or set(ids)!={g["region_id"] for g in domain.gas_gaps}):
        raise DepositionError("multigap profile identities differ from DOMAIN")
    if fractional_strip and not represented_strip:
        raise DepositionError("fractional strip requires represented 2D support")
    if node_mask_by_gap is not None and (not represented_strip or set(node_mask_by_gap)!=set(ids)):
        raise DepositionError("node-mask gap identities differ from represented DOMAIN")
    if disk_mask_by_gap is not None and (represented_strip or set(disk_mask_by_gap)!=set(ids)):
        raise DepositionError("disk node-mask gap identities differ from native DOMAIN")
    if fractional_disk and (represented_strip or disk_mask_by_gap is not None):
        raise DepositionError("fractional disk requires native 3D disk support")
    def derive(domain,gap_id):
        return (represented_delta_gap_support(domain,gap_id,fractional_strip=fractional_strip,
                    node_mask_intervals=None if node_mask_by_gap is None else node_mask_by_gap[gap_id])
                if represented_strip else planar_gap_support(domain,gap_id,
                    disk_node_mask_rectangles=None if disk_mask_by_gap is None else disk_mask_by_gap[gap_id],
                    fractional_disk=fractional_disk))
    n,m=len(source.patches),len(receiver.patches)
    if m!=2*n:
        raise DepositionError("multigap delta requires matched receiver blocks")
    pieces=[]
    covered=[]
    component_entries={}
    for gap_id,profiles,sides in zip(ids,gap_profiles,gap_receiver_sides):
        if any(not isinstance(shape,ZeroSpreadProfile)
               for c in profiles.components
               for shape in (c.shapes if isinstance(c.shapes,tuple) else (c.shapes,))):
            raise DepositionError("multigap assembly supports exact zero spread only")
        support=derive(domain,gap_id)
        cols=np.array([i for i,p in enumerate(source.patches)
                       if p.chart==support.source_chart],dtype=int)
        rows=np.r_[cols,cols+n]
        if not len(cols) or any(
                receiver.patches[i].chart!=support.lower_chart
                or receiver.patches[i+n].chart!=support.upper_chart
                or receiver.patches[i].bounds_uv_m!=source.patches[i].bounds_uv_m
                or receiver.patches[i+n].bounds_uv_m!=source.patches[i].bounds_uv_m
                for i in cols):
            raise DepositionError("multigap delta requires ordered matched layouts")
        part_source=PlanarPatchLayout(source.geometry_id,"source",
                                      tuple(source.patches[i] for i in cols))
        part_receiver=PlanarPatchLayout(receiver.geometry_id,"receiver",
                                        tuple(receiver.patches[i] for i in rows))
        part=assemble_planar_profiles(domain=domain,gap_id=gap_id,profiles=profiles,
            source=part_source,receiver=part_receiver,receiver_sides=sides,
            provenance=provenance,validity=validity,state_id=state_id,
            represented_strip=represented_strip,fractional_strip=fractional_strip,
            node_mask_intervals=None if node_mask_by_gap is None else node_mask_by_gap[gap_id],
            disk_node_mask_rectangles=None if disk_mask_by_gap is None else disk_mask_by_gap[gap_id],
            fractional_disk=fractional_disk)
        pieces.append(part)
        covered.extend(cols.tolist())
        if component_entries and set(part.kernel.component_ids)!=set(component_entries):
            raise DepositionError("component identities differ between gas gaps")
        for name in part.kernel.component_ids:
            k=part.kernel.component_matrix(name).tocoo()
            component_entries.setdefault(name,[]).append((rows[k.row],cols[k.col],k.data))
    if covered!=list(range(n)):
        raise DepositionError("multigap source order or coverage differs")
    mats={}
    for name,entries in component_entries.items():
        row,col,data=(np.concatenate([e[i] for e in entries]) for i in range(3))
        mats[name]=coo_matrix((data,(row,col)),shape=(m,n)).tocsc()
    total=sum(mats.values(),csc_matrix((m,n),dtype=float))
    kernel=PhysicalPlanarKernel(total,source=source,receiver=receiver,
        event_basis="incident_per_gap",provenance=provenance,validity=validity,
        state_id=state_id,components=mats)
    return MultigapDeltaAssembly(kernel,tuple(pieces))
