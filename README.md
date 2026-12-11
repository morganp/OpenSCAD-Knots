# OpenSCAD-Knots
How to model knots in OpenSCAD – with each rope as its own object so a slicer can colour them separately.

- `lib/knots.scad` – dependency-free rope sweep (`rope`, `catmull`, `ropes_part`).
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
