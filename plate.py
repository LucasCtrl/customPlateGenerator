"""French-style car plate, one list of polygons per colour.

One line: 520 to 650 long, 110 high. Two lines: 300 to 650 long, 200 high. A border adds 10 to the height.

Two physical layers: the backplate, and on it everything else. Stars, "F", department and logo
sit in cutouts of the blue bands.

Millimetres, origin bottom left, y up. Dimensions: arrete of 9 February 2009,
annex 1 bis (2020 version) and annex 6 bis (2015 version).

Lettering: the UK registration font (uk_glyphs.json), traced from Schedule 4 of SI 2001/561.
Crown copyright, Open Government Licence v3.0.
"""
import io
import json
import math
import re
from pathlib import Path

import ezdxf
import shapely
from shapely import affinity
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from logo import load as load_logo
from outline import fit

MIN_WIDTH, MIN_WIDTH_2, MAX_WIDTH, CORNER = 520, 300, 650, 9  # _2: two lines
LINE_PITCH = 95  # centre to centre of two lines
CHAR_H, CHAR_W, STROKE, GAP, SPACE = 75, 39, 11, 9, 30
GLYPHS = json.loads((Path(__file__).parent / "uk_glyphs.json").read_text())
DASH_W, DASH_H, DASH_SPACING = 15, 10, 177
BAND_W, BAND_H, BAND_R = 46, 98, 6
BORDER, PADDING = 11, 6  # edge to band: BORDER with a border, PADDING without
DEPT_W = 39
CLEARANCE = 5
DXF_TOLERANCE = 0.02  # mm the DXF lines and arcs may differ from the modelled outline
LAYER_ACI = {"backplate": 8, "black": 7, "blue": 5, "yellow": 2, "white": 1, "logo": 3,
             "grey": 9, "red": 1, "orange": 30, "green": 3, "purple": 6}


def _glyph(ch, x, y, w, h):
    """One character of the UK font, stretched into a w x h box."""
    shape = Polygon()
    for ring in GLYPHS[{"0": "O", "I": "1"}.get(ch, ch)]:  # even-odd fill makes the holes
        shape = shape.symmetric_difference(Polygon([(x + u * w, y + v * h) for u, v in ring]))
    return shape.simplify(0.004)


def _rounded(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=16)


def _width(item):
    return DASH_W if item == "-" else STROKE if item in "1I" else CHAR_W


STANDARD = r"([A-Z]{2})[- ]([0-9]{3})[- ]([A-Z]{2})"  # AB-123-CD


def _clean(line):
    text = " ".join(line.upper().split())
    if len(text) > 40 or not re.fullmatch(r"[A-Z0-9 -]*[A-Z0-9][A-Z0-9 -]*", text):
        raise ValueError("Use up to 40 letters (without accents), digits, spaces and dashes.")
    return text


def _place(text):
    """[(character, x)] from x = 0, and the total width."""
    placed, x = [], 0
    for i, word in enumerate(text.split(" ")):
        x += SPACE - GAP if i else 0
        for ch in word:
            placed.append((ch, x))
            x += _width(ch) + GAP
    return placed, x - GAP


def _draw(placed, cy):
    return [box(x, cy - DASH_H / 2, x + DASH_W, cy + DASH_H / 2) if ch == "-"
            else _glyph(ch, x, cy - CHAR_H / 2, _width(ch), CHAR_H) for ch, x in placed]


def _fit(texts, sides, minimum):
    """Centre each text between its (left, right) margins, on a plate wide enough for all."""
    laid = [_place(t) for t in texts]
    width = max(minimum, *(math.ceil(content + l + r) for (_, content), (l, r) in zip(laid, sides)))
    if width > MAX_WIDTH:
        raise ValueError(f"Too long: this needs a {width} mm plate and the maximum is {MAX_WIDTH} mm.")
    return [[(ch, x + l + (width - l - r - content) / 2) for ch, x in placed]
            for (placed, content), (l, r) in zip(laid, sides)], width


def _one_line(text, cy, sides):
    """Parts of the lettering, and the plate width they need."""
    standard = re.fullmatch(STANDARD, text)
    if not standard:  # any other text is centred, and the plate grows if it has to
        (placed,), width = _fit([text], [sides], MIN_WIDTH)
        return _draw(placed, cy), width
    # dashes and groups where the decree puts them
    left, mid, right = standard.groups()
    centre = MIN_WIDTH / 2
    dashes = (centre - DASH_SPACING / 2, centre + DASH_SPACING / 2)
    margin = min((DASH_SPACING - DASH_W - _group_width(mid)) / 2, 14.5)
    starts = [dashes[0] - DASH_W / 2 - margin - _group_width(left),
              centre - _group_width(mid) / 2,
              dashes[1] + DASH_W / 2 + margin]
    placed = []
    for group, x in zip(standard.groups(), starts):
        for ch in group:
            placed.append((ch, x))
            x += _width(ch) + GAP
    placed += [("-", d - DASH_W / 2) for d in dashes]
    return _draw(placed, cy), MIN_WIDTH


def _two_lines(first, second, cy, top_sides, bottom_sides):
    standard = None if second else re.fullmatch(STANDARD, first)
    if standard:  # annex 3: "AB -" above "123-CD", the upper dash 70 mm from the right edge
        left, mid, right = standard.groups()
        (top, bottom), width = _fit([left, f"{mid}-{right}"], [top_sides, bottom_sides], MIN_WIDTH_2)
        top.append(("-", width - 70 - DASH_W / 2))
    else:
        if not second:
            gaps = [i for i, ch in enumerate(first) if ch == " "]
            if not gaps:
                raise ValueError("Type the text for the second line.")
            cut = min(gaps, key=lambda i: abs(i - len(first) / 2))
            first, second = first[:cut], first[cut + 1:]
        (top, bottom), width = _fit([first, second], [top_sides, bottom_sides], MIN_WIDTH_2)
    return _draw(top, cy) + _draw(bottom, cy - LINE_PITCH), width


def _group_width(group):
    return sum(map(_width, group)) + GAP * (len(group) - 1)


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


def _department(dept, cx, y):
    dept = dept.strip().upper()
    if not re.fullmatch(r"\d{2}|2[AB]|9[78]\d", dept, re.ASCII):
        raise ValueError("Department is two digits, 2A, 2B, or an overseas code such as 971.")
    w, gap = (15, 5) if len(dept) == 2 else (11, 3)
    widths = [w * STROKE / CHAR_W if ch == "1" else w for ch in dept]
    x = cx - (sum(widths) + gap * (len(dept) - 1)) / 2
    parts = []
    for ch, width in zip(dept, widths):
        parts.append(_glyph(ch, x, y, width, 32))
        x += width + gap
    return parts


def build(reg, dept, *, two_lines=False, line2="", left=True, right=True,
          border=True, kerf=0.0,
          logo=None, detail="low", remove_background=True):
    """Return {colour: [Polygon]}. Raises ValueError with a message fit for the user.

    left and right are the blue bands with their markings. line2 is only read with two_lines.
    logo is a DXF, SVG, PNG or JPG file as bytes (or text); detail and remove_background apply to images.
    """
    if not 0 <= kerf <= 0.5:
        raise ValueError("Kerf must be between 0 and 0.5 mm.")
    padding = BORDER if border else PADDING
    height = BAND_H + 2 * padding + (LINE_PITCH - 5 if two_lines else 0)
    top = height - padding
    mid = top - BAND_H / 2  # middle of the bands, and of the first line
    # room to leave on each side of the lettering
    sides = tuple(padding + CLEARANCE + (BAND_W if band else 0) for band in (left, right))
    first = _clean(reg)
    if two_lines:
        second = _clean(line2) if line2.strip() else ""
        black, width = _two_lines(first, second, mid, sides, (padding + CLEARANCE,) * 2)
    else:
        black, width = _one_line(first, mid, sides)
    plate = _rounded(0, 0, width, height, CORNER)
    if border:
        black.append(plate.difference(_rounded(padding, padding, width - padding, top, BAND_R)))
    # Rounded box drawn past the band, then cut back, so only the wanted corners stay round:
    # both outer ones on one line, the top one only on two lines.
    below = BAND_R if two_lines else 0
    band = _rounded(padding, top - BAND_H - below, padding + BAND_W + BAND_R, top, BAND_R).intersection(
        box(padding, top - BAND_H, padding + BAND_W, top))
    eu_x, dept_x = padding + BAND_W / 2, width - padding - BAND_W / 2
    bands, inlays = [], {"yellow": [], "white": []}
    if left:
        bands.append(band)
        inlays["yellow"] = [_star(eu_x + 15 * math.cos(math.radians(a)),
                                  mid + 20 + 15 * math.sin(math.radians(a))) for a in range(0, 360, 30)]
        inlays["white"].append(_letter_f(eu_x, mid - 12))
    if right:
        bands.append(affinity.scale(band, xfact=-1, origin=(width / 2, mid)))
        inlays["white"] += _department(dept, dept_x, mid - 41)
        if logo:
            data = logo.encode() if isinstance(logo, str) else logo
            for colour, parts in load_logo(data, detail, remove_background).items():
                inlays[colour] = inlays.get(colour, []) + [affinity.translate(p, dept_x, mid + 25) for p in parts]
    # the tiny grow and shrink closes hairline gaps between touching logo colours
    cutouts = unary_union([p for parts in inlays.values() for p in parts]).buffer(0.01).buffer(-0.01).simplify(0.002)
    blue = [part for b in bands for part in getattr(b.difference(cutouts), "geoms", [b.difference(cutouts)])]
    layers = {"backplate": [plate], "black": black, "blue": blue}
    for colour, parts in inlays.items():  # a logo colour shares the sheet of the same colour
        layers[colour] = layers.get(colour, []) + parts
    layers = {k: v for k, v in layers.items() if v}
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
            closed = shapely.segmentize(LineString([*ring, ring[0]]), 0.5).coords
            msp.add_lwpolyline(fit(closed, DXF_TOLERANCE)[:-1], format="xyb", close=True,
                               dxfattribs={"layer": colour})
    out = io.StringIO()
    doc.write(out)
    return out.getvalue()


def to_svg(layers, fills):
    """Preview of the glued stack, bottom layer first."""
    width = round(layers["backplate"][0].bounds[2] + layers["backplate"][0].bounds[0])  # kerf cancels out
    height = round(layers["backplate"][0].bounds[3] + layers["backplate"][0].bounds[1])
    body = []
    for colour, parts in layers.items():
        d = "".join("M" + " L".join(f"{x:.2f},{height - y:.2f}" for x, y in ring) + "Z"
                    for part in parts for ring in _rings(part))
        body.append(f'<path data-layer="{colour}" fill="{fills[colour]}" fill-rule="evenodd" d="{d}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 {width + 2} {height + 2}" '
            f'role="img" aria-label="Plate preview">{"".join(body)}</svg>')
