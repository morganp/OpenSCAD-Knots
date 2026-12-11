# OpenSCAD-Knots
How to model knots in OpenSCAD – with each rope as its own object so a slicer can colour them separately.

- `lib/knots.scad` – dependency-free rope sweep (`rope`, `catmull`, `ropes_part`).
- `examples/trefoil.scad` – single closed rope.
- `examples/reef_knot.scad` – two interlocked ropes (separate solids, ≥1 mm gap).
- `export.sh` – `./export.sh examples/reef_knot.scad A B` writes `reef_knot_A.stl`, `reef_knot_B.stl`.
- `.claude/skills/openscad-knots/SKILL.md` – the Claude Code skill describing the method.

## Multi-colour workflow
Export one STL per rope, load them together in PrusaSlicer/OrcaSlicer/Bambu Studio
("load as a single object with multiple parts"), and assign a filament to each part.
Both STLs share an origin so they stay aligned.
