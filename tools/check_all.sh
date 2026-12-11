#!/usr/bin/env bash
# Regenerate diagram data and render every knot with its clearance assertions on.
set -e
cd "$(dirname "$0")/.."
python3 tools/ascii_knot.py knots/*.txt -o lib/knot_data.scad
for k in overhand figure_eight reef bowline sheet_bend clove_hitch round_turn_two_half_hitches; do
  echo "== $k"
  openscad -D "which=\"$k\"" -o /dev/null examples/scout_knots.scad 2>&1 | grep -E "ECHO|ERROR|WARNING" || true
done
