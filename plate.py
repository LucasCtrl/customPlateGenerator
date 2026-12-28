"""French car plate (520x110) as stackable parts, one list of polygons per colour.

Millimetres, origin bottom left, y up. Dimensions: arrete of 9 February 2009,
annex 1 bis (2020 version) and annex 6 bis (2015 version).
"""
import io
import math
import re

import ezdxf
from ezdxf import path as ezpath
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, polygonize, unary_union

WIDTH, HEIGHT, CORNER = 520, 110, 9
CHAR_H, CHAR_W, STROKE, GAP = 75, 39, 11, 9
DASH_W, DASH_H, DASH_SPACING = 15, 10, 177
BAND_W, BAND_INSET_X, BAND_INSET_Y, BAND_R = 45, 3, 5, 6
BORDER = 2
CLEARANCE = 5
LAYER_ACI = {"backplate": 8, "black": 7, "blue": 5, "yellow": 2, "white": 1, "logo": 3}


def _arc(cx, cy, rx, ry, a0, a1):
    n = max(1, round(abs(a1 - a0) / 5))  # 5 degree steps, so the extremes are sampled
    angles = (math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1))
    return [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in angles]


def _strokes(ch, w, h, s):
    """Centre lines of a character in a w x h box. Ends that leave the box get clipped flat."""
    t = s / 2
    l, r, b, top, c, m = t, w - t, t, h - t, w / 2, h / 2
    rx = (r - l) / 2
    o = -s  # past the left or bottom edge
    ow, oh = w + s, h + s
    u, v = h / 75, w / 39  # landmarks below are given for a 39 x 75 box
    # closed oval, starting at the middle of the left side
    oval = ([(l, m), (l, top - rx)] + _arc(c, top - rx, rx, rx, 180, 0)
            + _arc(c, b + rx, rx, rx, 0, -180) + [(l, m)])
    upper = (top - m) / 2  # half height of a top bowl
    lower = (m - b) / 2

    def bowl(y0, y1, x0=l, x1=r):
        ry = (y1 - y0) / 2
        rad = min(ry, rx)
        return ([(x0, y1), (x1 - rad, y1)] + _arc(x1 - rad, y1 - rad, rad, rad, 90, 0)
                + _arc(x1 - rad, y0 + rad, rad, rad, 0, -90) + [(x0, y0)])

    c_shape = ([(r, top - rx - 3)] + _arc(c, top - rx, rx, rx, 0, 180)
               + _arc(c, b + rx, rx, rx, 180, 360) + [(r, b + rx + 3)])
    glyphs = {
        "0": [oval],
        "O": [oval],
        "1": [[(w - t, o), (w - t, oh)], [(w - t, top), (0, h - 24 * u)]],
        "2": [_arc(c, top - rx, rx, rx, 180, -35) + [(l, b), (ow, b)]],
        "3": [_arc(c, m + upper, rx, upper, 160, -90) + [(c - 6 * v, m)],
              [(c - 6 * v, m)] + _arc(c, b + lower, rx, lower, 90, -160)],
        "4": [[(w - 13 * v, oh), (l, 22 * u), (ow, 22 * u)], [(w - 11 * v, 44 * u), (w - 11 * v, o)]],
        "5": [[(ow, top), (l, top), (l, b + 44 * u)] + _arc(c, b + 22 * u, rx, 22 * u, 90, -150)],
        "6": [_arc(c, b + 22 * u, rx, 22 * u, 180, -180),
              [(l, b + 22 * u), (l, top - rx)] + _arc(c, top - rx, rx, rx, 180, 30)],
        "7": [[(o, top), (r, top), (c - 5 * v, o)]],
        "8": [_arc(c, m + upper, rx - 1, upper, 270, -90), _arc(c, b + lower, rx, lower, 90, 450)],
        "9": [_arc(c, top - 22 * u, rx, 22 * u, 0, 360),
              [(r, top - 22 * u), (r, b + rx)] + _arc(c, b + rx, rx, rx, 0, -150)],
        "A": [[(l, o), (l, m), (c, h + 4), (r, m), (r, o)], [(l, 23), (r, 23)]],
        "B": [[(l, o), (l, oh)], bowl(m, top, 0, r - 1), bowl(b, m, 0, r)],
        "C": [c_shape],
        "D": [[(l, o), (l, oh)], bowl(b, top, 0)],
        "E": [[(ow, top), (l, top), (l, b), (ow, b)], [(l, m), (w - 4, m)]],
        "F": [[(ow, top), (l, top), (l, o)], [(l, m), (w - 4, m)]],
        "G": [c_shape[:-1] + [(r, m - 3), (c, m - 3)]],
        "H": [[(l, o), (l, oh)], [(r, o), (r, oh)], [(l, m), (r, m)]],
        "I": [[(c, o), (c, oh)]],
        "J": [[(r, oh), (r, b + rx)] + _arc(c, b + rx, rx, rx, 0, -180) + [(l, b + rx + 6)]],
        "K": [[(l, o), (l, oh)], [(l, 26), (w, oh)], [(14, 40), (w, o)]],
        "L": [[(l, oh), (l, b), (ow, b)]],
        "M": [[(l, o), (l, top), (c, 30), (r, top), (r, o)]],
        "N": [[(l, o), (l, top), (r, b), (r, oh)]],
        "P": [[(l, o), (l, oh)], bowl(m - 4, top, 0)],
        "Q": [oval, [(c, 24), (ow, o)]],
        "R": [[(l, o), (l, oh)], bowl(m - 4, top, 0), [(c, m - 4), (r, 14), (r, o)]],
        "S": [_arc(c, m + upper, rx, upper, 20, 270) + _arc(c, b + lower, rx, lower, 90, -160)],
        "T": [[(o, top), (ow, top)], [(c, top), (c, o)]],
        "U": [[(l, oh), (l, b + rx)] + _arc(c, b + rx, rx, rx, 180, 360) + [(r, oh)]],
        "V": [[(l - 1, oh), (c, b), (r + 1, oh)]],
        "W": [[(l - 1, oh), (l + 4, b), (c, 50), (r - 4, b), (r + 1, oh)]],
        "X": [[(o / 2, oh), (w + s / 2, o)], [(o / 2, o), (w + s / 2, oh)]],
        "Y": [[(l - 1, oh), (c, m - 2), (r + 1, oh)], [(c, m), (c, o)]],
        "Z": [[(o, top), (r, top), (l, b), (ow, b)]],
    }
    return glyphs[ch]


def _glyph(ch, x, y, w, h, s):
    """Drawn with the 11 mm stroke, then scaled uniformly to stroke s."""
    k = s / STROKE
    w, h, s = w / k, h / k, STROKE
    lines = [LineString(p).buffer(s / 2, cap_style="flat", join_style="mitre", mitre_limit=2)
             for p in _strokes(ch, w, h, s)]
    shape = unary_union(lines).intersection(box(0, 0, w, h)).simplify(0.01)
    # strokes that only just touch leave microscopic holes
    shape = Polygon(shape.exterior, [r for r in shape.interiors if Polygon(r).area > 1])
    return affinity.translate(affinity.scale(shape, k, k, origin=(0, 0)), x, y)


def _width(ch):
    return {"1": 25, "M": 43, "W": 43, "I": STROKE}.get(ch, CHAR_W)


def _group_width(group):
    return sum(map(_width, group)) + GAP * (len(group) - 1)


def _rounded(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=16)


def _registration(reg):
    groups = re.split(r"[- ]", reg.strip().upper())
    if len(groups) != 3 or not all(re.fullmatch(r"[A-Z0-9]+", g) for g in groups):
        raise ValueError("Use three groups of letters and digits, such as AB-123-CD.")
    left, mid, right = groups
    centre, y = WIDTH / 2, (HEIGHT - CHAR_H) / 2
    dashes = (centre - DASH_SPACING / 2, centre + DASH_SPACING / 2)
    room = DASH_SPACING - DASH_W
    mid_w = _group_width(mid)
    margin = min((room - mid_w) / 2, 14.5)
    starts = [dashes[0] - DASH_W / 2 - margin - _group_width(left),
              centre - mid_w / 2,
              dashes[1] + DASH_W / 2 + margin]
    band_edge = BAND_INSET_X + BAND_W + CLEARANCE
    if (margin < CLEARANCE or starts[0] < band_edge
            or starts[2] + _group_width(right) > WIDTH - band_edge):
        raise ValueError("Too wide for a 520 mm plate. Shorten a group.")
    parts = []
    for group, x in zip(groups, starts):
        for ch in group:
            parts.append(_glyph(ch, x, y, _width(ch), CHAR_H, STROKE))
            x += _width(ch) + GAP
    parts += [box(d - DASH_W / 2, (HEIGHT - DASH_H) / 2, d + DASH_W / 2, (HEIGHT + DASH_H) / 2)
              for d in dashes]
    return parts


def _star(cx, cy, r=2.5):
    pts = []
    for i in range(10):
        a = math.radians(90 + i * 36)
        d = r if i % 2 == 0 else r * 0.382
        pts.append((cx + d * math.cos(a), cy + d * math.sin(a)))
    return Polygon(pts)


def _letter_f(cx, top):
    """The F of annex 6 bis: 12 wide, 20 high, 4 mm stroke."""
    x, y = cx - 6, top - 20
    return Polygon([(x, y), (x, y + 20), (x + 12, y + 20), (x + 12, y + 16), (x + 4, y + 16),
                    (x + 4, y + 12), (x + 10, y + 12), (x + 10, y + 8), (x + 4, y + 8), (x + 4, y)])


def _department(dept, cx):
    dept = dept.strip().upper()
    if not re.fullmatch(r"\d{2}|2[AB]|9[78]\d", dept, re.ASCII):
        raise ValueError("Department is two digits, 2A, 2B, or an overseas code such as 971.")
    w, gap, stroke = (15, 5, 5) if len(dept) == 2 else (11, 3, 4)
    x = cx - (w * len(dept) + gap * (len(dept) - 1)) / 2
    return [_glyph(ch, x + i * (w + gap), 14, w, 32, stroke) for i, ch in enumerate(dept)]


MAX_ENTITIES, MAX_OUTLINES = 2000, 500


def _paths(entities, depth=0, count=None):
    """Every outline in the drawing, blocks expanded, with a cap on the work."""
    count = count if count is not None else [0]
    for e in entities:
        count[0] += 1
        if count[0] > MAX_ENTITIES or depth > 5:
            raise ValueError("The logo is too complex. Simplify it or explode its blocks.")
        if e.dxftype() == "INSERT":
            yield from _paths(e.virtual_entities(), depth + 1, count)
            continue
        try:
            yield ezpath.make_path(e)
        except TypeError:  # text, dimensions and other non-outlines
            continue


def _outlines(dxf_text):
    """Closed rings of an uploaded DXF. Segment ends that nearly meet are joined."""
    doc = ezdxf.read(io.StringIO(dxf_text.replace("\r\n", "\n")))
    paths = [p for p in _paths(doc.modelspace()) if len(p)]
    if not paths:
        return []
    size = max(ezpath.bbox(paths, fast=True).size)
    tol = size * 1e-4
    ends = {}

    def snap(point):
        i, j = int(point[0] // tol), int(point[1] // tol)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                near = ends.get((i + di, j + dj))
                if near and math.dist(near, point) <= tol:
                    return near
        ends[i, j] = point
        return point

    rings, open_ends = [], []
    for p in paths:
        # tolerance follows the drawing size, so a huge drawing costs no more than a small one
        pts = [(v.x, v.y) for v in p.flattening(size / 2000)]
        pts[0], pts[-1] = snap(pts[0]), snap(pts[-1])
        (rings if pts[0] == pts[-1] else open_ends).append(LineString(pts))
    if open_ends:
        merged = linemerge(open_ends) if len(open_ends) > 1 else open_ends[0]
        for line in getattr(merged, "geoms", [merged]):
            if not line.is_closed:
                raise ValueError("The logo has an open or branching path. Close every outline.")
            rings.append(line)
    return rings


def _logo(dxf_text, cx, cy):
    """An uploaded DXF, fitted into the 39 x 44 logo area."""
    try:
        rings = _outlines(dxf_text)
    except ValueError:
        raise
    except Exception as e:  # ezdxf fails in many ways on a malformed file
        raise ValueError("The logo is not a readable ASCII DXF file.") from e
    if len(rings) > MAX_OUTLINES:
        raise ValueError(f"The logo has more than {MAX_OUTLINES} outlines.")
    faces = {}
    for ring in rings:
        for face in polygonize([ring]):
            faces[face.normalize().wkb] = face  # an outline drawn twice counts once
    shape = None
    for face in faces.values():  # even-odd fill: an outline inside another one is a hole
        shape = face if shape is None else shape.symmetric_difference(face)
    if shape is None or shape.is_empty:
        raise ValueError("The logo has no closed outline.")
    x0, y0, x1, y1 = shape.bounds
    k = min(39 / (x1 - x0), 44 / (y1 - y0))
    shape = affinity.scale(shape, k, k, origin=(x0, y0))
    shape = affinity.translate(shape, cx - (x0 + (x1 - x0) * k / 2), cy - (y0 + (y1 - y0) * k / 2))
    parts = list(getattr(shape, "geoms", [shape]))
    if any(p.buffer(-0.25).is_empty for p in parts):
        raise ValueError("The logo has details under 0.5 mm, too small to cut.")
    return parts


def build(reg, dept, *, border=True, kerf=0.0, logo=None):
    """Return {colour: [Polygon]}. Raises ValueError with a message fit for the user."""
    if not 0 <= kerf <= 0.5:
        raise ValueError("Kerf must be between 0 and 0.5 mm.")
    plate = _rounded(0, 0, WIDTH, HEIGHT, CORNER)
    bands = [_rounded(x, BAND_INSET_Y, x + BAND_W, HEIGHT - BAND_INSET_Y, BAND_R)
             for x in (BAND_INSET_X, WIDTH - BAND_INSET_X - BAND_W)]
    eu_x, dept_x = (b.centroid.x for b in bands)
    mid = HEIGHT / 2
    black = _registration(reg)
    if border:
        black.append(plate.difference(plate.buffer(-BORDER)))
    layers = {
        "backplate": [plate],
        "black": black,
        "blue": bands,
        "yellow": [_star(eu_x + 15 * math.cos(math.radians(a)),
                         mid + 20 + 15 * math.sin(math.radians(a))) for a in range(0, 360, 30)],
        "white": [_letter_f(eu_x, mid - 12), *_department(dept, dept_x)],
    }
    if logo:
        layers["logo"] = _logo(logo, dept_x, 80)
    if kerf:
        layers = {k: [p.buffer(kerf / 2, join_style="mitre") for p in v] for k, v in layers.items()}
    return layers


def _rings(polygon):
    for ring in (polygon.exterior, *polygon.interiors):
        yield list(ring.coords)[:-1]


def to_dxf(parts, colour):
    doc = ezdxf.new("R2010", units=ezdxf.units.MM)
    doc.layers.add(colour, color=LAYER_ACI[colour])
    msp = doc.modelspace()
    for part in parts:
        for ring in _rings(part):
            msp.add_lwpolyline(ring, close=True, dxfattribs={"layer": colour})
    out = io.StringIO()
    doc.write(out)
    return out.getvalue()


def to_svg(layers, fills):
    """Preview of the glued stack, bottom layer first."""
    body = []
    for colour, parts in layers.items():
        d = "".join("M" + " L".join(f"{x:.2f},{HEIGHT - y:.2f}" for x, y in ring) + "Z"
                    for part in parts for ring in _rings(part))
        body.append(f'<path data-layer="{colour}" fill="{fills[colour]}" fill-rule="evenodd" d="{d}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 {WIDTH + 2} {HEIGHT + 2}" '
            f'role="img" aria-label="Plate preview">{"".join(body)}</svg>')
