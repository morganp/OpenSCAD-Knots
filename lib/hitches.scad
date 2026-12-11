// hitches.scad - hitches built by procedure from the knot elements.
//
// CLOVE HITCH is tied the quick way: two overhand loops of the same hand in a row,
// the second laid on top of the first, both dropped over the post. Here that is a
// flat two-loop path whose second loop (and tail) is lifted by `h` and slid back
// onto the first, with the connecting strand swinging back in front of the post.
// All ropes are separate solids; the post is its own solid.
include <knot_elements.scad>

// Points of a clove hitch in a local frame: post axis = Z through [pi*k, R, *],
// rope flows from -X to +X. Stacked loops are `h` apart in Z.
function clove_local(R, k, lift, h, L, u, n=36) =
    let(P = 2*PI*k,
        l1 = loop(R, k, lift, 1, n),
        l2 = mov(loop(R, k, lift, 1, n), [0, 0, h]))
    chain([ [[-L, 0, 0], [-L/2, 0, 0]],
            l1,
            [[P + 0.35*P, -u, h*0.30], [0.5*P, -u, h*0.70]],
            l2,
            [[P + L/2, 0, h], [P + L, 0, h]] ]);

// Local frame -> world: origin, flow direction ex, post axis ez.
function place(pts, origin, ex, ez) = let(ey = cross(ez, ex))
    [for (p = pts) origin + p.x*ex + p.y*ey + p.z*ez];

module clove_hitch(r=2, pr=0, gap=0.4, check=true, steps=8) {
    pr_ = pr > 0 ? pr : 2.5*r;
    // Tight loops (k = 0.15 R) so the loop is nearly round; the largest circle that
    // fits inside such a loop has radius ~0.76 R, centred at (pi*k, 1.15 R).
    R = (pr_ + r + gap + 0.5) / 0.764;
    k = 0.15*R;
    lift = 1.15*(r + gap/2) / 0.408;          // crossing strands separated by 2r+gap
    h = 2*lift + 2*r + gap + 0.5;             // gap between the stacked loops
    u = pr_ + r + 1;                          // connecting strand swings clear in front
    L = 8*r;
    local = clove_local(R, k, lift, h, L, u);
    path = catmull(local, steps = steps);
    pc = [PI*k, 1.15*R];
    zs = [for (z = [-4*r : 1 : h + 4*r]) z];
    if (check) {
        check_rope(path, r, "clove hitch", skip = 10*r);
        check_pair(path, [for (z = zs) [pc[0], pc[1], z]], r, pr_, "clove hitch / post");
    }
    translate([-pc[0], -pc[1], 0]) {
        ropes_part("A", "crimson") rope(path, r = r);
        ropes_part("post", "white") rope([[pc[0], pc[1], zs[0]], [pc[0], pc[1], zs[len(zs)-1]]], r = pr_, sides = 48);
    }
}

// ROUND TURN AND TWO HALF HITCHES: a round turn (two full turns) round a post, then
// the working end ties two half hitches - a clove hitch - round the standing part
// (the rope running to the load). One rope + one post.
module round_turn_two_half_hitches(r=2, pr=0, gap=0.4, check=true, steps=8) {
    pr_ = pr > 0 ? pr : 2.5*r;
    Rt = pr_ + r + gap;                       // radius of the turns on the post
    p  = 2*r + gap + 0.4;                     // climb per turn
    // clove hitch around the standing part (a rope of radius r acts as the "post")
    Rh = (2*r + gap + 0.5) / 0.764;  kh = 0.15*Rh;
    lift = 2.0*(r + gap/2) / 0.408;     // tighter loop round a thin rope needs more lift
    h = 2*lift + 2*r + gap + 0.5;
    u = 4*r;
    L = 8*r;  Rc = 2.5*r;
    loc = clove_local(Rh, kh, lift, h, L, u);
    pch = [PI*kh, 1.15*Rh];
    y0 = -(pr_ + 3*r + gap + 1 + h + lift);   // hitch sits clear of the post, on the standing part
    ox = Rt + pch[0];  oz = -pch[1];
    ex = [-1, 0, 0];   ez = [0, 1, 0];
    hitch = place(loc, [ox, y0, oz], ex, ez);
    Ly = 3*r;  Ru = (pch[0] + L) / 2;  xd = Rt + 2*Ru;
    Ls = -y0 + 6*r;
    path = chain([
        [[Rt, -Ls, 0], [Rt, -Ls/2, 0]],                                   // standing part
        turn(Rt, 0, 720, 0, 2*p),                                         // the round turn
        [[Rt, Ly/2, 2*p], [Rt, Ly, 2*p]],
        [for (a = [180 : -15 : 0]) [Rt + Ru + Ru*cos(a), Ly + Ru*sin(a), 2*p]],   // U-turn back
        [[xd, (Ly + y0 + Rc)/2, (2*p + oz)/2], [xd, y0 + Rc, oz]],         // run down alongside
        [for (a = [0 : -15 : -90]) [xd - Rc + Rc*cos(a), y0 + Rc + Rc*sin(a), oz]],
        [for (i = [1 : len(hitch)-1]) hitch[i]]                            // clove hitch on standing part
    ]);
    pathc = catmull(path, steps = steps);
    zs = [for (z = [-4*r : 1 : 2*p + 4*r]) z];
    if (check) {
        check_rope(pathc, r, "round turn + 2 half hitches", skip = 10*r);
        check_pair(pathc, [for (z = zs) [0, 0, z]], r, pr_, "round turn / post");
    }
    ropes_part("A", "crimson") rope(pathc, r = r);
    ropes_part("post", "white") rope([[0, 0, zs[0]], [0, 0, zs[len(zs)-1]]], r = pr_, sides = 48);
}
