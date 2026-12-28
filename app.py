"""Web server: the page, a live preview and the DXF zip. Run with `uv run app.py`."""
import argparse
import base64
import io
import json
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from plate import build, to_dxf, to_svg

PAGE = Path(__file__).parent / "static" / "index.html"
BACKPLATES = {"white": "#f7f7f4", "yellow": "#f6c700", "silver": "#c3c6c8", "red": "#c8252c"}
FILLS = {"black": "#141414", "blue": "#0a3d91", "yellow": "#ffcc00", "white": "#ffffff", "logo": "#ffffff",
         "grey": "#8a8d90", "red": "#d2141c", "orange": "#f07d00", "green": "#1d8a45", "purple": "#6b2d8f"}
MAX_BODY = 8_000_000


def _layers(req):
    text = {k: req.get(k, "") for k in ("registration", "line2", "department", "logo", "backplate")}
    if not all(isinstance(v, str) for v in text.values()):
        raise ValueError("Text fields must be text.")
    try:
        kerf = float(req.get("kerf") or 0)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Kerf must be a number in millimetres.") from None
    colour = text["backplate"] or "white"
    if colour not in BACKPLATES:
        raise ValueError("Unknown backplate colour.")
    try:
        logo = base64.b64decode(text["logo"], validate=True)
    except ValueError:
        raise ValueError("The logo upload is damaged.") from None
    layers = build(text["registration"], text["department"], line2=text["line2"],
                   two_lines=req.get("two_lines") is True, left=req.get("left", True) is True,
                   right=req.get("right", True) is True, border=req.get("border", True) is True,
                   kerf=kerf, logo=logo or None,
                   detail=req.get("detail") or "low", remove_background=req.get("remove_background", True) is True)
    return layers, FILLS | {"backplate": BACKPLATES[colour]}


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, data):
        self._send(status, json.dumps(data).encode(), "application/json")

    def do_GET(self):
        if self.path != "/":
            return self._json(404, {"error": "Not found."})
        self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")

    def do_POST(self):
        if self.path not in ("/api/preview", "/api/download"):
            return self._json(404, {"error": "Not found."})
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= MAX_BODY:
                raise ValueError("The request is empty or larger than 8 MB.")
            req = json.loads(self.rfile.read(size))
            if not isinstance(req, dict):
                raise ValueError("Expected a JSON object.")
            if not isinstance(req.get("detail", ""), str):
                raise ValueError("Unknown detail level.")
            layers, fills = _layers(req)
        except RecursionError:
            return self._json(400, {"error": "The request is nested too deeply."})
        except ValueError as e:
            return self._json(400, {"error": str(e)})
        if self.path == "/api/preview":
            return self._json(200, {"svg": to_svg(layers, fills),
                                    "width": round(sum(layers["backplate"][0].bounds[::2])),
                                    "height": round(sum(layers["backplate"][0].bounds[1::2])),
                                    "parts": {k: len(v) for k, v in layers.items()}, "fills": fills})
        # build() has validated the registration, so it is safe in a file name
        text = req["registration"] + " " + (req.get("line2", "") if req.get("two_lines") is True else "")
        name = "-".join(text.upper().split())
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for colour, parts in layers.items():
                z.writestr(f"{name}_{colour}.dxf", to_dxf(parts, colour))
        self._send(200, out.getvalue(), "application/zip")


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--host", default="127.0.0.1", help="0.0.0.0 to reach it from your network")
    args.add_argument("--port", type=int, default=8000)
    a = args.parse_args()
    print(f"http://{a.host}:{a.port}")
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
