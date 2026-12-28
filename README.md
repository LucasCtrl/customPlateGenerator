# customPlateGenerator

Web page that turns any short text and a department into DXF files for a CO2 laser: a French-style
plate on one or two lines, in two layers fixed with double-sided tape.

| | Length | Height | Height with border |
|---|---|---|---|
| One line | 520 to 650 | 110 | 120 |
| Two lines | 300 to 650 | 200 | 210 |

Either side (blue band and its markings) can be removed, which leaves more room for text.

    uv run app.py                  # http://127.0.0.1:8000
    uv run app.py --host 0.0.0.0   # reachable from other machines; there is no login
    uv run pytest

## Output

One DXF per colour (mm, closed polylines of straight lines and circular arcs), parts in their plate positions.

| File | Parts |
|---|---|
| backplate | sizes above, 9 mm corners |
| black | characters, dashes, optional 11 mm border |
| blue | two 46 x 98 bands, rounded on the outer side, with cutouts; loose centres of digits |
| yellow | 12 stars |
| white | "F" and department number |
| red, green, ... | logo pieces of that colour |
| logo | pieces of a DXF logo |

Two layers: the backplate, and everything else taped onto it. Stars, "F", department and logo
go into the cutouts of the blue bands. Padding from plate edge to band is 6 mm, or 11 mm with
the border.

No placement marks are cut or engraved. Use the preview, or a strip of transfer tape to lift a
whole sheet's parts at once and keep their spacing.

## Before cutting

- Test one character and one star first and set the kerf. Stars are 5 mm across.
- Do not laser cut PVC or vinyl: the fumes are toxic and corrode the machine.
- Decorative only. A homemade plate is not approved for road use.

## Limits

- Car formats only. Two lines splits AB-123-CD after the first dash, other text at a space,
  or uses the second line you type. The bands sit beside the first line.
- Text: A-Z, 0-9, spaces and dashes. AB-123-CD keeps the French positions; anything else is centred.

## Lettering

The UK registration font, traced from Schedule 4 of
[The Road Vehicles (Display of Registration Marks) Regulations 2001](https://www.legislation.gov.uk/uksi/2001/561/schedule/4),
condensed to the French 39 x 75 mm character size. "0" and "O" are identical, as are "1" and "I".
Contains public sector information licensed under the
[Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- Logo upload: SVG, PNG, JPG or DXF, fitted into 39 x 44 mm. Pictures are traced as straight lines
  and circular arcs.
  - PNG/JPG: reduced to flat areas in material colours (black, white, grey, red, orange, yellow,
    green, blue, purple). Small details are absorbed; "Picture detail" controls how small. The colour
    reaching the corners is treated as background unless you untick that option.
  - SVG: filled shapes only (no strokes, text, gradients or clones).
  - DXF: ASCII, closed outlines, at most 500. It has no colour and goes to a "logo" file.
  - Coloured logo pieces go into the DXF of their colour.
