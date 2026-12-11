#!/bin/bash
# Rebuild the knot data from the diagrams (this verifies every knot), then export every
# part of every knot with OpenSCAD and fail on any warning or error.
set -e
cd "$(dirname "$0")/.."
python3 tools/knots.py build knots/*.txt -o lib/knot_data.scad
out=$(mktemp -d)
for f in knots/*.txt; do
  k=$(basename "$f" .txt)
  for p in A B post; do
    python3 - "$k" "$p" <<'PY' || continue
import re, sys
s = open('lib/knot_data.scad').read()
m = re.search(r'KNOT_%s = \[(.*?)\n\];' % sys.argv[1], s, re.S)
sys.exit(0 if '["%s"' % sys.argv[2] in m.group(1) else 1)
PY
    log=$(openscad -D "which=\"$k\"" -D "part=\"$p\"" -o "$out/${k}_$p.stl" examples/scout_knots.scad 2>&1)
    if echo "$log" | grep -qiE "error|warning|assert"; then echo "FAIL $k $p"; echo "$log"; exit 1; fi
    echo "ok   ${k}_$p.stl"
  done
done
echo "STLs in $out"
