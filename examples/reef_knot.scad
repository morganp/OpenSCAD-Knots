// Reef (square) knot: TWO ropes, each its own solid, interlocked.
// Rope A is a flat hook in the XY plane opening to -X.
// Rope B is a vertical hook in the XZ plane opening to +X.
// A's bight passes through B's loop and vice versa. Clearance between the
// ropes is > 0 so they never share volume (slicers see two clean bodies).
include <../lib/knot_elements.scad>

r = 2;        // rope radius
a = 7;        // half-width of each hook (must be > 2*r)
c = 6;        // where A's bight sits on X
L = 40;       // length of the tails

// control points (edit these to reshape the knot)
A_pts = [[-L,a,0],[-8,a,0],[c-2,a*0.6,0],[c+3,0,0],[c-2,-a*0.6,0],[-8,-a,0],[-L,-a,0]];
B_pts = [[L,0,a],[8,0,a],[-c+2,0,a*0.6],[-c-3,0,0],[-c+2,0,-a*0.6],[8,0,-a],[L,0,-a]];

check_pair(catmull(A_pts), catmull(B_pts), r, r, "reef knot");

ropes_part("A", "crimson")  rope(catmull(A_pts), r=r);
ropes_part("B", "royalblue") rope(catmull(B_pts), r=r);
