"""An uploaded logo (DXF, SVG, PNG or JPG) as {sheet: [Polygon]}, centred on (0, 0), in mm.

SVG and images keep their colours, snapped to the sheet materials. A DXF has none: sheet "logo".
"""
import io
import math
import re
from functools import lru_cache

import ezdxf
import numpy as np
import shapely
from ezdxf import path as ezpath
from PIL import Image, ImageFilter
from scipy import ndimage
from shapely import affinity
from shapely.geometry import LineString, Polygon, box
from shapely.ops import linemerge, polygonize, unary_union
from svgelements import SVG, Path, Shape

from outline import fit, flatten

LOGO_W, LOGO_H = 39, 44
COLOURS = ("black", "white", "grey", "red", "orange", "yellow", "green", "blue", "purple")
# detail level: narrowest feature kept (mm), smallest area kept (share of the logo), and how far
# the lines and arcs may stray from the picture (mm)
DETAIL = {"low": (1.5, 0.03, 0.5), "medium": (1.0, 0.01, 0.3), "high": (0.6, 0.002, 0.15)}
PIXELS = 600  # longest side an image is traced at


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


def _dxf(dxf_text):
    try:
        rings = _outlines(dxf_text)
    except ValueError:
        raise
    except Exception as e:  # ezdxf fails in many ways on a malformed file
        raise ValueError("The logo is not a readable ASCII DXF file.") from e
    if len(rings) > MAX_OUTLINES:
        raise ValueError(f"The logo has more than {MAX_OUTLINES} outlines.")
    shape = _even_odd(face for ring in rings for face in polygonize([ring]))
    if shape.is_empty:
        raise ValueError("The logo has no closed outline.")
    parts = _fit({"logo": _polygons(shape)})
    if any(p.buffer(-0.25).is_empty for p in parts["logo"]):
        raise ValueError("The logo has details under 0.5 mm, too small to cut.")
    return parts


def _even_odd(faces):
    """An outline inside another one is a hole. An outline drawn twice counts once."""
    unique = {face.normalize().wkb: face for face in faces}
    shape = Polygon()
    for face in unique.values():
        shape = shape.symmetric_difference(face)
    return shape


def _polygons(shape):
    return [p for p in getattr(shape, "geoms", [shape]) if p.geom_type == "Polygon" and not p.is_empty]


def _fit(groups, flip=False):
    """Scale all groups together into the logo area, centred on (0, 0)."""
    x0, y0, x1, y1 = unary_union([p for v in groups.values() for p in v]).bounds
    k = min(LOGO_W / (x1 - x0), LOGO_H / (y1 - y0))
    matrix = [k, 0, 0, -k if flip else k, -k * (x0 + x1) / 2, (k if flip else -k) * (y0 + y1) / 2]
    return {c: [affinity.affine_transform(p, matrix) for p in v] for c, v in groups.items()}


def _hsv_names(rgb):
    """Index into COLOURS for each pixel of an (..., 3) array. Hue first, so shading does not matter."""
    rgb = rgb.astype(float) / 255
    high, low = rgb.max(-1), rgb.min(-1)
    spread = np.where(high > low, high - low, 1)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    hue = 60 * np.select([high == r, high == g], [(g - b) / spread % 6, (b - r) / spread + 2],
                         (r - g) / spread + 4)
    saturation = (high - low) / np.where(high > 0, high, 1)
    names = np.select([hue < 15, hue < 40, hue < 70, hue < 170, hue < 260, hue < 330],
                      [COLOURS.index(c) for c in ("red", "orange", "yellow", "green", "blue", "purple")],
                      COLOURS.index("red"))
    names = np.where(saturation < 0.25, np.where(high > 0.6, COLOURS.index("white"), COLOURS.index("grey")), names)
    return np.where(high < 0.25, COLOURS.index("black"), names).astype(np.uint8)


def _disk(radius):
    y, x = np.ogrid[-radius:radius + 1, -radius:radius + 1]
    return x * x + y * y <= radius * radius + radius


def _image(data, detail, remove_background):
    """Reduce a picture to a few flat colour areas, then trace them."""
    im = Image.open(io.BytesIO(data), formats=("PNG", "JPEG"))
    if im.width * im.height > 25_000_000:
        raise ValueError("The image is larger than 25 megapixels.")
    im = im.convert("RGBA")
    k = PIXELS / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    pixels = np.array(im)
    none = len(COLOURS)  # label for "no material here"
    labels = _hsv_names(pixels[..., :3])
    labels[pixels[..., 3] < 128] = none
    labels = np.array(Image.fromarray(labels).filter(ImageFilter.ModeFilter(5)))  # anti-alias fringes
    if remove_background:  # whatever colour reaches a corner
        for corner in ((0, 0), (0, -1), (-1, 0), (-1, -1)):
            if labels[corner] != none:
                areas, _ = ndimage.label(labels == labels[corner])
                labels[areas == areas[corner]] = none
    fg = labels != none
    if not fg.any():
        raise ValueError("Nothing is left of the image. Try without removing the background.")
    rows, cols = np.nonzero(fg)
    labels = labels[rows.min():rows.max() + 1, cols.min():cols.max() + 1]
    fg = labels != none
    mm = min(LOGO_W / fg.shape[1], LOGO_H / fg.shape[0])  # per pixel

    # keep the areas that are wide and large enough, then give the other pixels to their neighbour
    width, share, tolerance = DETAIL[detail]
    disk = _disk(max(1, round(width / 2 / mm)))
    pad = disk.shape[0]
    kept = np.zeros(fg.shape, bool)
    for colour in np.unique(labels[fg]):
        mask = ndimage.binary_opening(np.pad(labels == colour, pad, mode="edge"), disk)[pad:-pad, pad:-pad]
        areas, _ = ndimage.label(mask)
        sizes = np.bincount(areas.ravel())
        sizes[0] = 0
        kept |= (sizes >= share * fg.sum())[areas]
    if not kept.any():
        raise ValueError("The image has no area large enough to cut. Try more detail.")
    nearest = ndimage.distance_transform_edt(~kept, return_distances=False, return_indices=True)
    labels = np.where(fg, labels[tuple(nearest)], none)

    names, traced = [], []
    for colour in np.unique(labels[fg]):
        runs = []
        for y, row in enumerate(labels == colour):
            edges = np.flatnonzero(np.diff(np.concatenate(([0], row.view(np.int8), [0]))))
            runs += [box(x0, y, x1, y + 1) for x0, x1 in zip(edges[::2], edges[1::2])]
        for part in _polygons(unary_union(runs)):
            names.append(COLOURS[colour])
            traced.append(part)
    groups = {}
    for name, shape in _straighten(names, traced, tolerance / mm):
        groups.setdefault(name, []).extend(p for p in _polygons(shape) if not p.buffer(-0.25 / mm).is_empty)
    return _fit({c: v for c, v in groups.items() if v}, flip=True)


def _straighten(names, traced, tol):
    """Replace the pixel staircase by lines and arcs. An edge shared by two colours is fitted once."""
    lines = unary_union([shape.boundary for shape in traced])
    if lines.geom_type == "MultiLineString":
        lines = linemerge(lines)
    edges = [LineString(flatten(fit(shapely.segmentize(edge, 1).coords, tol)))
             for edge in getattr(lines, "geoms", [lines])]
    for face in polygonize(unary_union(edges)):
        overlap, name = max((face.intersection(shape).area, name) for name, shape in zip(names, traced))
        if overlap > face.area / 2:  # otherwise it is background
            yield name, face


def _svg(data):
    """Filled shapes of an SVG. What a later shape covers is cut away from the earlier ones."""
    if b"<!ENTITY" in data:
        raise ValueError("SVG files with entity definitions are not accepted.")
    if re.search(rb"<([\w-]+:)?use[\s/>]", data):  # nested clones expand exponentially while parsing
        raise ValueError("The SVG uses clones. Unlink them in your drawing program first.")
    shapes, budget = [], 20_000
    for element in SVG.parse(io.BytesIO(data)).elements():
        if not isinstance(element, Shape) or element.values.get("visibility") == "hidden":
            continue
        fill = element.fill
        if fill is None or fill.value is None or fill.alpha == 0:
            continue
        path = Path(element)
        path.reify()
        budget -= len(path)
        if budget < 0 or len(shapes) >= 500:
            raise ValueError("The SVG is too complex. Simplify it first.")
        faces = []
        for sub in path.as_subpaths():
            points = []
            for segment in Path(sub):
                steps = 1 if type(segment).__name__ in ("Move", "Line", "Close") else 16
                points += [segment.point(i / steps) for i in range(1, steps + 1)]
            if len(points) > 2:
                face = shapely.make_valid(Polygon([(p.x, p.y) for p in points]))
                faces += _polygons(face)
        if faces:
            name = COLOURS[int(_hsv_names(np.array([fill.red, fill.green, fill.blue])))]
            shapes.append((name, _even_odd(faces)))
    if not shapes:
        raise ValueError("The SVG has no filled shape. Outlines, text and gradients are not supported.")
    covered, visible = Polygon(), {}
    for name, shape in reversed(shapes):
        visible.setdefault(name, []).append(shape.difference(covered))
        covered = covered.union(shape)
    x0, y0, x1, y1 = covered.bounds
    mm = min(LOGO_W / (x1 - x0), LOGO_H / (y1 - y0))  # per SVG unit
    groups = {name: [p for p in _polygons(unary_union(v)) if not p.buffer(-0.25 / mm).is_empty]
              for name, v in visible.items()}
    groups = {c: v for c, v in groups.items() if v}
    if not groups:
        raise ValueError("Every shape in the SVG is under 0.5 mm, too small to cut.")
    return _fit(groups, flip=True)


@lru_cache(maxsize=4)  # the preview sends the same file again on every change
def load(data, detail="low", remove_background=True):
    """data is the file's bytes; the format is read from its content."""
    if detail not in DETAIL:
        raise ValueError("Unknown detail level.")
    try:
        if data.startswith((b"\x89PNG", b"\xff\xd8\xff")):
            return _image(data, detail, remove_background)
        if b"<svg" in data[:4000]:
            return _svg(data)
        return _dxf(data.decode("utf-8", "replace"))
    except ValueError:
        raise
    except Exception as e:  # the parsers fail in many ways on a damaged file
        raise ValueError("The logo file could not be read. Use DXF, SVG, PNG or JPG.") from e
