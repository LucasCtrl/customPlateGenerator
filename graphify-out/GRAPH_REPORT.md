# Graph Report - customPlateGenerator  (2026-12-28)

## Corpus Check
- 12 files · ~4,442 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .lock 1)

## Summary
- 118 nodes · 215 edges · 16 communities (9 shown, 7 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 6 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c3960f83`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- plate.py
- test_app.py
- build
- to_dxf
- ezdxf
- test_plate.py
- customPlateGenerator
- 0001-geometry-in-python.md
- domain.md
- issue-tracker.md
- triage-labels.md
- GLOSSARY.md
- custom-plate-generator
- _outlines
- pytest
- logo_parts

## God Nodes (most connected - your core abstractions)
1. `build()` - 27 edges
2. `to_dxf()` - 9 edges
3. `Handler` - 8 edges
4. `boxes()` - 8 edges
5. `_outlines()` - 7 edges
6. `_registration()` - 6 edges
7. `logo_parts()` - 6 edges
8. `_strokes()` - 5 edges
9. `_glyph()` - 5 edges
10. `_paths()` - 5 edges

## Surprising Connections (you probably didn't know these)
- `url()` --uses--> `Handler`  [INFERRED]
  tests/test_app.py → app.py
- `customPlateGenerator` --references--> `build()`  [INFERRED]
  AGENTS.md → plate.py
- `logo_parts()` --calls--> `build()`  [EXTRACTED]
  tests/test_plate.py → plate.py
- `test_bad_logo_is_a_value_error()` --calls--> `build()`  [EXTRACTED]
  tests/test_plate.py → plate.py
- `test_bad_or_oversized_registration_is_rejected()` --calls--> `build()`  [EXTRACTED]
  tests/test_plate.py → plate.py

## Import Cycles
- None detected.

## Communities (16 total, 7 thin omitted)

### Community 0 - "plate.py"
Cohesion: 0.15
Nodes (11): _arc(), _department(), _glyph(), _group_width(), _letter_f(), _registration(), _rounded(), _star() (+3 more)

### Community 1 - "test_app.py"
Cohesion: 0.14
Nodes (8): _layers(), main(), post(), test_bad_input_gets_400_with_a_message(), test_download_is_one_dxf_per_colour(), test_preview_returns_svg_and_cut_list(), test_unknown_path_is_404(), url()

### Community 2 - "build"
Cohesion: 0.25
Nodes (9): build(), boxes(), test_backplate_is_520_by_110(), test_character_and_dash_sizes(), test_every_character_is_one_part_of_the_right_height(), test_kerf_grows_the_part_outline(), test_no_degenerate_outlines_in_any_character(), test_stars_F_and_department() (+1 more)

### Community 3 - "to_dxf"
Cohesion: 0.16
Nodes (10): Agent skills, customPlateGenerator, Domain docs, How to work here, Issue tracker, Triage labels, Handler, _rings() (+2 more)

### Community 5 - "test_plate.py"
Cohesion: 0.33
Nodes (6): open_path(), speck(), square(), test_duplicated_logo_outline_counts_once(), draw(), too_many()

### Community 6 - "customPlateGenerator"
Cohesion: 0.40
Nodes (4): Before cutting, customPlateGenerator, Limits, Output

### Community 13 - "_outlines"
Cohesion: 0.29
Nodes (3): _logo(), _outlines(), _paths()

### Community 14 - "pytest"
Cohesion: 0.40
Nodes (4): test_bad_logo_is_a_value_error(), test_bad_or_oversized_registration_is_rejected(), test_dashes_are_177_apart(), test_nothing_overlaps_and_5mm_from_bands()

### Community 15 - "logo_parts"
Cohesion: 0.40
Nodes (4): dxf(), logo_parts(), test_huge_circle_logo_is_quick(), test_logo_of_lines_and_arcs_with_rounding_gaps_is_closed()

## Knowledge Gaps
- **1 isolated node(s):** `custom-plate-generator`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 45 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `build()` connect `build` to `plate.py`, `test_app.py`, `to_dxf`, `ezdxf`, `test_plate.py`, `_outlines`, `pytest`, `logo_parts`?**
  _High betweenness centrality (0.196) - this node is a cross-community bridge._
- **What connects `custom-plate-generator` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_app.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1422924901185771 - nodes in this community are weakly interconnected._
- **Why does `customPlateGenerator` connect `to_dxf` to `build`?**
  _High betweenness centrality (0.085) - this node is a cross-community bridge._
- **Why does `to_dxf()` connect `to_dxf` to `plate.py`, `test_app.py`, `ezdxf`, `test_plate.py`?**
  _High betweenness centrality (0.064) - this node is a cross-community bridge._