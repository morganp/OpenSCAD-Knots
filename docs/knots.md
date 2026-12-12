# The knots in `lib/scout_knots.scad`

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

## Twenty more knots

![more knots](contact_sheet_2.png)

These are drawn from way-points by `tools/draw_more.py`. Two further checks are used:
*each rope on its own* must be a given knot, and for a loop tied in the bight the rope
is *cut at the tip of the loop* and each piece must be a given knot.

**Checked against a knot type predicted beforehand**

| Knot (`name`) | Parts | Check |
|---|---|---|
| Fisherman's (`fishermans_knot`) | A, B | Each rope alone is an overhand; with A's short end joined to B's standing part everything pulls out to the unknot. |
| Double fisherman's (`double_fishermans`) | A, B | Each rope alone is a double overhand (cinquefoil); same pull-out test. |
| Double overhand (`double_overhand`) | A | Cinquefoil. |
| Carrick bend (`carrick_bend`) | A, B | Joined end to end it is the carrick mat, knot 8₁₈. Kept flat on purpose. |
| Figure-eight loop (`figure_eight_loop`) | A, post | Cut at the loop tip, both strands are figure-eight knots. |
| Two half hitches (`two_half_hitches`) | A, post | Granny knot with the post removed. |
| Slip knot (`slip_knot`), noose (`noose`) | A (+ post) | Unknotted as a whole; cut at the bight, one piece is an overhand. The two differ only in which end is the long, loaded one. |

**Checked, but the check cannot tell the knot from its near relatives**

| Knot | Parts | Check and caveat |
|---|---|---|
| Zeppelin bend (`zeppelin_bend`) | A, B | Each rope is an overhand and the two are mirror images, built from the "6 and 9" method. Hunter's and Ashley's bends would pass the same check. |
| Alpine butterfly (`alpine_butterfly`) | A | Unknotted as a whole; cut at the loop tip, both pieces are overhands. Built from the hand-wrap method; a first drawing failed this check and was discarded. |

**Only the weak check (unknotted when pulled out or taken off the spar) - compare with a picture**

| Knot | Parts | Built from |
|---|---|---|
| Cow hitch (`cow_hitch`) | A, post | Both ends down the front, bridge across them. |
| Constrictor (`constrictor`) | A, post | Clove hitch with the ends half-knotted under the riding turn. |
| Highwayman's hitch (`highwaymans_hitch`) | A, post | Three bights, each through the last. |
| Marlinspike hitch (`marlinspike_hitch`) | A, post | Spike over, under, over the loop and standing part. |
| Prusik (`prusik`) | A (thick rope), B (cord) | Cow hitch with two turns each side. |
| Man harness (`man_harness`) | A, post | Far side of a loop pulled over the standing part and under the near side. |
| Handcuff knot (`handcuff_knot`) | A, post | Two same-way turns, each pulled through the other. |
| Fireman's chair (`firemans_chair`) | A | Handcuff knot plus a half hitch round each loop. |

**No knot-type check**

| Knot | Parts | Note |
|---|---|---|
| Double sheet bend (`double_sheet_bend`) | A, B | The verified sheet bend with one more turn drawn in. |
| Trucker's hitch (`truckers_hitch`) | A, post | A system built from the slip-knot and two-half-hitch patterns above. |

All thirty also pass the mechanical checks: tightening changed no invariant, and no
part overlaps another. One blind spot: for a knot that is an unknot anyway (the hitches
and bight-tied loops above), "no invariant changed" cannot notice a strand slipping
through another, so those were also checked by eye in the renders. An early prusik came
off its rope exactly this way under `#! speed 3` and was rebuilt at normal speed. Whipping and lashings are not modelled.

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

`tools/draw_hitches.py` and `tools/draw_more.py` regenerate the larger diagrams; the
second takes way-points and an over/under letter per crossing, and refuses a miscount.
Long slack knots need more `#! relax` steps; `#! speed 3` tightens faster but is
rejected by the invariant check if a strand slips through another.
