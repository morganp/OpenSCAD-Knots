// scout_knots.scad - ten common Scouting knots, every rope (and post) a separate solid.
//
//   include <lib/scout_knots.scad>
//   scout_knot("sheet_bend", r = 2.5);
//
// Export one colour at a time:  openscad -D 'part="A"' -o sheet_bend_A.stl file.scad
// (part = "A", "B", "post", or "all").  All parts share one origin, so they line up
// when loaded together as one multi-part object in a slicer.
//
// The centrelines in knot_data.scad are generated and verified by tools/knots.py from
// the crossing diagrams in knots/*.txt - see docs/knots.md.
include <knots.scad>
include <knot_data.scad>

SCOUT_KNOTS = KNOT_NAMES;
KNOT_COLOURS = [["A", [0.85, 0.25, 0.2]], ["B", [0.2, 0.45, 0.85]], ["post", [0.72, 0.55, 0.35]]];
function _knot_colour(n) = let (h = [for (c = KNOT_COLOURS) if (c[0] == n) c[1]]) len(h) > 0 ? h[0] : [0.5, 0.5, 0.5];

// r      rope radius in mm (the data is in units of one rope radius)
// posts  false leaves out the spar/stake/log, e.g. to print the rope alone
// sides  facets round the rope
module scout_knot(name, r = 2.5, posts = true, sides = 20) {
    k = knot_data(name);
    assert(!is_undef(k), str("unknown knot \"", name, "\" - one of ", KNOT_NAMES));
    for (c = k) if (posts || !c[1])
        ropes_part(c[1] ? "post" : c[0], _knot_colour(c[1] ? "post" : c[0]))
            rope([for (p = c[3]) p * r], c[2] * r, sides = c[1] ? 48 : sides);
}

module overhand_knot(r = 2.5)                { scout_knot("overhand", r); }
module figure_eight_knot(r = 2.5)            { scout_knot("figure_eight", r); }
module reef_knot(r = 2.5)                    { scout_knot("reef", r); }
module sheet_bend(r = 2.5)                   { scout_knot("sheet_bend", r); }
module bowline(r = 2.5)                      { scout_knot("bowline", r); }
module clove_hitch(r = 2.5)                  { scout_knot("clove_hitch", r); }
module round_turn_two_half_hitches(r = 2.5)  { scout_knot("round_turn_two_half_hitches", r); }
module taut_line_hitch(r = 2.5)              { scout_knot("taut_line_hitch", r); }
module timber_hitch(r = 2.5)                 { scout_knot("timber_hitch", r); }
module sheepshank(r = 2.5)                   { scout_knot("sheepshank", r); }
