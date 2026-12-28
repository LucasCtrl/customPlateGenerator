# Geometry in Python, no web framework

Status: accepted, 2026-12-28

Geometry is built with shapely and written with ezdxf. Characters are outlines traced from the UK
regulation drawings into `uk_glyphs.json`, so no font file or font licence is needed.
The server is `http.server`: three routes, one user, no state.

Revisit if the app is exposed to the internet or the French typeface is required.
