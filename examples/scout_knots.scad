// One of the ten Scouting knots. Pick with -D 'which="bowline"', and one colour with
// -D 'part="A"' (or "B", "post").
include <../lib/scout_knots.scad>
which = "sheet_bend";   // any name in KNOT_NAMES (lib/knot_data.scad); the list is in docs/knots.md
r = 2.5;                // rope radius, mm
scout_knot(which, r);
