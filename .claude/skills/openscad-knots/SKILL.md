---
name: openscad-knots
description: Model knots, links and rope in OpenSCAD, including knots that join two or more ropes where each rope must be a separate object/STL so it can get its own colour or filament in a slicer. Use for requests about OpenSCAD knots, rope sweeps, reef/sheet/bowline-style joins, multi-colour 3D-printed knots.
---

# Modelling knots in OpenSCAD

## Approach (what works, verified on OpenSCAD 2021.01)
A knot is a **centreline path in 3D swept by a circle**. OpenSCAD has no built-in
sweep, so use `lib/knots.scad` (no dependencies; BOSL2/Anchorscad not needed):

- `catmull(control_points, closed, steps)` – smooth path through hand-placed points.
- `rope(path, r, sides, closed)` – sweeps a circle along the path as one `polyhedron`
  using parallel-transport frames (no twisting/pinching at bends; closed loops
  have leftover twist distributed so the seam matches).
- Parametric curves (trefoil etc.) can be fed straight in as a list comprehension
  of points, see `examples/trefoil.scad`.

Do NOT build knots from chained `hull()` of spheres or per-segment cylinders
unless asked: it's slow, leaves facets at bends and creates self-overlap.

## Ready-made scouting knots
`lib/scout_knots.scad` has thirty (names in `KNOT_NAMES`, list in `docs/knots.md`) - `scout_knot(name, r)`.
What is and is not proven about each is in `docs/knots.md`: **quote it, don't overstate it**.

## Adding a knot: diagram -> verify -> tighten (preferred)
1. Draw the crossing diagram in `knots/<name>.txt` (notation at the top of `tools/knots.py`; the
   character drawn at a crossing is the strand on top; `P---P` is a post, a separate solid).
2. Work out what knot type the rope alone should be and write it as `#! expect ...` *before* running
   the tool (e.g. two same-way half hitches = granny; a hitch that falls apart off its spar = unknot).
   A mismatch means a crossing is wrong - fix the diagram, never the expectation, unless you can
   explain the difference (count twists again, etc.).
3. `tools/check.sh` builds `lib/knot_data.scad`: knot type, tightening, invariants unchanged by
   tightening, clearance, and an OpenSCAD export of every part.
4. Render and look: `xvfb-run -a openscad --viewall --autocenter -o x.png -D 'which="name"' examples/scout_knots.scad`
   (no `--render`, it drops colours). If the shape is stretched, move the diagram's columns closer;
   if a loop collapses, put a post through it or `#! pin` it.
Unknot-type hitches (clove hitch, sheepshank) are only weakly checked by the polynomial; say so.
For big diagrams use `tools/draw_more.py` (way-points plus `ou="OUO.."` or `layers=[..]`).
Stronger checks for knots that are unknots as a whole: `#! expect_each` (each rope alone) and
`#! halves col,row a b` (cut a bight-tied loop at its tip). A knot whose structure is "layered"
(every strand at one height) is not a knot: it falls apart, so real ones must weave.
Builds are cached per diagram in `tools/.cache`; a full rebuild takes about 15 minutes.

## Building knots from elements
`lib/knot_elements.scad` has the basic moves (bight, loop over/under, turn, straight,
open_knot) returning control points; `chain()` them, then `rope(catmull(path))`. Full
table and recipes: `docs/elements.md`. **Always** call `check_rope()` / `check_pair()`
(they assert surface gap) and render the result: a path that looks like a knot can be
a plain coil (e.g. two helix turns are not a clove hitch). Only claim a knot is
correct if it's checked; mark recipes unverified otherwise.

## Joining two ropes = two separate solids
1. Give each rope its own path and its own `rope()` call. **Never `union()` ropes.**
2. Keep centreline distance between ropes > `r1 + r2` (add ~0.2–0.4 mm of clearance
   to be safe) so the solids don't overlap; overlap makes slicers' per-part
   boolean/priority behaviour unpredictable. Check with the vertex-gap snippet below.
3. Wrap each rope in `ropes_part("A", colour)`. In preview (`part="all"`) they show
   in their colours; with `-D 'part="A"'` only that rope renders.
4. Export one STL per rope with `./export.sh examples/reef_knot.scad A B`. All STLs
   share the same origin, so they line up when loaded together.
5. Slicer (PrusaSlicer / OrcaSlicer / Bambu Studio): add all STLs at once, answer
   **Yes** to "load as a single object with multiple parts", then assign a filament
   to each part. (Importing separately also works; positions stay aligned but they
   are separate objects.)
   Newer OpenSCAD nightlies can write one 3MF with per-`color()` objects
   (`--enable=lazy-union`); on stable 2021.01 use the per-part STL route.

## Designing a knot with control points
- Sketch each rope as a polyline of 6–12 points; `catmull()` smooths it.
- Put tails far out (`L≈40`) in straight lines, the interlocking part near origin.
- Linking is decided by which side a rope passes of the other: to flip the crossing
  (e.g. reef ↔ granny) mirror one rope's control points (`[x,y,-z]`).
- Keep minimum bend radius > rope radius or the sweep self-intersects (inner
  edge folds). Increase `steps`, or spread control points, if you see kinks.
- Printability: knots print best lying flat; ropes crossing mid-air need supports,
  or split the model so each rope's lower crossing is the one touching the bed.

## Checks to run after changes
```bash
openscad -D 'part="A"' -o /tmp/A.stl examples/reef_knot.scad   # must not warn/error
```
```python
# signed volume > 0 (outward faces) and vertex gap between ropes > 0
import re, numpy as np
ld=lambda f:np.array(re.findall(r'vertex\s+(\S+)\s+(\S+)\s+(\S+)',open(f).read()),float).reshape(-1,3,3)
v=ld('A.stl'); print(np.einsum('ij,ij->i',v[:,0],np.cross(v[:,1],v[:,2])).sum()/6)
A=ld('A.stl').reshape(-1,3)[::3]; B=ld('B.stl').reshape(-1,3)[::3]
print(np.linalg.norm(A[:,None]-B[None],axis=2).min())
```
Render a preview headless with `xvfb-run -a openscad --render --imgsize=900,700 -o x.png file.scad`.

## Gotchas
- `polyhedron` face winding matters: `rope()` already emits outward faces; if you
  write your own sweep, verify signed volume is positive.
- Vertex count: `len(path) * sides` – ~150 points × 24 sides is plenty.
- Anything you `difference()`/`union()` makes CGAL render slow; sweep + export directly.
