// All the scouting knots in one scene.  Pick one with  -D 'which="reef"'  and export one rope
// at a time with  -D 'part="A"'  (see export.sh).
include <../lib/scout_knots.scad>
which = "all";
names = ["overhand", "figure_eight", "reef", "bowline", "sheet_bend", "clove_hitch", "round_turn_two_half_hitches"];
module knot_by_name(n) {
    if (n == "overhand") overhand_knot();
    else if (n == "figure_eight") figure_eight_knot();
    else if (n == "reef") reef_knot();
    else if (n == "bowline") bowline();
    else if (n == "sheet_bend") sheet_bend();
    else if (n == "clove_hitch") clove_hitch();
    else if (n == "round_turn_two_half_hitches") round_turn_two_half_hitches();
}
if (which == "all")
    for (i = [0:len(names)-1]) translate([(i % 4) * 150, -floor(i / 4) * 150, 0]) knot_by_name(names[i]);
else knot_by_name(which);
