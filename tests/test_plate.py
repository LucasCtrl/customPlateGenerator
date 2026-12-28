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
    A, M, dash, one, seven, C, W = (39, 75), (43, 75), (15, 10), (25, 75), (39, 75), (39, 75), (43, 75)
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


@pytest.mark.parametrize("reg", ["", "AB123CD", "AB-12?-CD", "ABCDEF-123-CD", "AB-1234-CD"])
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
