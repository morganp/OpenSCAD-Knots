// knots.scad - sweep a round rope along a 3D path (no external libraries).
// Works in OpenSCAD 2021.01+. Each rope() call is ONE closed manifold solid,
// so two ropes in a knot stay two separate objects.
//
// Usage:  include <lib/knots.scad>
//   rope(path, r=2);                // open rope (flat end caps)
//   rope(path, r=2, closed=true);   // closed loop
//   path = catmull(control_points, closed=false, steps=12);

// ---------- vector helpers ----------
function unit(v) = v / norm(v);
function rotabout(v, axis, a) =   // rotate v about unit axis by a degrees
    v*cos(a) + cross(axis, v)*sin(a) + axis*(axis*v)*(1-cos(a));
function flatten(l) = [for (a = l) for (b = a) b];

// ---------- smooth path through control points (Catmull-Rom) ----------
function _cr(p0, p1, p2, p3, t) = 0.5 * (
    2*p1 + (p2-p0)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t*t
         + (3*p1 - p0 - 3*p2 + p3)*t*t*t);

// Returns a dense polyline passing through every control point.
function catmull(pts, closed=false, steps=12) =
    let(n = len(pts),
        P = closed ? pts
                   : concat([2*pts[0]-pts[1]], pts, [2*pts[n-1]-pts[n-2]]),
        segs = closed ? n : n-1,
        off  = closed ? 0 : 1)
    concat(
        [for (i = [0:segs-1]) for (s = [0:steps-1])
            _cr(P[(i+off-1+len(P))%len(P)], P[(i+off)%len(P)],
                P[(i+off+1)%len(P)],        P[(i+off+2)%len(P)], s/steps)],
        closed ? [] : [pts[n-1]]);

// ---------- frames (rotation-minimising / parallel transport) ----------
function _tangents(p, closed) = let(n = len(p))
    [for (i = [0:n-1])
        closed ? unit(p[(i+1)%n] - p[(i-1+n)%n])
               : unit(p[min(i+1,n-1)] - p[max(i-1,0)])];

function _perp(t) = unit(cross(t, abs(t.z) < 0.9 ? [0,0,1] : [1,0,0]));

function _transport(T, i=0, acc=[]) =
    i == len(T) ? acc :
    let(prev = i == 0 ? _perp(T[0]) : acc[i-1],
        nn = unit(prev - T[i]*(prev*T[i])))
    _transport(T, i+1, concat(acc, [nn]));

// Normals for a path. For closed paths the leftover twist is spread evenly
// so the last ring meets the first without a kink.
function _normals(T, closed) =
    let(N = _transport(T), n = len(T))
    !closed ? N :
    let(last = unit(N[n-1] - T[0]*(N[n-1]*T[0])),   // carry last frame onto T[0]
        ang  = atan2(cross(last, N[0])*T[0], last*N[0]))
    [for (i = [0:n-1]) rotabout(N[i], T[i], ang*i/n)];

// ---------- the sweep ----------
module rope(path, r=2, sides=24, closed=false) {
    n = len(path);
    T = _tangents(path, closed);
    N = _normals(T, closed);
    ring = [for (i = [0:n-1]) let(b = cross(T[i], N[i]))
        for (j = [0:sides-1]) let(a = 360*j/sides)
            path[i] + r*(N[i]*cos(a) + b*sin(a))];
    rings = closed ? n : n-1;
    side = [for (i = [0:rings-1]) for (j = [0:sides-1])
        let(i2 = (i+1)%n, j2 = (j+1)%sides)
        [i*sides+j, i2*sides+j, i2*sides+j2, i*sides+j2]];
    caps = closed ? [] :
        [ [for (j = [0:sides-1]) j],
          [for (j = [sides-1:-1:0]) (n-1)*sides + j] ];
    polyhedron(points = ring, faces = concat(side, caps), convexity = 10);
}

// ---------- multi-part helper ----------
// Render only the rope named by the `part` variable ("all" by default), so the
// same file exports one STL per rope:  openscad -D 'part="A"' -o A.stl file.scad
part = "all";
module ropes_part(name, rgb) {
    if (part == "all") color(rgb) children();
    else if (part == name) children();
}
