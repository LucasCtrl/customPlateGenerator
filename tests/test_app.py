import base64
import io
import json
import threading
import urllib.error
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer

import pytest

from app import Handler


@pytest.fixture(scope="module")
def url():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def post(url, body):
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    return urllib.request.urlopen(urllib.request.Request(url, data))


GOOD = {"registration": "AB-123-CD", "department": "75"}


def test_page_is_served(url):
    assert b"<form" in urllib.request.urlopen(url + "/").read()


def test_preview_returns_svg_and_cut_list(url):
    got = json.load(post(url + "/api/preview", GOOD | {"backplate": "yellow"}))
    assert got["svg"].startswith("<svg")
    assert got["parts"]["yellow"] == 12 and got["parts"]["blue"] == 2


def test_download_is_one_dxf_per_colour(url):
    z = zipfile.ZipFile(io.BytesIO(post(url + "/api/download", GOOD).read()))
    assert sorted(z.namelist()) == ["AB-123-CD_%s.dxf" % c for c in
                                    ("backplate", "black", "blue", "white", "yellow")]


@pytest.mark.parametrize("body", [{"registration": "nope!", "department": "75"}, b"not json", [1],
                                  GOOD | {"kerf": "abc"}, GOOD | {"kerf": 9}, GOOD | {"registration": 5},
                                  GOOD | {"department": "\u0667\u0665"}, b'{"kerf":1' + b"0" * 400 + b"}", b"[" * 100000,
                                  GOOD | {"backplate": "pink"}, GOOD | {"logo": "garbage"}, GOOD | {"detail": 3}, GOOD | {"logo": "aGVsbG8="}])
def test_bad_input_gets_400_with_a_message(url, body):
    with pytest.raises(urllib.error.HTTPError) as e:
        post(url + "/api/preview", body)
    assert e.value.code == 400 and json.load(e.value)["error"]


def test_unknown_path_is_404(url):
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(url + "/../app.py")
    assert e.value.code == 404


def test_longer_plate_reports_its_width_and_names_files_safely(url):
    body = GOOD | {"registration": " ek  group co "}
    got = json.load(post(url + "/api/preview", body))
    assert 520 < got["width"] <= 650 and f'viewBox="-1 -1 {got["width"] + 2} 122"' in got["svg"]
    assert got["height"] == 120
    z = zipfile.ZipFile(io.BytesIO(post(url + "/api/download", body).read()))
    assert "EK-GROUP-CO_black.dxf" in z.namelist()


def test_two_lines_without_sides(url):
    body = {"registration": "ek", "line2": "group", "two_lines": True, "left": False, "right": False}
    got = json.load(post(url + "/api/preview", body))
    assert got["height"] == 210 and set(got["parts"]) == {"backplate", "black"}
    z = zipfile.ZipFile(io.BytesIO(post(url + "/api/download", body).read()))
    assert sorted(z.namelist()) == ["EK-GROUP_backplate.dxf", "EK-GROUP_black.dxf"]


def test_image_upload_adds_colour_sheets(url):
    from test_logo import image
    body = GOOD | {"logo": base64.b64encode(image()).decode()}
    got = json.load(post(url + "/api/preview", body))
    assert got["parts"]["red"] and got["fills"]["red"]
    z = zipfile.ZipFile(io.BytesIO(post(url + "/api/download", body).read()))
    assert "AB-123-CD_red.dxf" in z.namelist()
