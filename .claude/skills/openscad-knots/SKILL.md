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
`lib/scout_knots.scad`: overhand, figure-eight, reef, bowline, sheet bend, clove hitch, round turn + two half hitches.
Status table (which are verified, which are only checked by eye) is in `docs/knots.md`: **quote it, don't overstate it**.
Not yet modelled: taut-line, timber hitch, sheepshank.

Two ways knots are made here:
1. **ASCII diagram -> 3D** (`tools/ascii_knot.py`, diagrams in `knots/`): safest for new knots, because the
   crossing structure is a drawing you can compare with a published diagram. A line that runs into a
   perpendicular line's character passes *under* it.
2. **Procedure in 3D** (`lib/hitches.scad`): used for hitches on a post, where the post is a separate solid.
   The result must be checked against a trusted picture: a path that merely winds round a post is not a hitch.
Always keep `check=true` (clearance assertions) and look at a render before calling a knot correct.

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
