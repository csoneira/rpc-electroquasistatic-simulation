"""Projected gas-area quadrature on Cartesian nodal dual patches.

The obstruction is the union of vertical-trajectory shadows, not the
cell-centred material raster. Lengths are SI. Partial patches still use the
nodal effective field; this is geometric quadrature, not avalanche tracking.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.integrate import quad


def clipped_dual_edges(nodes, lower, upper):
    nodes = np.asarray(nodes, dtype=float)
    edges = np.r_[nodes[0], (nodes[:-1] + nodes[1:]) / 2, nodes[-1]]
    return np.clip(edges, lower, upper)


def _union_length(intervals):
    if not intervals:
        return 0.0
    intervals.sort()
    lo, hi = intervals[0]
    length = 0.0
    for a, b in intervals[1:]:
        if a > hi:
            length += hi - lo
            lo, hi = a, b
        else:
            hi = max(hi, b)
    return length + hi - lo


def _blocked_fraction(x0, x1, y0, y1, rectangles, disks):
    dx, dy = x1 - x0, y1 - y0
    # Filter by bounding-box overlap. Most detector patches are unobstructed.
    rectangles = [r for r in rectangles
                  if r[0] < x1 and r[1] > x0 and r[2] < y1 and r[3] > y0]
    disks = [d for d in disks
             if d[0] - d[2] < x1 and d[0] + d[2] > x0
             and d[1] - d[2] < y1 and d[1] + d[2] > y0]
    if not rectangles and not disks:
        return 0.0
    if any(a <= x0 and b >= x1 and c <= y0 and d >= y1
           for a, b, c, d in rectangles):
        return 1.0
    if any(max((x-cx)**2 + (y-cy)**2 for x in (x0, x1) for y in (y0, y1)) <= r*r
           for cx, cy, r in disks):
        return 1.0
    breaks = {x0, x1}
    y_edges = {y0, y1}
    for a, b, c, d in rectangles:
        breaks.update((a, b))
        y_edges.update((c, d))
    for cx, cy, r in disks:
        breaks.update((cx-r, cx+r))
        for y in y_edges:
            if abs(y-cy) < r:
                offset = math.sqrt(max(0.0, r*r - (y-cy)**2))
                breaks.update((cx-offset, cx+offset))
    # Circle/circle crossings change the ordering of union-interval endpoints.
    for i, (cx, cy, r) in enumerate(disks):
        for ex, ey, s in disks[i+1:]:
            vx, vy = ex-cx, ey-cy
            distance = math.hypot(vx, vy)
            if abs(r-s) < distance < r+s:
                a = (r*r - s*s + distance*distance) / (2*distance)
                h = math.sqrt(max(0.0, r*r-a*a))
                breaks.update((cx + a*vx/distance - h*vy/distance,
                               cx + a*vx/distance + h*vy/distance))
    points = sorted((x-x0)/dx for x in breaks if x0 < x < x1)
    def section(t):
        x = x0 + t*dx
        intervals = [(max(c, y0), min(d, y1)) for a, b, c, d in rectangles
                     if a < x < b]
        for cx, cy, r in disks:
            if abs(x-cx) < r:
                h = math.sqrt(max(0.0, r*r-(x-cx)**2))
                intervals.append((max(cy-h, y0), min(cy+h, y1)))
        return _union_length([(a, b) for a, b in intervals if b > a]) / dy
    # Integrate a dimensionless fraction so small physical patches do not
    # accidentally fall below an absolute quadrature tolerance in square metres.
    fraction, _ = quad(section, 0.0, 1.0, points=points,
                       epsabs=1e-10, epsrel=1e-10, limit=max(100, 4*len(points)))
    return min(1.0, max(0.0, fraction))


def active_patch_areas(x_edges, y_edges, rectangles=(), disks=()):
    """Return areas of detector patches minus the union of spacer shadows."""
    x_edges, y_edges = np.asarray(x_edges), np.asarray(y_edges)
    out = np.zeros((len(y_edges)-1, len(x_edges)-1))
    for j, (y0, y1) in enumerate(zip(y_edges[:-1], y_edges[1:])):
        if y1 <= y0:
            continue
        for i, (x0, x1) in enumerate(zip(x_edges[:-1], x_edges[1:])):
            if x1 <= x0:
                continue
            fraction = _blocked_fraction(x0, x1, y0, y1, rectangles, disks)
            out[j, i] = (x1-x0)*(y1-y0)*(1.0-fraction)
    return out


def active_patch_lengths(edges, intervals):
    """Integrate the complement of the union of projected obstructions."""
    edges = np.asarray(edges, dtype=float)
    lengths = np.diff(edges)
    if np.any(~np.isfinite(edges)) or np.any(lengths < 0):
        raise ValueError("clipped dual edges must be finite and nondecreasing")
    for i, (lo, hi) in enumerate(zip(edges[:-1], edges[1:])):
        covered = [(max(a, lo), min(b, hi)) for a, b in intervals
                   if a < hi and b > lo and hi > lo and b > a]
        lengths[i] = max(0.0, lengths[i] - _union_length(covered))
    return lengths


def projected_x_interval(region):
    """Return the x shadow of a clipped spacer/side-closure region."""
    bounds = region.bounds
    lo, hi = bounds.x_min_m, bounds.x_max_m
    if region.geometry.get("type") == "circle":
        cx = float(region.geometry["center_x_m"])
        cz = float(region.geometry["center_z_m"])
        radius = float(region.geometry["radius_m"])
        offset = max(bounds.z_min_m-cz, cz-bounds.z_max_m, 0.0)
        half = math.sqrt(max(0.0, radius*radius-offset*offset))
        lo, hi = max(lo, cx-half), min(hi, cx+half)
    return lo, hi
