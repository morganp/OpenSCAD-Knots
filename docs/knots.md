# The scouting knots in `lib/scout_knots.scad`

![contact sheet](contact_sheet.png)

```openscad
include <lib/scout_knots.scad>
reef_knot(r=2);          // r = rope radius in mm
```
`examples/scout_knots.scad` draws all of them (`-D 'which="bowline"'` for one). Every rope is a separate
solid and the post (if any) is too, so `-D 'part="A"'` / `'part="B"'` / `'part="post"'` exports each
for its own colour (`./export.sh examples/scout_knots.scad A B` after `-D which=...`). Each knot asserts
(in OpenSCAD itself) that no strand comes within 0.2 mm of another, itself or the post.

| Knot | Module | Ropes | How it was made | Confidence |
|---|---|---|---|---|
| Overhand | `overhand_knot` | A | trefoil curve cut open | **Mathematically the trefoil** (3 crossings, alternating) |
| Figure-eight | `figure_eight_knot` | A | 4₁ curve cut open | **Mathematically the figure-eight knot** |
| Reef (square) | `reef_knot` | A, B | diagram from the `blender_knots` project (MIT) | Diagram is the reference project's; render matches theirs. Each rope's two tails leave on the same side (the reef, not granny, signature) |
| Bowline | `bowline` | A | same source | Diagram and render match the reference project's picture |
| Sheet bend | `sheet_bend` | A (thick), B | the bowline diagram with the big loop cut (a bowline is a sheet bend whose two ropes are joined) | Derived, **not independently checked**. |
| Clove hitch | `clove_hitch` | A + post | "two same-hand loops, second laid on the first, dropped on the post" built as a path | **Constructed from the tying procedure and checked by eye only** |
| Round turn + two half hitches | `round_turn_two_half_hitches` | A + post | round turn on post, then a clove hitch on the standing part | **Constructed and checked by eye only** |

"Confidence" is about whether the topology is the named knot. Clearance (no overlaps) is checked for all.
Open question for the last two: compare them with a trusted picture before relying on them.

## Not done yet
- **Taut-line hitch**, **timber hitch**, **sheepshank**: each needs coils or half hitches round a *rope* rather
  than a post, and I could not establish the correct crossing structure with any way of checking it, so I
  did not model them rather than ship guesses. The `loop`/`turn`/diagram tools in this repo are what to
  build them with; see `docs/elements.md` and `tools/ascii_knot.py`.

## Limitations
- Shapes are "laid out", not tightened or dressed. Diagram knots have boxy corners.
- Sheet bend tails are short and the two ropes end close together; trim or lengthen in `knots/sheet_bend.txt`.
- For printing, ropes cross in mid-air: orient the part so the lower crossings touch the bed or use supports.

## Adding a knot from a diagram
Write an ASCII diagram in `knots/<name>.txt` (notation at the top of `tools/ascii_knot.py`), then
```bash
python3 tools/ascii_knot.py knots/*.txt -o lib/knot_data.scad --report
```
and call `scout_knot(KNOT_<name>, r=2)`. A rope that runs into a perpendicular rope's character passes
under it; a `P` end marks a post. Diagram-derived knots are only as right as the diagram: use a
published diagram (or one traced from a trusted picture) and compare the render with it.
