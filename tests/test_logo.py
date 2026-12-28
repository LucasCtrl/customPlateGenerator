import io
import math

import ezdxf
import pytest
from ezdxf import bbox as ezbbox
from ezdxf import path as ezpath
from PIL import Image, ImageDraw
from shapely.geometry import LineString

from plate import build, to_dxf


def image(fmt="PNG", background=(0, 0, 0)):
    """A crest like the user's example: red field, white diagonal band, small yellow details."""
    im = Image.new("RGB", (400, 440), background)
    field = Image.new("RGB", (400, 440), (220, 25, 35))
    d = ImageDraw.Draw(field)
    d.polygon([(0, 0), (110, 0), (400, 330), (400, 440), (0, 90)], fill=(250, 250, 250))
    for x, y in [(230, 40), (320, 40), (300, 120), (60, 300), (110, 360)]:
        d.ellipse([x, y, x + 34, y + 34], fill=(240, 225, 60))
    d.line([(150, 0), (400, 280)], fill=(250, 250, 250), width=5)
    mask = Image.new("L", (400, 440), 0)
    ImageDraw.Draw(mask).rectangle([8, 8, 391, 431], fill=255)
    im.paste(field, (0, 0), mask)
    out = io.BytesIO()
    im.save(out, fmt)
    return out.getvalue()


def inside_right_band(part):
    return 463 <= part.bounds[0] and part.bounds[2] <= 509 and part.bounds[1] > 55


def logo_pieces(layers):
    return {c: [p for p in layers.get(c, []) if inside_right_band(p)] for c in ("red", "white", "yellow", "black")}


@pytest.mark.parametrize("fmt", ["PNG", "JPEG"])
def test_image_is_reduced_to_its_large_colour_areas(fmt):
    got = logo_pieces(build("AB-123-CD", "67", logo=image(fmt)))
    assert got["red"] and len(got["white"]) == 1
    assert not got["yellow"] and not got["black"]  # details and background are gone
    pieces = got["red"] + got["white"]
    width = max(p.bounds[2] for p in pieces) - min(p.bounds[0] for p in pieces)
    assert width == pytest.approx(39, abs=0.3)
    assert sum(a.intersection(b).area for i, a in enumerate(pieces) for b in pieces[i + 1:]) < 0.05
    # together they fill the rectangle: no holes left where details were
    assert sum(p.area for p in pieces) == pytest.approx(39 * 39 * 424 / 384, rel=0.02)


def test_more_detail_keeps_small_shapes():
    assert logo_pieces(build("AB-123-CD", "67", logo=image(), detail="high"))["yellow"]


def test_logo_pieces_sit_in_a_cutout_of_the_blue_band():
    layers = build("AB-123-CD", "67", logo=image())
    pieces = [p for v in logo_pieces(layers).values() for p in v]
    assert sum(b.intersection(p).area for b in layers["blue"] for p in pieces) < 0.05


SVG = b"""<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 900">
<g transform="translate(10,10)"><rect width="100" height="110" style="fill:#fc0404"/>
<path d="M0,0L30,0L100,80L100,110Z" fill="#fff"/></g></svg>"""


def test_svg_keeps_its_colours_and_later_shapes_cover_earlier_ones():
    got = logo_pieces(build("AB-123-CD", "67", logo=SVG))
    assert len(got["red"]) == 2 and len(got["white"]) == 1
    assert got["red"][0].intersection(got["white"][0]).area < 0.05
    assert sum(p.area for p in got["red"] + got["white"]) == pytest.approx(39 * 42.9, rel=0.01)


@pytest.mark.parametrize("data", [
    b"<svg xmlns='http://www.w3.org/2000/svg'></svg>", b"<svg", b"\x89PNG\r\n\x1a\nnope", b"\xff\xd8\xffnope",
    b"<svg xmlns='http://www.w3.org/2000/svg'><path d='M0 0 L9 9' fill='none' stroke='red'/></svg>",
], ids=["empty-svg", "broken-svg", "broken-png", "broken-jpg", "stroke-only"])
def test_bad_image_is_a_value_error(data):
    with pytest.raises(ValueError):
        build("AB-123-CD", "67", logo=data)


def test_single_colour_background_only_image_is_rejected():
    out = io.BytesIO()
    Image.new("RGB", (50, 50), "white").save(out, "PNG")
    with pytest.raises(ValueError):
        build("AB-123-CD", "67", logo=out.getvalue())


def test_svg_clones_are_rejected_before_they_can_multiply():
    groups = "".join(f'<g id="a{i}">' + f'<use href="#a{i - 1}"/>' * 10 + "</g>" for i in range(1, 8))
    bomb = (f'<svg xmlns="http://www.w3.org/2000/svg"><defs><rect id="a0" width="1" height="1"/>{groups}'
            '</defs><use href="#a7"/></svg>')
    with pytest.raises(ValueError, match="clones"):
        build("AB-123-CD", "67", logo=bomb)


def outlines(layers, colour):
    """[(x, y, bulge)] per DXF outline lying in the logo area."""
    msp = ezdxf.read(io.StringIO(to_dxf(layers[colour], colour))).modelspace()
    found = [e.get_points("xyb") for e in msp]
    return [o for o in found if min(x for x, _, _ in o) > 462 and min(y for _, y, _ in o) > 55]


def test_straight_edges_of_a_picture_are_single_lines():
    layers = build("AB-123-CD", "67", logo=image())
    band, = outlines(layers, "white")
    assert len(band) <= 8
    assert all(len(o) <= 8 for o in outlines(layers, "red"))


def test_a_round_shape_in_a_picture_becomes_arcs():
    im = Image.new("RGB", (400, 400), "white")
    ImageDraw.Draw(im).ellipse([40, 40, 360, 360], fill=(220, 25, 35))
    out = io.BytesIO()
    im.save(out, "PNG")
    circle, = outlines(build("AB-123-CD", "67", logo=out.getvalue()), "red")
    assert len(circle) <= 4 and all(abs(b) > 0.1 for _, _, b in circle)
    points = [v for e in ezpath.make_path(polyline(circle)).flattening(0.01) for v in [e]]
    xs, ys = [p.x for p in points], [p.y for p in points]
    assert max(xs) - min(xs) == pytest.approx(39, abs=0.4) and max(ys) - min(ys) == pytest.approx(39, abs=0.4)


def polyline(points):
    return ezdxf.new().modelspace().add_lwpolyline(points, format="xyb", close=True)


def test_rounded_corners_are_true_arcs_in_every_dxf():
    plate, = build("AB-123-CD", "67")["backplate"]
    msp = ezdxf.read(io.StringIO(to_dxf([plate], "backplate"))).modelspace()
    points = next(iter(msp)).get_points("xyb")
    assert len(points) <= 12 and sum(abs(b) > 0.1 for _, _, b in points) == 4
    box = ezbbox.extents(msp)
    assert (box.size.x, box.size.y) == (pytest.approx(520, abs=0.05), pytest.approx(120, abs=0.05))


@pytest.mark.parametrize("text, dept, two", [("AB-CDE-FG", "984", False), ("HI-JKL-MN", "13", False),
                                             ("OP-QRS-TU", "2A", False), ("VW-XYZ-01", "2B", False),
                                             ("23456789", "69", True)])
def test_fitted_dxf_outlines_match_the_modelled_shapes(text, dept, two):
    for colour, parts in build(text, dept, two_lines=two, line2="EK" if two else "", kerf=0.15).items():
        msp = ezdxf.read(io.StringIO(to_dxf(parts, colour))).modelspace()
        drawn = [LineString([(v.x, v.y) for v in ezpath.make_path(e).flattening(0.005)]) for e in msp]
        rings = [ring for p in parts for ring in (p.exterior, *p.interiors)]
        assert len(drawn) == len(rings)
        for line, ring in zip(drawn, rings):
            assert math.dist(line.coords[0], line.coords[-1]) < 1e-6, colour
            assert line.hausdorff_distance(LineString(ring.coords)) < 0.05, colour
