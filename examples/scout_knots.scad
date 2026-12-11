// One of the ten Scouting knots. Pick with -D 'which="bowline"', and one colour with
// -D 'part="A"' (or "B", "post").
include <../lib/scout_knots.scad>
which = "sheet_bend";   // overhand figure_eight reef sheet_bend bowline clove_hitch
                        // round_turn_two_half_hitches taut_line_hitch timber_hitch sheepshank
r = 2.5;                // rope radius, mm
scout_knot(which, r);
