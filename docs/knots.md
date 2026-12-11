# The ten scouting knots in `lib/scout_knots.scad`

![contact sheet](contact_sheet.png)

```openscad
include <lib/scout_knots.scad>
scout_knot("sheet_bend", r = 2.5);   // r = rope radius in mm; or sheet_bend(2.5);
```

Every rope is its own solid, and so is the spar/stake/log where there is one.
`-D 'part="A"'`, `'part="B"'` or `'part="post"'` exports one of them; all parts share an
origin. `scout_knot(name, posts = false)` leaves the post out.
`examples/scout_knots.scad` picks a knot with `-D 'which="bowline"'`.

## How each knot is made and checked

Each knot is a **crossing diagram** in `knots/<name>.txt` (a text drawing you can compare
with a knot book). `tools/knots.py` turns the diagram into 3D, and for every knot:

1. **Identifies the knot** the diagram really is. It closes the rope up (ends carried
   away behind the drawing, post removed) and computes its Jones polynomial, which must
   equal the `#! expect` line in the diagram file. This catches a wrong over/under.
2. **Tightens** the rope (smoothing under tension, strands and posts pushing each other
   apart) so the shape looks tied rather than drawn.
3. **Re-checks** that tightening changed nothing: the polynomial, and a second invariant
   that includes the post, must be the same before and after (no strand passed through
   another or slipped off the post).
4. **Measures clearance**: at least 0.1 rope radii between any two strands and between
   rope and post (0.2 is the target), so the solids never overlap.

The invariant code is itself tested on known curves (trefoil, figure-eight, cinquefoil,
unknot, mirror images) from random viewpoints.

| Knot | Parts | What the rope must be (and is) | What that tells you |
|---|---|---|---|
| Overhand | A | trefoil | It is the overhand knot. |
| Figure-eight | A | figure-eight knot (4₁) | It is the figure-eight. |
| Reef | A, B | joined end to end: square knot (trefoil + mirror trefoil) | It is a reef and not a granny (which would give two same-handed trefoils). |
| Bowline | A, post | the closure of the published bowline diagram | Same crossings as the reference diagram from [blender_knots](https://github.com/johnhw/blender_knots); the layout was also re-derived from the tying description. End finishes inside the eye. |
| Sheet bend | A, B | A's end joined to B's standing part: the bowline | It is the bowline with the eye cut, which is what a sheet bend is. Short ends on the same side. |
| Clove hitch | A, post | unknot with the spar removed | Necessary but weak on its own (any hitch on a spar gives this). The crossing pattern - two turns the same way, both ends under one diagonal - is in `knots/clove_hitch.txt`; **compare with a picture**. |
| Round turn + two half hitches | A, post | granny knot with the post removed | The two half hitches are made the same way round (a clove hitch on the standing part). Reversed hitches would have given a square knot. |
| Taut-line hitch | A, post | double overhand + overhand, same hand | Two turns inside the loop and one half hitch outside, all the same way round (ABOK 1856 form). |
| Timber hitch | A, post | twist knot with 6 half-twists (8₁) | End hooked round the standing part, then three full twists round its own part. |
| Sheepshank | A | unknot | Necessary but weak: it shows only that the rope is a pure shortening. The half hitches are drawn so the incoming part bears on the bight; **compare with a picture**. |

What the checks do **not** prove: that a diagram is the knot people call by that name.
The polynomial pins down the knot type of the rope, which is decisive for the overhand,
figure-eight, reef, half hitches, taut-line and timber hitch, but for the clove hitch
and sheepshank the rope alone is unknotted, so their correctness rests on the drawn
crossing pattern. Nothing here has been checked against a physical rope.

## Limitations
- Knots are snug, not fully jammed tight: there is a 0.2-radius air gap everywhere so
  parts stay separate.
- Printing: strands cross in mid-air, so supports are needed. Print the parts as one
  multi-part object, or separately if you only want one colour at a time (they will not
  interlock after printing).
- The bowline is shown tied round a spar to hold its eye open; `posts = false` drops it.

## Adding or changing a knot
1. Draw it in `knots/<name>.txt`. Notation (full list at the top of `tools/knots.py`):
   `-` `|` rope, `+` `/` `\` corners, `> < ^ v` rope ends, `P----P` a post. Where two
   lines cross, the character you draw is the strand on top (`|` = vertical strand over).
2. Add `#! expect <type>` if you know what the knot should be (`unknot`, `trefoil`,
   `figure8`, `granny`, `square`, ...), `#! join A0-B0 A1-B1` to say how two ropes close
   up, `#! post_radius`, `#! pin col,row` to hold a bight open, `#! tail` for end length.
3. `tools/check.sh` rebuilds `lib/knot_data.scad`, verifies every knot and exports every
   part with OpenSCAD.

`tools/draw_hitches.py` regenerates the larger diagrams on a grid.
