// knot_elements.scad - the basic moves of knot tying as OpenSCAD functions.
// Every element returns a list of 3D control points. Chain them with chain(),
// position them with mov()/rot(), smooth with catmull(), sweep with rope()
// (all in knots.scad).  Tested on OpenSCAD 2021.01.
//
//   include <knots.scad>
//   include <knot_elements.scad>
//
// Local conventions: a rope element starts at the origin heading +X unless
// stated otherwise; Z is "up out of the table" so lift/over/under is along Z.

include <knots.scad>

// ---------- placing & joining ----------
function mov(pts, v) = [for (p = pts) p + v];

function _rx(a) = [[1,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]];
function _ry(a) = [[cos(a),0,sin(a)],[0,1,0],[-sin(a),0,cos(a)]];
function _rz(a) = [[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]];
// rotate points by [rx,ry,rz] degrees, same order as OpenSCAD's rotate()
function rot(pts, a) = [for (p = pts) _rz(a.z) * (_ry(a.y) * (_rx(a.x) * p))];
function mirror_y(pts) = [for (p = pts) [p.x, -p.y, p.z]];
function reverse(pts) = [for (i = [len(pts)-1:-1:0]) pts[i]];

// Concatenate element point lists into one path. A first point that coincides
// with the previous element's last point is dropped (zero-length steps would
// break the sweep).
function chain(parts) = [for (i = [0:len(parts)-1])
    for (j = [(i > 0 && norm(parts[i][0] - parts[i-1][len(parts[i-1])-1]) < 1e-6) ? 1 : 0 : len(parts[i])-1])
        parts[i][j]];

// ---------- the elements ----------

// Straight run from a to b.
function straight(a, b) = [a, (a+b)/2, b];

// BIGHT: a U-bend. Starts at [0,w/2,0] heading +X for `depth`, turns through
// 180 degrees (radius w/2), returns to [0,-w/2,0]. The rope does not cross itself.
function bight(w=14, depth=20, n=8) = let(R = w/2)
    concat([[0, R, 0], [depth/2, R, 0], [depth, R, 0]],
           [for (i = [1:n-1]) let(a = 90 - 180*i/n)
               [depth + R*cos(a), R*sin(a), 0]],
           [[depth, -R, 0], [depth/2, -R, 0], [0, -R, 0]]);

// LOOP: the rope crosses itself once, then carries on in the same direction
// (a prolate trochoid, so it is one smooth curve). Starts at origin heading +X,
// curls to the +Y side (side=-1 for -Y). The crossing passes OVER itself when
// lift > 0 and UNDER when lift < 0 (which strand is on top is what makes an
// overhand loop differ from an underhand loop). Loop height is about 2*R.
// k = forward advance per radian; must be < R. Needs R*... lift large enough that
// the strands clear: 2*lift*sin(t_cross) > 2*rope_r (check with check_rope()).
function loop(R=10, k=3, lift=5, side=1, n=36) =
    [for (i = [0:n]) let(t = 360*i/n)
        [k*t*PI/180 + R*sin(t), side*R*(1-cos(t)), lift*sin(t)]];
function loop_length(k=3) = 2*PI*k;      // how far the rope advances along X

// TURN: an arc around a vertical post on the Z axis. Angles in degrees (a1 > a0
// is counter-clockwise seen from +Z), radius r, climbing from z0 to z1.
// 360 = one turn, 720 = a round turn.
function turn(r, a0=0, a1=360, z0=0, z1=0, n=0) =
    let(m = n > 0 ? n : max(6, ceil(abs(a1-a0)/20)))
    [for (i = [0:m]) let(a = a0 + (a1-a0)*i/m)
        [r*cos(a), r*sin(a), z0 + (z1-z0)*i/m]];

// Tangent lead-in/out for a turn: a straight run leaving the post circle at
// angle `a` going away along the tangent (dir=-1: the side before a CCW turn,
// dir=+1: the side after it).
function tangent_lead(r, a, z, len=30, dir=1) =
    let(p = [r*cos(a), r*sin(a), z], t = [-sin(a), cos(a), 0],
        far = p + dir*len*t)
    dir < 0 ? [far, p] : [p, far];

// Cut a closed curve open to make a knot with two tails (overhand, figure-eight,
// ...). `gap` points either side of index `at` (default: the point farthest from
// the centroid) are removed and each free end is extended `tail` mm straight
// outward along its tangent. WHERE you cut matters: tails that run into the knot
// or each other fail check_rope(), so try other `at`/`gap` values.
function open_knot(closed, gap=6, tail=30, at=-1) =
    let(n = len(closed),
        cen = sum_pts(closed)/n,
        far = at >= 0 ? at : argmax([for (p = closed) norm(p - cen)]),
        P = [for (i = [gap : n-gap]) closed[(far+i)%n]],
        m = len(P),
        d0 = unit(P[0] - P[1]),
        d1 = unit(P[m-1] - P[m-2]))
    concat([P[0] + d0*tail, P[0] + d0*tail/2], P,
           [P[m-1] + d1*tail/2, P[m-1] + d1*tail]);

function sum_pts(p, i=0, acc=[0,0,0]) = i == len(p) ? acc : sum_pts(p, i+1, acc + p[i]);
function argmax(v, i=0, b=0) = i == len(v) ? b : argmax(v, i+1, v[i] > v[b] ? i : b);

// ---------- verification: do the ropes actually clear each other? ----------
function _acc(p, i=0, a=[0]) = i >= len(p)-1 ? a :
    _acc(p, i+1, concat(a, [a[i] + norm(p[i+1]-p[i])]));

// Smallest centreline distance between points that are more than `skip` mm
// apart along the rope (so neighbours on the same strand don't count).
function self_gap(path, skip) = let(s = _acc(path), n = len(path))
    min([for (i = [0:n-2]) for (j = [i+1:n-1]) if (s[j]-s[i] > skip) norm(path[i]-path[j])]);

// Same, but also says where: [distance, point_a, point_b].
function self_gap_at(path, skip) = let(s = _acc(path), n = len(path),
    c = [for (i = [0:n-2]) for (j = [i+1:n-1]) if (s[j]-s[i] > skip) [norm(path[i]-path[j]), path[i], path[j], i, j, len(path)]],
    m = min([for (q = c) q[0]])) c[search(m, [for (q = c) q[0]])[0]];

// Smallest centreline distance between two different ropes.
function pair_gap(a, b) = min([for (p = a) for (q = b) norm(p-q)]);

// Echo and assert that a rope of radius r clears itself (surface gap >= tol).
module check_rope(path, r, name="rope", tol=0.2, skip=0) {
    g = self_gap(path, skip > 0 ? skip : 8*r);
    echo(str(name, ": self surface gap = ", g - 2*r, " mm"));
    if (g - 2*r < tol) echo(str(name, ": tightest spot ", self_gap_at(path, skip > 0 ? skip : 8*r)));
    assert(g - 2*r >= tol, str(name, " overlaps itself (gap ", g-2*r, " mm)"));
}
module check_pair(a, b, ra, rb, name="ropes", tol=0.2) {
    g = pair_gap(a, b);
    echo(str(name, ": surface gap between ropes = ", g - ra - rb, " mm"));
    assert(g - ra - rb >= tol, str(name, " overlap (gap ", g-ra-rb, " mm)"));
}
