# OpenSCAD-Knots

![scouting knots](docs/contact_sheet.png)
![more knots](docs/contact_sheet_2.png)
How to model knots in OpenSCAD – with each rope as its own object so a slicer can colour them separately.

- `lib/knots.scad` – dependency-free rope sweep (`rope`, `catmull`, `ropes_part`).
- `lib/scout_knots.scad` – **the knot library**, thirty knots: the ten core scouting knots (overhand, figure-eight, reef, sheet bend, bowline, clove hitch, round turn and two half hitches, taut-line hitch, timber hitch, sheepshank) and twenty more bends, loops, hitches and slipped knots. `scout_knot("reef", r = 2.5)`. How each is verified: `docs/knots.md`.
- `knots/*.txt`, `tools/knots.py` – each knot is a text crossing diagram; the tool identifies the knot type (Jones polynomial), tightens it, checks nothing passed through anything and that parts never overlap, and writes `lib/knot_data.scad`. `tools/check.sh` runs all of it plus an OpenSCAD export of every part.
- `lib/knot_elements.scad` – the basic moves (`bight`, `loop`, `turn`, `straight`, `open_knot`, `chain`) plus `check_rope` / `check_pair` clearance assertions. See `docs/elements.md`.
- `examples/trefoil.scad` – single closed rope.
- `examples/elements_demo.scad`, `overhand.scad`, `figure_eight.scad` – the elements and two single-rope knots.
- `examples/reef_knot.scad` – two interlocked ropes (separate solids, ≥1 mm gap).
- `export.sh` – `./export.sh examples/reef_knot.scad A B` writes `reef_knot_A.stl`, `reef_knot_B.stl`.
- `.claude/skills/openscad-knots/SKILL.md` – the Claude Code skill describing the method.

## Multi-colour workflow
Export one STL per rope, load them together in PrusaSlicer/OrcaSlicer/Bambu Studio
("load as a single object with multiple parts"), and assign a filament to each part.
Both STLs share an origin so they stay aligned.
