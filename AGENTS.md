# customPlateGenerator

`plate.py` geometry, DXF, SVG. `app.py` server. `static/index.html` page. `uk_glyphs.json` traced font.
`logo.py` DXF, SVG and picture import.
`outline.py` fits lines and arcs. `uv run pytest`.

Decree dimensions live at the top of `plate.py` and in the tests. Test through `build`, `to_dxf`
and the HTTP routes.

## How to work here

- ponytail: write the least code that works.
- unslop: apply to any change in `static/index.html`.
- graphify: run `graphify query "..."` before reading widely, `graphify update .` after code changes.
- Matt Pocock skills: `tdd`, `diagnosing-bugs`, `code-review`, `grill-with-docs`.

## Agent skills

### Issue tracker

Local markdown in `.scratch/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five. See `docs/agents/triage-labels.md`.

### Domain docs

Single context. See `docs/agents/domain.md`.
