# Geometry in Python, no web framework

Status: accepted, 2026-12-28

Characters are stroke centre lines buffered and clipped with shapely, then written with ezdxf.
No font file is needed and the decree's height, width and stroke are exact parameters.
The server is `http.server`: three routes, one user, no state.

Revisit if the app is exposed to the internet or the official typeface is required.
