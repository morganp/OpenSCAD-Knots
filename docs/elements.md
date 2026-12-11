# The elements of knot tying, and how to model them

Almost every knot is a sequence of a few moves. Each move below has a function in
`lib/knot_elements.scad` that returns control points; chain them, position them,
then `rope(catmull(path), r)` sweeps a round rope along the result.

| Element | What the rope does | Library call |
|---|---|---|
| **Straight run** | goes from A to B | `straight(a, b)` |
| **Bight** | U-bend, rope does not cross itself | `bight(w, depth)` |
| **Loop** (overhand / underhand) | crosses itself once, carries on. Overhand = working end crosses over, underhand = under | `loop(R, k, lift)` with `lift > 0` (over) or `< 0` (under); `side=-1` mirrors it |
| **Turn / round turn** | goes round an object once (360°) / twice (720°) | `turn(r, 0, 360, z0, z1)`, `tangent_lead()` for the ends |
| **Half hitch** | a turn that is then trapped under the rope's own standing part | `turn()` + a tuck (below) |
| **Tuck / pass-through** | working end goes through a bight or loop, over or under another strand | no function: put control points on the far side of the other strand, ±(r1+r2+gap) in Z from it |
| **Elbow** | rope crosses itself twice (loop with an added half-twist) | two `loop()` calls, the second mirrored (`side=-1`), `chain()`ed |
| **Overhand knot** | loop + working end tucked through it (trefoil, cut open) | `open_knot(trefoil_points)` |

Helpers: `chain([...])` joins elements, `mov()` / `rot()` / `mirror_y()` / `reverse()`
position them, `open_knot()` cuts a closed curve into a rope with two tails.

## Rules that keep a model printable and correct
1. **One rope = one `rope()` call = one solid.** Never `union()` ropes.
2. **Clearance.** Where two strands cross, their centrelines must be at least
   `r1 + r2 + ~0.3 mm` apart (in Z for a flat layout). Verify instead of eyeballing:
   `check_rope(path, r, "name")` asserts the rope clears itself, and
   `check_pair(pathA, pathB, rA, rB)` asserts two ropes clear each other. Both
   `echo` the actual surface gap in the console.
3. **Bend radius ≥ ~2× rope radius**, or the inside of a bend folds in.
4. **Over/under is decided by Z.** The strand that passes "over" has the larger Z at the crossing.
5. **Where you cut an open knot matters** (`open_knot(at=...)`): a bad cut sends the straight tails through the knot, and `check_rope` will fail.

## Verified examples (`examples/`)
| File | Shows |
|---|---|
| `elements_demo.scad` | straight, bight, overhand loop, underhand loop, round turn on a post |
| `overhand.scad`, `figure_eight.scad` | single-rope knots (closed curve cut open), self-clearance checked |
| `reef_knot.scad` | two ropes, separate solids, 3 mm gap (see `README.md` for export) |
| `trefoil.scad` | closed loop |

## Recipes as element sequences (NOT yet modelled / verified)
Use these as the plan when modelling; build each, run `check_rope`/`check_pair`, and look at the render before trusting it.
- **Reef knot** = overhand loop on rope A, then rope B's end through that loop, then the opposite-handed loop (mirror one rope to get a granny instead).
- **Clove hitch** = two half hitches in the same direction: a turn round the post, a second turn that crosses over the first strand, with the working end tucked under that crossing so both ends leave the post on opposite sides. A plain helix of two turns is *not* a clove hitch: the ends are not trapped.
- **Sheet bend** = rope A forms a bight; rope B goes up through the bight, round behind both legs, then tucks under its own standing part. Two separate ropes, so print them as separate parts.
- **Bowline** = a small overhand loop in the standing part (the "rabbit hole"), the working end goes up through it, round behind the standing part and back down through the hole.
- **Round turn and two half hitches** = `turn(..., 0, 720, ...)` round the post, then two half hitches on the standing part.
- **Figure-eight loop / stopper** = see `figure_eight.scad`.
