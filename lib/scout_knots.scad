// scout_knots.scad - knots generated from ASCII diagrams (see tools/ascii_knot.py).
//
//   include <lib/scout_knots.scad>
//   scout_knot(KNOT_reef, r=2);                       // all ropes, coloured
//   // one rope only (for per-colour STL export):  openscad -D 'part="A"' ...
//
// Data comes from lib/knot_data.scad (generated). Every rope is its own solid; the
// post (if any) is its own solid too. Rope-over-rope crossings are separated by
// 2*r + gap in Z, rope-over-post crossings by post_r + r + gap.
include <knot_elements.scad>
include <knot_data.scad>

PALETTE = ["crimson", "royalblue", "goldenrod", "seagreen", "orchid"];

// z level along the rope at (fractional) cell index t. Each crossing key holds its
// level on a plateau of half-width hw cells, with a smooth ease between keys.
function _smooth(f) = 0.5 - 0.5*cos(180*min(1, max(0, f)));
function _zlev(K, t, hw) =
    len(K) == 0 ? [0, 0] :
    let(pk = [for (k = K) if (k[0] <= t) k], nk = [for (k = K) if (k[0] >= t) k],
        p = len(pk) > 0 ? pk[len(pk)-1] : undef, n = len(nk) > 0 ? nk[0] : undef)
    is_undef(p) ? [n[1], n[2]] :
    is_undef(n) ? [p[1], p[2]] :
    (t - p[0] <= hw) ? [p[1], p[2]] :
    (n[0] - t <= hw) ? [n[1], n[2]] :
    let(f = _smooth((t - p[0] - hw) / (n[0] - p[0] - 2*hw)))
    [p[1] + (n[1]-p[1])*f, p[2] + (n[2]-p[2])*f];

function _lead_path(lead, c, Lz, Lp, steps, hw) =
    let(xy = [for (q = lead[2]) [q[0]*c, q[1]*c, 0]])
    lead[1] ? [xy[0], xy[len(xy)-1]]                       // post: straight
            : let(P = catmull(xy, steps = steps))
              [for (m = [0:len(P)-1]) let(z = _zlev(lead[3], m/steps, hw))
                  [P[m].x, P[m].y, z[0]*Lz + z[1]*Lp]];

// k: KNOT_xxx data. r: rope radius. scale: optional per-rope radius multipliers.
module scout_knot(k, r=2, post_r=0, gap=0.4, steps=8, scale=[], check=true, hw=0.3) {
    pr = post_r > 0 ? post_r : 2.5*r;
    c  = 4*r;                                              // cell size
    Lz = r + gap/2;                                        // rope over rope: +-Lz
    Lp = pr + r + gap;                                     // rope over post: +-Lp
    rad = [for (i = [0:len(k)-1]) k[i][1] ? pr : r * (len(scale) > i ? scale[i] : 1)];
    paths = [for (i = [0:len(k)-1]) _lead_path(k[i], c, Lz, Lp, steps, hw)];

    if (check) {
        for (i = [0:len(k)-1]) if (!k[i][1]) {
            g = self_gap(paths[i], 8*rad[i]);
            echo(str(k[i][0], ": self surface gap ", g - 2*rad[i]));
            assert(g - 2*rad[i] >= 0.2, str("rope ", k[i][0], " overlaps itself"));
        }
        for (i = [0:len(k)-1]) for (j = [0:len(k)-1]) if (j > i) {
            g = pair_gap(paths[i], paths[j]);
            echo(str(k[i][0], "/", k[j][0], ": surface gap ", g - rad[i] - rad[j]));
            assert(g - rad[i] - rad[j] >= 0.2, str(k[i][0], " and ", k[j][0], " overlap"));
        }
    }
    for (i = [0:len(k)-1]) {
        nm = k[i][0];
        col = k[i][1] ? "white" : PALETTE[i % len(PALETTE)];
        if (part == "all") color(col) rope(paths[i], r=rad[i]);
        else if (part == nm) rope(paths[i], r=rad[i]);
    }
}

include <hitches.scad>

// ---------------------------------------------------------------------------
// The knot library. Every module draws each rope (and post) as a separate solid.
// part = "all" (default, coloured) or a rope name ("A", "B", "post") for per-part STL export.
// ---------------------------------------------------------------------------

// Overhand knot: a trefoil cut open, with straight tails. (single rope "A")
module overhand_knot(r=2, check=true) {
    s = r/2;
    closed = [for (i = [0:119]) let(t = 360*i/120)
        [7*s*(sin(t) + 2*sin(2*t)), 7*s*(cos(t) - 2*cos(2*t)), -14*s*sin(3*t)]];
    path = catmull(open_knot(closed, gap=6, tail=15*r, at=40), steps=6);
    if (check) check_rope(path, r, "overhand");
    ropes_part("A", PALETTE[0]) rope(path, r=r);
}

// Figure-eight (stopper) knot: the 4_1 knot cut open, with straight tails. (single rope "A")
module figure_eight_knot(r=2, check=true) {
    s = r/2;
    closed = [for (i = [0:159]) let(t = 360*i/160)
        [10*s*(2+cos(2*t))*cos(3*t), 10*s*(2+cos(2*t))*sin(3*t), 20*s*sin(4*t)]];
    path = catmull(open_knot(closed, gap=6, tail=15*r, at=85), steps=6);
    if (check) check_rope(path, r, "figure-eight");
    ropes_part("A", PALETTE[0]) rope(path, r=r);
}

module reef_knot(r=2, check=true)       { scout_knot(KNOT_reef, r=r, check=check); }          // ropes A, B
module bowline(r=2, check=true)         { scout_knot(KNOT_bowline, r=r, check=check); }       // rope A
module sheet_bend(r=2, check=true, thin=0.8) { scout_knot(KNOT_sheet_bend, r=r, scale=[1, thin], check=check); }  // ropes A (thick), B
// clove_hitch(r), round_turn_two_half_hitches(r) are in hitches.scad (rope A + post)
