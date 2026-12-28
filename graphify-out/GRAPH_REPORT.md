# Graph Report - customPlateGenerator  (2026-12-28)

## Corpus Check
- 12 files · ~3,909 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .lock 1)

## Summary
- 100 nodes · 180 edges · 13 communities (7 shown, 6 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 4 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- plate.py
- test_app.py
- build
- app.py
- io
- customPlateGenerator
- customPlateGenerator
- 0001-geometry-in-python.md
- domain.md
- issue-tracker.md
- triage-labels.md
- GLOSSARY.md
- custom-plate-generator

## God Nodes (most connected - your core abstractions)
1. `build()` - 24 edges
2. `to_dxf()` - 9 edges
3. `Handler` - 8 edges
4. `boxes()` - 8 edges
5. `_registration()` - 6 edges
6. `_logo()` - 6 edges
7. `_strokes()` - 5 edges
8. `_glyph()` - 5 edges
9. `to_svg()` - 5 edges
10. `post()` - 5 edges

## Surprising Connections (you probably didn't know these)
- `url()` --uses--> `Handler`  [INFERRED]
  tests/test_app.py → app.py
- `customPlateGenerator` --references--> `build()`  [INFERRED]
  AGENTS.md → plate.py
- `customPlateGenerator` --references--> `to_dxf()`  [INFERRED]
  AGENTS.md → plate.py
- `test_dashes_are_177_apart()` --calls--> `build()`  [EXTRACTED]
  tests/test_plate.py → plate.py
- `test_dxf_is_millimetres_with_closed_outlines()` --calls--> `build()`  [EXTRACTED]
  tests/test_plate.py → plate.py

## Import Cycles
- None detected.

## Communities (13 total, 6 thin omitted)

### Community 0 - "plate.py"
Cohesion: 0.16
Nodes (10): _arc(), _department(), _glyph(), _group_width(), _letter_f(), _registration(), _rounded(), _strokes() (+2 more)

### Community 1 - "test_app.py"
Cohesion: 0.19
Nodes (7): post(), test_bad_input_gets_400_with_a_message(), test_download_is_one_dxf_per_colour(), test_preview_returns_svg_and_cut_list(), test_unknown_path_is_404(), url(), test_dashes_are_177_apart()

### Community 2 - "build"
Cohesion: 0.23
Nodes (11): build(), _star(), boxes(), test_backplate_is_520_by_110(), test_bad_or_oversized_registration_is_rejected(), test_character_and_dash_sizes(), test_every_character_is_one_part_of_the_right_height(), test_kerf_grows_the_part_outline() (+3 more)

### Community 3 - "app.py"
Cohesion: 0.19
Nodes (5): Handler, _layers(), main(), _rings(), to_svg()

### Community 4 - "io"
Cohesion: 0.39
Nodes (5): _logo(), walk(), to_dxf(), test_dxf_is_millimetres_with_closed_outlines(), test_uploaded_logo_is_scaled_into_39_by_44()

### Community 5 - "customPlateGenerator"
Cohesion: 0.29
Nodes (6): Agent skills, customPlateGenerator, Domain docs, How to work here, Issue tracker, Triage labels

### Community 6 - "customPlateGenerator"
Cohesion: 0.40
Nodes (4): Before cutting, customPlateGenerator, Limits, Output

## Knowledge Gaps
- **1 isolated node(s):** `custom-plate-generator`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 40 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `build()` connect `build` to `plate.py`, `test_app.py`, `app.py`, `io`, `customPlateGenerator`?**
  _High betweenness centrality (0.205) - this node is a cross-community bridge._
- **What connects `custom-plate-generator` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Why does `customPlateGenerator` connect `customPlateGenerator` to `build`, `io`?**
  _High betweenness centrality (0.097) - this node is a cross-community bridge._
- **Why does `to_dxf()` connect `io` to `plate.py`, `build`, `app.py`, `customPlateGenerator`?**
  _High betweenness centrality (0.064) - this node is a cross-community bridge._