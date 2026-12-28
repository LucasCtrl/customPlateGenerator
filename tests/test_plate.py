"""Expected numbers come from the decree annexes (2020 annex 1 bis, 2015 annex 6 bis)."""
import io

import ezdxf
import pytest

from plate import build, to_dxf


def boxes(layer):
    """(width, height) of each part, left to right."""
    parts = sorted(layer, key=lambda p: p.bounds[0])
    return [(round(p.bounds[2] - p.bounds[0], 2), round(p.bounds[3] - p.bounds[1], 2)) for p in parts]


def test_backplate_is_520_by_110():
    assert boxes(build("AB-123-CD", "75")["backplate"]) == [(520, 110)]


def test_character_and_dash_sizes():
    got = boxes(build("AM-117-CW", "75", border=False)["black"])
    A, M, dash, one, seven, C, W = (39, 75), (39, 75), (15, 10), (11, 75), (39, 75), (39, 75), (39, 75)
    assert got == [A, M, dash, one, one, seven, dash, C, W]


def test_dashes_are_177_apart():
    dashes = [p for p in build("AB-123-CD", "75")["black"] if p.bounds[3] - p.bounds[1] < 11]
    a, b = sorted(p.centroid.x for p in dashes)
    assert b - a == pytest.approx(177)


@pytest.mark.parametrize("reg", ["AB-123-CD", "WW-000-WW", "MM-888-MM"])
def test_nothing_overlaps_and_5mm_from_bands(reg):
    layers = build(reg, "75", border=False)
    black, blue = layers["black"], layers["blue"]
    assert min(c.distance(b) for c in black for b in blue) >= 5
    assert min(a.distance(b) for i, a in enumerate(black) for b in black[i + 1:]) >= 5


def test_stars_F_and_department():
    layers = build("AB-123-CD", "75")
    assert len(layers["yellow"]) == 12
    assert boxes(layers["white"]) == [(12, 20), (15, 32), (15, 32)]


def test_three_digit_department_fits_39mm():
    digits = [p for p in build("AB-123-CD", "971")["white"] if p.bounds[0] > 260]
    assert len(digits) == 3
    assert max(p.bounds[2] for p in digits) - min(p.bounds[0] for p in digits) <= 39


def test_every_character_is_one_part_of_the_right_height():
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
        parts = [p for p in build(f"A-{ch}-A", "75", border=False)["black"] if 250 < p.centroid.x < 270]
        assert len(parts) == 1 and boxes(parts)[0][1] == 75, ch


@pytest.mark.parametrize("reg", ["", " - ", "AB-12?-CD", "\u00c9K", "AB_CD", "A" * 12, "A" * 5000])
def test_bad_or_oversized_registration_is_rejected(reg):
    with pytest.raises(ValueError):
        build(reg, "75")


def test_kerf_grows_the_part_outline():
    assert boxes(build("AB-123-CD", "75", kerf=0.2)["backplate"]) == [(520.2, 110.2)]


def test_dxf_is_millimetres_with_closed_outlines():
    layers = build("AB-123-CD", "75")
    doc = ezdxf.read(io.StringIO(to_dxf(layers["black"], "black")))
    lines = list(doc.modelspace())
    assert doc.header["$INSUNITS"] == 4
    assert all(e.dxftype() == "LWPOLYLINE" and e.closed for e in lines)
    assert len(lines) == sum(1 + len(p.interiors) for p in layers["black"])


def test_uploaded_logo_is_scaled_into_39_by_44():
    src = ezdxf.new()
    src.modelspace().add_lwpolyline([(0, 0), (100, 0), (100, 50), (0, 50)], close=True)
    out = io.StringIO()
    src.write(out)
    assert boxes(build("AB-123-CD", "75", logo=out.getvalue())["logo"]) == [(39, 19.5)]


def dxf(draw):
    doc = ezdxf.new()
    draw(doc.modelspace(), doc)
    out = io.StringIO()
    doc.write(out)
    return out.getvalue()


def square(msp, x=0, y=0, size=100):
    msp.add_lwpolyline([(x, y), (x + size, y), (x + size, y + size), (x, y + size)], close=True)


def logo_parts(draw):
    return build("AB-123-CD", "75", logo=dxf(draw))["logo"]


def test_no_degenerate_outlines_in_any_character():
    for text, dept in [("AB-CDE-FG", "984"), ("HI-JKL-MN", "13"), ("OP-QRS-TU", "2A"), ("VW-XYZ-01", "2B"),
                       ("23-456-78", "69"), ("89-888-35", "33")]:
        for colour, parts in build(text, dept).items():
            for p in parts:
                for ring in (p.exterior, *p.interiors):
                    pts = list(ring.coords)
                    assert abs(ezdxf.math.area(pts)) > 1, (text, colour)
                    assert min(ezdxf.math.Vec2(a).distance(b) for a, b in zip(pts, pts[1:])) > 1e-3, (text, colour)


def test_logo_of_lines_and_arcs_with_rounding_gaps_is_closed():
    def draw(msp, doc):
        msp.add_arc((3.3, 7.1), 5, 0, 180)
        msp.add_arc((3.3, 7.1), 5, 180, 360)
        for a, b in [((20, 0), (30, 0)), ((30, 1e-9), (30, 10)), ((30, 10), (20, 10)), ((20, 10), (20, 0))]:
            msp.add_line(a, b)
    assert len(logo_parts(draw)) == 2


def test_duplicated_logo_outline_counts_once():
    def draw(msp, doc):
        square(msp)
        square(msp)
    assert len(logo_parts(draw)) == 1


def self_block(msp, doc):
    doc.blocks.new("R").add_blockref("R", (1, 1))
    msp.add_blockref("R", (0, 0))


def open_path(msp, doc):
    square(msp)
    msp.add_line((200, 0), (300, 0))


def speck(msp, doc):
    square(msp)
    square(msp, 200, 0, 0.001)


def too_many(msp, doc):
    for i in range(600):
        square(msp, i * 2, 0, 1)


@pytest.mark.parametrize("logo", [
    dxf(self_block), dxf(open_path), dxf(speck), dxf(too_many),
    "0\nSECTION\n2\nENTITIES\n0\nINSERT\n2\nNOPE\n10\n0\n20\n0\n0\nENDSEC\n0\nEOF\n",
    "0\nSECTION\n2\nHEADER\n9\n$ACADVER\n0\nENDSEC\n0\nEOF\n",
], ids=["recursive", "open", "speck", "too-many", "missing-block", "bad-header"])
def test_bad_logo_is_a_value_error(logo):
    with pytest.raises(ValueError):
        build("AB-123-CD", "75", logo=logo)


def test_huge_circle_logo_is_quick():
    parts = logo_parts(lambda msp, doc: msp.add_circle((0, 0), 1e12))
    assert len(parts[0].exterior.coords) < 1000


def plate_width(reg):
    return boxes(build(reg, "75")["backplate"])[0][0]


@pytest.mark.parametrize("reg, width", [("EK GROUP", 520), ("A" * 9, 539), ("A" * 11, 635)])
def test_plate_grows_only_when_the_text_needs_it(reg, width):
    assert plate_width(reg) == width


def test_free_text_is_uppercased_and_centred():
    layers = build("  ek   group ", "75", border=False)
    black = layers["black"]
    assert len(black) == 7
    assert min(p.bounds[0] for p in black) + max(p.bounds[2] for p in black) == pytest.approx(520, abs=0.01)
    k, g = sorted(black, key=lambda p: p.bounds[0])[1:3]
    assert g.bounds[0] - k.bounds[2] == pytest.approx(30, abs=0.01)


def test_bands_and_department_follow_a_longer_plate():
    layers = build("A" * 11, "75")
    assert max(p.bounds[2] for p in layers["blue"]) == pytest.approx(635 - 3)
    assert max(p.bounds[2] for p in layers["black"]) == pytest.approx(635)
    assert max(p.bounds[2] for p in layers["white"]) < 635 and max(p.bounds[0] for p in layers["white"]) > 580
    assert min(c.distance(b) for c in build("A" * 11, "75", border=False)["black"] for b in layers["blue"]) >= 5


def test_one_stays_narrow_in_the_department():
    assert boxes(build("AB-123-CD", "13")["white"])[1:] == [(4.23, 32), (15, 32)]
