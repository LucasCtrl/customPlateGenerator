"""Turn a dense outline into a few straight lines and circular arcs.

A segment list is [(x, y, bulge)], ending on its last point (the first again if closed): the DXF
LWPOLYLINE convention, bulge = tan(sweep / 4) of the
arc from this vertex to the next one, 0 for a straight line.
"""
import math

import numpy as np
from shapely.geometry import LineString


def _arc(points, tol):
    """Bulge of one arc from points[0] to points[-1] that stays within tol of them all, or None."""
    a, b, c = points[0], points[len(points) // 2], points[-1]
    ab, ac = b - a, c - a
    cross = ab[0] * ac[1] - ab[1] * ac[0]
    if abs(cross) < 1e-9:
        return None
    centre = a + np.array([ac[1] * (ab @ ab) - ab[1] * (ac @ ac),
                           ab[0] * (ac @ ac) - ac[0] * (ab @ ab)]) / (2 * cross)
    radius = math.dist(centre, a)
    spokes = points - centre
    between = (points[1:] + points[:-1]) / 2 - centre  # a chord can stray even if its ends do not
    if max(np.abs(np.hypot(*v.T) - radius).max() for v in (spokes, between)) > tol:
        return None
    turns = np.diff(np.unwrap(np.arctan2(spokes[:, 1], spokes[:, 0])))
    sweep = turns.sum()
    if np.abs(turns).sum() - abs(sweep) > 0.01 or abs(sweep) > math.radians(200):
        return None
    return math.tan(sweep / 4)


def fit(points, tol):
    """Segments for an open or closed chain of dense points. A closed chain repeats its first point."""
    points = np.asarray(points, float)
    closed = len(points) > 3 and np.array_equal(points[0], points[-1])
    if closed:  # start on the point farthest from the middle, which is a corner if there is one
        ring = points[:-1]
        start = int(np.argmax(np.hypot(*(ring - ring.mean(0)).T)))
        ring = np.roll(ring, -start, axis=0)
        far = int(np.argmax(np.hypot(*(ring - ring[0]).T)))
        ring = np.vstack([ring, ring[:1]])
        return fit(ring[:far + 1], tol)[:-1] + fit(ring[far:], tol)
    # Douglas-Peucker finds the corners, then neighbouring lines that lie on a circle become arcs
    kept = LineString(points).simplify(tol, preserve_topology=False).coords
    corners, i = [], 0
    for x, y in kept:
        while points[i][0] != x or points[i][1] != y:
            i += 1
        corners.append(i)
    out, i = [], 0
    while i < len(corners) - 1:
        end, bulge = i + 1, 0.0
        for j in range(i + 2, len(corners)):
            found = _arc(points[corners[i]:corners[j] + 1], tol)
            if found is None:
                break
            end, bulge = j, found
        out.append((*points[corners[i]], bulge))
        i = end
    out.append((*points[-1], 0.0))
    return out


def flatten(segments):
    """Points along a segment list (open: the last vertex ends it)."""
    out = []
    for (x0, y0, bulge), (x1, y1, _) in zip(segments, segments[1:]):
        out.append((x0, y0))
        if not bulge:
            continue
        sweep = 4 * math.atan(bulge)
        # centre: from the middle of the chord, along its normal
        offset = (1 - bulge * bulge) / (4 * bulge)
        cx, cy = (x0 + x1) / 2 - (y1 - y0) * offset, (y0 + y1) / 2 + (x1 - x0) * offset
        a0, radius = math.atan2(y0 - cy, x0 - cx), math.hypot(x0 - cx, y0 - cy)
        steps = max(2, math.ceil(abs(sweep) / math.radians(3)))
        out += [(cx + radius * math.cos(a0 + sweep * k / steps), cy + radius * math.sin(a0 + sweep * k / steps))
                for k in range(1, steps)]
    out.append(segments[-1][:2])
    return out
