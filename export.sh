#!/usr/bin/env bash
# Export each rope of a knot as its own STL:  ./export.sh examples/reef_knot.scad A B
# Import all resulting STLs into the slicer together (see the skill for details).
set -e
f="$1"; shift
for p in "$@"; do
  openscad -D "part=\"$p\"" -o "$(basename "${f%.scad}")_$p.stl" "$f"
done
