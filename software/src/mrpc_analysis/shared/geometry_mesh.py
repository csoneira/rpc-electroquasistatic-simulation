#!/usr/bin/env python3
"""Preflight geometry and mesh plots for every discovered proposal.

This deliberately constructs WORLD and mesh axes only. It never builds or runs
the EQS solver, so it is safe to use before a potentially expensive proposal run.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib.collections import PolyCollection
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, to_rgb
from matplotlib.patches import Patch
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "software" / "src"))

from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d import RPC3DSpatialModel
from mrpc_sim.stage0_setup.rpc_world import RUNTIME_SPACER_ID, build_rpc_world_mesh, build_rpc_world_setup
from mrpc_sim.stage0_setup.geometry_dimensions import detector_domain_y_mm
from mrpc_sim.stage0_setup.world_slice import slice_rpc_world_setup
from mrpc_sim.proposal.expansion import load_proposal_catalog
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage0_setup.world_mesh import rasterize_world_materials

PROPOSALS = ROOT / "configs" / "specific" / "proposals"


def _setup(spec):
    cfg = json.loads(json.dumps(spec.cfg))
    if spec.dimension.upper() == "2D" and "geometry_slice_2d" in cfg:
        geometry3d = cfg.get("geometry3d", {}) or {}
        if geometry3d.get("spacer_geometry") == "disk":
            cfg["geometry"]["spacer_width_mm"] = float(
                geometry3d["disk_spacer_diameter_mm"]
            )
    setup = build_rpc_world_setup(
        cfg, spec.layout, spec.spacer_shape, float(spec.rho_ohm_cm) / 100.0
    )
    if spec.dimension.upper() == "2D" and "geometry_slice_2d" in cfg:
        setup = slice_rpc_world_setup(setup, cfg)
    return setup, cfg


def _mesh(spec, setup, cfg=None):
    cfg = cfg or spec.cfg
    if spec.dimension.upper() == "2D":
        x, z = build_rpc_world_mesh(cfg, setup, spec.layout, spec.spacer_shape)
        return x, None, z
    # The 3D mesh-axis builders are independent of solver assembly. Calling
    # them on a lightweight shell avoids the model constructor's dense-sized
    # rasterization, sparse matrices and capacitance factorization.
    shell = RPC3DSpatialModel.__new__(RPC3DSpatialModel)
    shell.cfg = spec.cfg
    shell.world = setup.world
    shell.layout = spec.layout
    shell.spacer_shape = spec.spacer_shape
    shell.n_gaps = int(spec.cfg["geometry"]["n_gaps"])
    shell.electrode_cfg = spec.cfg.get("geometry3d", {}).get("electrode_model")
    world3d = spec.cfg["world3d"]
    shell.y_min_m = float(world3d["y_min_mm"]) * 1e-3
    shell.y_max_m = float(world3d["y_max_mm"]) * 1e-3
    mesh_cfg = spec.cfg.get("temporal3d", {}).get("mesh", {})
    return shell._build_x_axis(mesh_cfg), shell._build_y_axis(mesh_cfg), shell._build_z_axis(mesh_cfg)


def _signature(spec, axes):
    cfg = spec.cfg
    physical = {
        "dimension": spec.dimension,
        "geometry": cfg.get("geometry"),
        "geometry3d": cfg.get("geometry3d"),
        "world": cfg.get("world"),
        "world3d": cfg.get("world3d"),
        "geometry_slice_2d": cfg.get("geometry_slice_2d"),
        "hv_feed": cfg.get("hv_feed"),
        "mesh": cfg.get("temporal3d", {}).get("mesh") if spec.dimension.upper() == "3D" else cfg.get("temporal2d", {}).get("mesh"),
        "shape": spec.spacer_shape,
        "layout": spec.layout,
    }
    digest = hashlib.sha1(json.dumps(physical, sort_keys=True, default=str).encode()).hexdigest()[:10]
    # Axis data disambiguates any effective-mesh changes not captured above.
    for axis in axes:
        if axis is not None:
            digest += hashlib.sha1(np.asarray(axis, dtype="<f8").tobytes()).hexdigest()[:4]
    return digest


def _plot_mesh(ax, x, z, *, y=None, xlabel="x [mm]", ylabel="z [mm]"):
    # Plot at most about 120 lines per axis to keep meshes legible and files light.
    stride_x = max(1, int(np.ceil((len(x) - 1) / 120)))
    stride_z = max(1, int(np.ceil((len(z) - 1) / 120)))
    for xx in x[::stride_x]:
        ax.axvline(xx * 1e3, color="#334155", linewidth=0.22, alpha=0.68)
    if x[-1] not in x[::stride_x]:
        ax.axvline(x[-1] * 1e3, color="#334155", linewidth=0.22, alpha=0.68)
    for zz in z[::stride_z]:
        ax.axhline(zz * 1e3, color="#334155", linewidth=0.22, alpha=0.68)
    if z[-1] not in z[::stride_z]:
        ax.axhline(z[-1] * 1e3, color="#334155", linewidth=0.22, alpha=0.68)
    ax.set(xlabel=xlabel, ylabel=ylabel, aspect="equal")
    ax.set_xlim(x[0] * 1e3, x[-1] * 1e3)
    ax.set_ylim(z[0] * 1e3, z[-1] * 1e3)
    ax.grid(False)
    ax.set_facecolor("white")
    ax.set_title(f"Mesh: {len(x)-1} × {len(z)-1} cells" + (f" (y={y*1e3:.3g} mm)" if y is not None else ""))


def _material_raster(world, materials, x, z):
    raster = rasterize_world_materials(world, x, z, materials)
    ids = sorted(set(map(str, raster.material_id_elem.ravel())))
    index = {name: i for i, name in enumerate(ids)}
    values = np.vectorize(index.__getitem__)(raster.material_id_elem)
    colors = plt.get_cmap("tab20", max(len(ids), 1))(np.arange(len(ids)))
    return values, ids, ListedColormap(colors)


def _draw_xz(ax, world, materials, x, z, title="Geometry/materials", xlabel="x"):
    values, ids, cmap = _material_raster(world, materials, x, z)
    ax.pcolormesh(x * 1e3, z * 1e3, values, cmap=cmap, shading="flat", vmin=-0.5, vmax=len(ids)-0.5)
    ax.set(xlabel=f"{xlabel} [mm]", ylabel="z [mm]", aspect="equal", title=title)
    ax.set_xlim(x[0] * 1e3, x[-1] * 1e3)
    ax.set_ylim(z[0] * 1e3, z[-1] * 1e3)
    handles = [Patch(facecolor=cmap(i), label=name) for i, name in enumerate(ids)]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=6, frameon=False)


def _plot_2d(spec, setup, axes, output, cfg=None):
    cfg = cfg or spec.cfg
    x, _, z = axes
    section = cfg.get("geometry_slice_2d", {}) or {}
    if "theta_deg" in section or "b_mm" in section:
        xlabel = "u"
        slice_label = f"θ={float(section['theta_deg']):g}°, b={float(section['b_mm']):g} mm"
    else:
        plane = str(section.get("plane", "xz")).lower()
        coordinate = float(section.get("coordinate_mm", 0.0))
        xlabel = "y" if plane == "yz" else "x"
        slice_label = f"{plane}={coordinate:g} mm"
    fig, (geom, mesh) = plt.subplots(1, 2, figsize=(13, 6), constrained_layout=True)
    _draw_xz(geom, setup.world, setup.materials, x, z, xlabel=xlabel)
    _plot_mesh(mesh, x, z, xlabel=f"{xlabel} [mm]")
    fig.suptitle(
        f"{spec.label} — 2D {slice_label} geometry and mesh",
        fontsize=13,
    )
    fig.savefig(output, dpi=170, bbox_inches="tight")
    plt.close(fig)


def _project_3d(points, azimuth_deg, elevation_deg):
    """Orthographically project xyz points without requiring mplot3d."""
    points = np.asarray(points, dtype=float)
    az = np.deg2rad(azimuth_deg)
    el = np.deg2rad(elevation_deg)
    x, y, z = points.T
    horizontal = np.cos(az)*x - np.sin(az)*y
    depth_axis = np.sin(az)*x + np.cos(az)*y
    vertical = -np.sin(el)*depth_axis + np.cos(el)*z
    depth = np.cos(el)*depth_axis + np.sin(el)*z
    return np.column_stack((horizontal, vertical)), depth


def _region_y_halfwidth(region, cfg, y_bounds):
    role = region.role
    feed = cfg.get("hv_feed", {})
    if role in {"conductive_lead", "connector_insulation"}:
        depth = float(feed.get("depth_mm", feed.get("width_mm", 2.0)))
        if role == "connector_insulation":
            depth += 2.0*float(feed.get("insulation_thickness_mm", 0.0))
        return 0.5*depth*1e-3
    if role == "hv_source_enclosure":
        return 0.5*float(
            feed.get("housing_depth_mm", feed.get("depth_mm", feed.get("width_mm", 2.0)))
        )*1e-3
    if role == "spacer":
        length = float(cfg.get("geometry3d", {}).get("spacer_length_mm", (y_bounds[1]-y_bounds[0])*1e3))*1e-3
        return 0.5*min(length, y_bounds[1]-y_bounds[0], detector_domain_y_mm(cfg)*1e-3)
    return 0.5*(y_bounds[1]-y_bounds[0])


def _region_y_center(region, cfg):
    if region.role in {"conductive_lead", "connector_insulation", "hv_source_enclosure"}:
        return float(cfg.get("hv_feed", {}).get("detector_tap_y_mm", 0.0))*1e-3
    return 0.0


def _box_faces(bounds):
    x0,x1,y0,y1,z0,z1=bounds
    vertices=np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],
                       [x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]])
    return vertices, ((0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0))


def _solid_faces(region, cfg, y_bounds):
    """Return polygon faces for the full 3D extrusion of a WORLD region."""
    b=region.bounds
    half_y=_region_y_halfwidth(region,cfg,y_bounds)
    center_y=_region_y_center(region,cfg)
    y0=max(y_bounds[0],center_y-half_y); y1=min(y_bounds[1],center_y+half_y)
    if y1<=y0: return []
    kind=str(region.geometry.get("type","box"))
    if kind=="circle":
        cx=float(region.geometry["center_x_m"]); cz=float(region.geometry["center_z_m"])
        radius=float(region.geometry["radius_m"])
        theta=np.linspace(0,2*np.pi,25)
        ring=np.column_stack((cx+radius*np.cos(theta),cz+radius*np.sin(theta)))
        faces=[]
        for i in range(len(theta)-1):
            a=ring[i]; c=ring[i+1]
            faces.append([(a[0],y0,a[1]),(c[0],y0,c[1]),(c[0],y1,c[1]),(a[0],y1,a[1])])
        faces.extend([[(xx,y0,zz) for xx,zz in ring[:-1]],[(xx,y1,zz) for xx,zz in ring[:-1]]])
        return faces
    bounds=(b.x_min_m,b.x_max_m,y0,y1,b.z_min_m,b.z_max_m)
    vertices,face_indices=_box_faces(bounds)
    return [[vertices[i] for i in face] for face in face_indices]


def _disk_faces(cfg, gap_bounds, y_bounds, x_origin_m):
    geom=cfg.get("geometry3d",{})
    if geom.get("spacer_geometry")!="disk": return []
    radius=0.5*float(geom["disk_spacer_diameter_mm"])*1e-3
    centers=geom.get("disk_spacer_centers_xy_mm_by_gap")
    if centers is None:
        centers=[geom.get("disk_spacer_centers_xy_mm",[]) for _ in gap_bounds]
    theta=np.linspace(0,2*np.pi,33)
    faces=[]
    for gi,layer in enumerate(centers):
        z0,z1=gap_bounds[gi]
        for cx_mm,cy_mm in layer:
            cx=x_origin_m+float(cx_mm)*1e-3; cy=float(cy_mm)*1e-3
            ring=[(cx+radius*np.cos(t),cy+radius*np.sin(t)) for t in theta]
            for i in range(len(theta)-1):
                a=ring[i]; b=ring[i+1]
                faces.append([(a[0],a[1],z0),(b[0],b[1],z0),(b[0],b[1],z1),(a[0],a[1],z1)])
            faces.extend([[(xx,yy,z0) for xx,yy in ring[:-1]],[(xx,yy,z1) for xx,yy in ring[:-1]]])
    return faces


def _electrode_solids(spec):
    """Return visible finite-thickness outer films and silver traces."""
    cfg = spec.cfg
    block = cfg.get("geometry3d", {}).get("electrode_model")
    if not block:
        return []
    width_x = float(cfg["geometry"]["domain_mm"])*1e-3
    width_y = detector_domain_y_mm(cfg)*1e-3
    x0 = float(cfg.get("world", {}).get("detector_origin_x_mm", 0.0))*1e-3
    y0 = -0.5*width_y
    z0 = float(cfg.get("world", {}).get("detector_origin_z_mm", 0.0))*1e-3
    n_gaps = int(cfg["geometry"]["n_gaps"])
    gap = float(cfg["geometry"]["gap_mm"])*1e-3
    glass = float(cfg["geometry"]["glass_thickness_mm"])*1e-3
    z1 = z0 + (n_gaps + 1)*glass + n_gaps*gap
    film = float(block["layer_thickness_mm"])*1e-3
    base_name = "copper electrode" if block["base_material"] == "copper" else "resistive-paint electrode"
    base_box = (x0, x0+width_x, y0, y0+width_y)
    geometry = [
        (base_box, base_name, 0.34, z0-film, z0),
        (base_box, base_name, 0.34, z1, z1+film),
    ]
    pattern = str(block.get("silver_pattern", "none")).lower()
    if pattern == "none":
        return geometry

    if pattern in {"suspended_end_contacts", "suspended_end_and_center_contacts"}:
        width = float(block.get("silver_width_mm", 5.0))*1e-3
        inset = float(block.get("frame_centerline_inset_mm", 0.0))*1e-3
        silver_thickness = float(block.get("silver_thickness_mm", 0.5))*1e-3
        air_gap = float(block.get("silver_air_gap_mm", 1.0))*1e-3
        pillar_width = float(block.get("silver_pillar_width_mm", width*1e3))*1e-3
        section = cfg.get("geometry_slice_2d", {}) or {}
        if "theta_deg" in section or "b_mm" in section:
            theta = np.deg2rad(float(section.get("theta_deg", 0.0)))
            rail_y_center = float(section.get("b_mm", 0.0))*1e-3/np.cos(theta)
        else:
            rail_y_center = float(section.get("coordinate_mm", -0.5*width_y*1e3))*1e-3
        rail_x0, rail_x1 = x0+inset, x0+width_x-inset
        rail_y0, rail_y1 = rail_y_center-0.5*width, rail_y_center+0.5*width
        fractions = (0.0, 1.0)
        if pattern == "suspended_end_and_center_contacts":
            fractions = (0.0, 0.5, 1.0)
        for paint_outer_z, direction in ((z0-film, -1.0), (z1+film, 1.0)):
            rail_inner_z = paint_outer_z + direction*air_gap
            rail_outer_z = rail_inner_z + direction*silver_thickness
            geometry.append(((rail_x0, rail_x1, rail_y0, rail_y1), "silver electrode", 0.96,
                             min(rail_inner_z, rail_outer_z), max(rail_inner_z, rail_outer_z)))
            pillar_lo, pillar_hi = sorted((paint_outer_z, rail_inner_z))
            for fraction in fractions:
                center_x = rail_x0 + fraction*(rail_x1-rail_x0)
                pillar_x0, pillar_x1 = center_x-0.5*pillar_width, center_x+0.5*pillar_width
                geometry.append(((pillar_x0, pillar_x1, rail_y0, rail_y1), "silver electrode", 0.96,
                                 pillar_lo, pillar_hi))
        return geometry

    width = float(block["silver_width_mm"])*1e-3
    inset = float(block.get("frame_centerline_inset_mm", block.get("frame_inset_mm")))*1e-3
    x_left, x_right = x0+inset, x0+width_x-inset
    y_low, y_high = y0+inset, y0+width_y-inset
    strips = [
        (x_left-0.5*width, x_left+0.5*width, y_low, y_high),
        (x_right-0.5*width, x_right+0.5*width, y_low, y_high),
        (x_left, x_right, y_low-0.5*width, y_low+0.5*width),
        (x_left, x_right, y_high-0.5*width, y_high+0.5*width),
    ]
    if pattern == "frame_cross":
        center_x, center_y = x0+0.5*width_x, y0+0.5*width_y
        inner = inset+0.5*width
        strips.extend((
            (x0+inner, x0+width_x-inner, center_y-0.5*width, center_y+0.5*width),
            (center_x-0.5*width, center_x+0.5*width, y0+inner, y0+width_y-inner),
        ))
    silver_thickness = float(block["silver_thickness_mm"])*1e-3
    for box in strips:
        geometry.append((box, "silver electrode", 0.96,
                         z0-film-silver_thickness, z0-film))
        geometry.append((box, "silver electrode", 0.96,
                         z1+film, z1+film+silver_thickness))
    return geometry


def _draw_silver_pattern_overlay(ax, spec, azimuth, elevation):
    """Draw the top silver ribbon footprint sharply over the 3D material slab."""
    block = spec.cfg.get("geometry3d", {}).get("electrode_model", {})
    pattern = str(block.get("silver_pattern", "none")).lower()
    if pattern == "none":
        return
    from matplotlib.collections import PolyCollection

    width_x = float(spec.cfg["geometry"]["domain_mm"])*1e-3
    width_y = detector_domain_y_mm(spec.cfg)*1e-3
    origin_x = float(spec.cfg.get("world", {}).get("detector_origin_x_mm", 0.0))*1e-3
    origin_y = -0.5*width_y
    half_width = 0.5*float(block["silver_width_mm"])*1e-3
    if pattern in {"suspended_end_contacts", "suspended_end_and_center_contacts"}:
        inset = float(block.get("frame_centerline_inset_mm", 0.0))*1e-3
        rail_x0, rail_x1 = origin_x+inset, origin_x+width_x-inset
        section = spec.cfg.get("geometry_slice_2d", {}) or {}
        if "theta_deg" in section or "b_mm" in section:
            theta = np.deg2rad(float(section.get("theta_deg", 0.0)))
            center_y = float(section.get("b_mm", 0.0))*1e-3/np.cos(theta)
        else:
            center_y = float(section.get("coordinate_mm", -0.5*width_y*1e3))*1e-3
        rectangles = [(rail_x0, rail_x1, center_y-half_width, center_y+half_width)]
        z = (
            float(spec.cfg.get("world", {}).get("detector_origin_z_mm", 0.0))*1e-3
            + (int(spec.cfg["geometry"]["n_gaps"])+1)
            * float(spec.cfg["geometry"]["glass_thickness_mm"])*1e-3
            + int(spec.cfg["geometry"]["n_gaps"])
            * float(spec.cfg["geometry"]["gap_mm"])*1e-3
            + float(block["layer_thickness_mm"])*1e-3
            + float(block["silver_air_gap_mm"])*1e-3
            + float(block["silver_thickness_mm"])*1e-3
        )
        polygons = []
        for x0, x1, y0, y1 in rectangles:
            vertices = np.asarray(((x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)))
            projected, _ = _project_3d(vertices, azimuth, elevation)
            polygons.append(projected)
        ax.add_collection(PolyCollection(
            polygons, facecolors="#f3f4f6", edgecolors="#374151",
            linewidths=0.8, alpha=0.98, zorder=20,
        ))
        return
    inset = float(block.get("frame_centerline_inset_mm", block.get("frame_inset_mm")))*1e-3
    x_left, x_right = origin_x+inset, origin_x+width_x-inset
    y_low, y_high = origin_y+inset, origin_y+width_y-inset
    rectangles = [
        (x_left-half_width, x_left+half_width, y_low, y_high),
        (x_right-half_width, x_right+half_width, y_low, y_high),
        (x_left, x_right, y_low-half_width, y_low+half_width),
        (x_left, x_right, y_high-half_width, y_high+half_width),
    ]
    if pattern == "frame_cross":
        center_x, center_y = origin_x+0.5*width_x, origin_y+0.5*width_y
        inner = inset+half_width
        rectangles.extend((
            (origin_x+inner, origin_x+width_x-inner,
             center_y-half_width, center_y+half_width),
            (center_x-half_width, center_x+half_width,
             origin_y+inner, origin_y+width_y-inner),
        ))
    z = (
        float(spec.cfg.get("world", {}).get("detector_origin_z_mm", 0.0))*1e-3
        + (int(spec.cfg["geometry"]["n_gaps"])+1)
        * float(spec.cfg["geometry"]["glass_thickness_mm"])*1e-3
        + int(spec.cfg["geometry"]["n_gaps"])
        * float(spec.cfg["geometry"]["gap_mm"])*1e-3
        + float(block["layer_thickness_mm"])*1e-3
        + float(block["silver_thickness_mm"])*1e-3
    )
    polygons = []
    for x0, x1, y0, y1 in rectangles:
        vertices = np.asarray(((x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)))
        projected, _ = _project_3d(vertices, azimuth, elevation)
        polygons.append(projected)
    ax.add_collection(PolyCollection(
        polygons, facecolors="#f3f4f6", edgecolors="#374151",
        linewidths=0.8, alpha=0.98, zorder=20,
    ))


def _material_colors(material_ids):
    cmap=plt.get_cmap("tab20",max(1,len(material_ids)))
    return {name:cmap(i) for i,name in enumerate(material_ids)}


def _render_projected_solids(ax, solids, azimuth, elevation, bounds, title):
    projected=[]
    for solid in solids:
        faces, color = solid[:2]
        opacity = float(solid[2]) if len(solid) > 2 else 0.22
        for face in faces:
            points,depth=_project_3d(face,azimuth,elevation)
            projected.append((float(np.mean(depth)),points,color,opacity))
    projected.sort(key=lambda item:item[0])
    for _,points,color,opacity in projected:
        rgba=(*color[:3],opacity)
        edge_alpha=max(0.66,opacity)
        ax.add_collection(PolyCollection([points],facecolors=[rgba],edgecolors=[(*color[:3],edge_alpha)],linewidths=0.34 if opacity > 0.8 else 0.24))
    projected_bounds,_=_project_3d(np.array([[xx,yy,zz] for xx in (bounds[0],bounds[1]) for yy in (bounds[2],bounds[3]) for zz in (bounds[4],bounds[5])]),azimuth,elevation)
    pad=0.03*max(np.ptp(projected_bounds[:,0]),np.ptp(projected_bounds[:,1]),1e-9)
    ax.set_xlim(projected_bounds[:,0].min()-pad,projected_bounds[:,0].max()+pad)
    ax.set_ylim(projected_bounds[:,1].min()-pad,projected_bounds[:,1].max()+pad)
    ax.set_aspect("equal"); ax.set_axis_off(); ax.set_title(title)


def _mesh_index_selection(axis, feature_coordinates, max_nodes=16):
    axis=np.asarray(axis)
    indices=set(np.linspace(0,len(axis)-1,min(max_nodes,len(axis)),dtype=int).tolist())
    for coord in feature_coordinates:
        if axis[0]<=coord<=axis[-1]: indices.add(int(np.argmin(np.abs(axis-coord))))
    indices=sorted(indices)
    if len(indices)>max_nodes:
        keep=set(np.linspace(0,len(indices)-1,max_nodes,dtype=int).tolist())
        indices=[indices[i] for i in keep]
    return axis[indices]


def _mesh_features(setup, spec, axis_name):
    features=[]
    for region in setup.world.regions:
        b=region.bounds
        if axis_name=="x": features.extend((b.x_min_m,b.x_max_m))
        elif axis_name=="z": features.extend((b.z_min_m,b.z_max_m))
    if axis_name=="y":
        for region in setup.world.regions:
            h=_region_y_halfwidth(region,spec.cfg,(
                float(spec.cfg["world3d"]["y_min_mm"])*1e-3,
                float(spec.cfg["world3d"]["y_max_mm"])*1e-3))
            center=_region_y_center(region,spec.cfg)
            features.extend((center-h,center+h))
    electrode=spec.cfg.get("geometry3d",{}).get("electrode_model",{})
    pattern=str(electrode.get("silver_pattern","none"))
    if axis_name in {"x","y"} and pattern != "none":
        length=(float(spec.cfg["geometry"]["domain_mm"])*1e-3
                if axis_name=="x" else detector_domain_y_mm(spec.cfg)*1e-3)
        origin=float(spec.cfg.get("world",{}).get("detector_origin_x_mm",0.0))*1e-3 if axis_name=="x" else -0.5*length
        inset=float(electrode.get("frame_centerline_inset_mm",electrode.get("frame_inset_mm")))*1e-3
        half_width=0.5*float(electrode["silver_width_mm"])*1e-3
        features.extend((origin+inset-half_width,origin+inset+half_width,
                         origin+length-inset-half_width,origin+length-inset+half_width))
        if pattern=="frame_cross":
            center=origin+0.5*length
            features.extend((center-half_width,center+half_width))
    return features


def _draw_mesh_3d(ax, axes, setup, spec, azimuth, elevation, title):
    x,y,z=axes
    xs=_mesh_index_selection(x,_mesh_features(setup,spec,"x"))
    ys=_mesh_index_selection(y,_mesh_features(setup,spec,"y"))
    zs=_mesh_index_selection(z,_mesh_features(setup,spec,"z"))
    lines=[]
    for yy in ys:
        for zz in zs: lines.append([(x[0],yy,zz),(x[-1],yy,zz)])
    for xx in xs:
        for zz in zs: lines.append([(xx,y[0],zz),(xx,y[-1],zz)])
    for xx in xs:
        for yy in ys: lines.append([(xx,yy,z[0]),(xx,yy,z[-1])])
    projected=[]
    for line in lines:
        points,_=_project_3d(line,azimuth,elevation)
        projected.append(points)
    from matplotlib.collections import LineCollection
    ax.add_collection(LineCollection(projected,colors="#526174",linewidths=0.32,alpha=0.5))
    b=setup.world.bounds
    bounds=(b.x_min_m,b.x_max_m,y[0],y[-1],b.z_min_m,b.z_max_m)
    corners=np.array([[xx,yy,zz] for xx in bounds[:2] for yy in bounds[2:4] for zz in bounds[4:6]])
    projected_bounds,_=_project_3d(corners,azimuth,elevation)
    pad=0.03*max(np.ptp(projected_bounds[:,0]),np.ptp(projected_bounds[:,1]),1e-9)
    ax.set_xlim(projected_bounds[:,0].min()-pad,projected_bounds[:,0].max()+pad)
    ax.set_ylim(projected_bounds[:,1].min()-pad,projected_bounds[:,1].max()+pad)
    ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title(f"{title}\n{len(x)-1} × {len(y)-1} × {len(z)-1} mesh cells")


def _plot_3d(spec, setup, axes, output):
    x,y,z=axes
    world=setup.world
    y_bounds=(float(spec.cfg["world3d"]["y_min_mm"])*1e-3,float(spec.cfg["world3d"]["y_max_mm"])*1e-3)
    disk_mode=spec.cfg.get("geometry3d",{}).get("spacer_geometry")=="disk"
    material_set={world.fill_material_id,*(r.material_id for r in world.regions)}
    if disk_mode: material_set.add(RUNTIME_SPACER_ID)
    electrode_cfg=spec.cfg.get("geometry3d",{}).get("electrode_model")
    if electrode_cfg:
        material_set.add("copper electrode" if electrode_cfg["base_material"]=="copper" else "resistive-paint electrode")
        if electrode_cfg.get("silver_pattern","none")!="none": material_set.add("silver electrode")
    material_ids=sorted(material_set)
    colors=_material_colors(material_ids)
    solids=[]
    electrode_solids=[]
    for region in world.regions:
        # In disk mode the configured spacers are cylinders normal to the plates;
        # omit the legacy 2D cross-section extrusion and draw their true 3D shape.
        if disk_mode and region.role=="spacer": continue
        faces=_solid_faces(region,spec.cfg,y_bounds)
        if faces: solids.append((faces,colors[region.material_id]))
    gap_bounds=setup.detector.metadata["gap_bounds_z_m"]
    x_origin=float(spec.cfg.get("world",{}).get("detector_origin_x_mm",0.0))*1e-3
    disk_material=RUNTIME_SPACER_ID if disk_mode else None
    if disk_mode and disk_material:
        disks=_disk_faces(spec.cfg,gap_bounds,y_bounds,x_origin)
        if disks: solids.append((disks,colors[disk_material]))
    electrode_color={
        "copper electrode": "#b87333",
        "resistive-paint electrode": "#218c83",
        "silver electrode": "#d5d9df",
    }
    for box, material_name, opacity, z_min, z_max in _electrode_solids(spec):
        bounds_box=(box[0],box[1],box[2],box[3],z_min,z_max)
        vertices,indices=_box_faces(bounds_box)
        faces=[[vertices[i] for i in face] for face in indices]
        colors[material_name]=(*to_rgb(electrode_color[material_name]),1.0)
        electrode_solids.append((faces,colors[material_name],opacity))
    wb=world.bounds
    bounds=(wb.x_min_m,wb.x_max_m,y_bounds[0],y_bounds[1],wb.z_min_m,wb.z_max_m)
    views=((0,0,"Side view x-z"),(90,0,"Side view y-z"),(-48,28,"Perspective view"))
    fig,axs=plt.subplots(2,3,figsize=(17,9),constrained_layout=True)
    for col,(az,el,label) in enumerate(views):
        _render_projected_solids(axs[0,col],solids,az,el,bounds,label)
        # Surface films are drawn last so the glass volume cannot obscure the
        # silver perimeter/cross in the transparent WORLD material rendering.
        _render_projected_solids(axs[0,col],electrode_solids,az,el,bounds,label)
        _draw_silver_pattern_overlay(axs[0,col],spec,az,el)
        _draw_mesh_3d(axs[1,col],axes,setup,spec,az,el,label)
    handles=[Patch(facecolor=colors[name],edgecolor="none",label=name) for name in material_ids]
    fig.legend(handles=handles,loc="lower center",bbox_to_anchor=(0.5,-0.015),ncol=min(6,len(handles)),fontsize=7,frameon=False)
    fig.suptitle(f"{spec.label} — full 3D WORLD geometry/materials and mesh",fontsize=13)
    fig.savefig(output,dpi=170,bbox_inches="tight")
    plt.close(fig)


def make_plot(spec, output):
    setup,cfg=_setup(spec)
    axes=_mesh(spec,setup,cfg)
    signature=_signature(spec,axes)
    if spec.dimension.upper()=="2D": _plot_2d(spec,setup,axes,output,cfg)
    else: _plot_3d(spec,setup,axes,output)
    return signature,axes


def plot_proposal_geometry_mesh(proposal_id, output_dir):
    """Render fixed-experiment WORLD geometry and mesh preflight views."""
    plan = build_proposal_plan(PROPOSALS, proposal_id)
    outdir = Path(output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    seen = {}
    rows = []
    for spec in plan.region.points:
        setup, cfg = _setup(spec)
        axes = _mesh(spec, setup, cfg)
        signature = _signature(spec, axes)
        if signature not in seen:
            filename = f"setup_{len(seen)+1:03d}_{spec.dimension.lower()}_{signature}.png"
            path = outdir / filename
            if spec.dimension.upper() == "2D":
                _plot_2d(spec, setup, axes, path, cfg)
            else:
                _plot_3d(spec, setup, axes, path)
            seen[signature] = filename
        rows.append({
            "proposal_id": proposal_id,
            "point_id": spec.point_id,
            "dimension": spec.dimension,
            "geometry_mesh_plot": seen[signature],
            "mesh_nodes_x": len(axes[0]),
            "mesh_nodes_y": "" if axes[1] is None else len(axes[1]),
            "mesh_nodes_z": len(axes[2]),
            "mesh_cells": " x ".join(str(len(axis)-1) for axis in axes if axis is not None),
        })
    with (outdir / "index.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    previews = "\n".join(
        f"## Setup {index:03d}\n\n![Geometry and mesh setup {index:03d}]({filename})\n"
        for index, filename in enumerate(seen.values(), start=1)
    )
    (outdir / "README.md").write_text(
        f"# Geometry and mesh preflight: `{proposal_id}`\n\n"
        f"Unique geometry/mesh setups: {len(seen)}. Fixed experiments: {len(rows)}. "
        "These plots are built from the proposal WORLD and mesh configuration; no simulation solver was assembled or run. "
        "See [`index.csv`](index.csv) for point-to-plot mapping and mesh node counts.\n\n"
        + previews,
        encoding="utf-8",
    )
    return [outdir / filename for filename in seen.values()]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposal", dest="proposal", help="Only plot this proposal; default is all proposals")
    parser.add_argument("--output",type=Path,help="Output directory for one proposal")
    args=parser.parse_args()
    catalog=load_proposal_catalog(PROPOSALS)
    proposals=catalog["proposals"]
    selected=[args.proposal] if args.proposal else list(proposals)
    unknown=set(selected)-set(proposals)
    if unknown: parser.error("unknown proposal(s): "+", ".join(sorted(unknown)))
    if args.output is not None and not args.proposal:
        parser.error("--output requires --proposal")
    total=0
    for proposal_id in selected:
        outdir = args.output or ROOT / "results" / proposal_id / "geometry_mesh"
        paths = plot_proposal_geometry_mesh(proposal_id, outdir)
        plan = build_proposal_plan(PROPOSALS, proposal_id)
        total += len(paths)
        print(f"{proposal_id}: {len(paths)} plot(s), {len(plan.region.points)} fixed experiment(s) -> {outdir}")
    print(f"Done: {total} unique geometry/mesh plot(s) across {len(selected)} proposal(s); no simulations run.")


if __name__=="__main__": main()
