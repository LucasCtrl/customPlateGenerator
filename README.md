# customPlateGenerator

Web page that turns a registration and department into DXF files for a CO2 laser: a French-style
520 x 110 mm plate built from stacked colour sheets, fixed with double-sided tape.

    uv run app.py                  # http://127.0.0.1:8000
    uv run app.py --host 0.0.0.0   # reachable from other machines; there is no login
    uv run pytest

## Output

One DXF per colour (mm, closed polylines), parts in their plate positions.

| File | Parts |
|---|---|
| backplate | 520 x 110, 9 mm corners |
| black | characters, dashes, optional 2 mm border |
| blue | two side bands |
| yellow | 12 stars |
| white | "F" and department number |
| logo | your region logo, only if uploaded |

No placement marks are cut or engraved. Use the preview, or a strip of transfer tape to lift a
whole sheet's parts at once and keep their spacing.

## Before cutting

- Test one character and one star first and set the kerf. Stars are 5 mm across.
- Do not laser cut PVC or vinyl: the fumes are toxic and corrode the machine.
- Decorative only. A homemade plate is not approved for road use.

## Limits

- Car format only (520 x 110).
- Characters are drawn to the decree's sizes but are not the official typeface.
- Logo upload takes ASCII DXF with closed outlines, at most 500 outlines, no detail under 0.5 mm.
