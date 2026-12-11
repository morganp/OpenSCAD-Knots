// Overhand knot: a trefoil cut open, with straight tails.
include <../lib/knot_elements.scad>
r = 2;
closed = [for (i = [0:119]) let(t = 360*i/120)
    [7*(sin(t) + 2*sin(2*t)), 7*(cos(t) - 2*cos(2*t)), -14*sin(3*t)]];
path = catmull(open_knot(closed, gap=6, tail=30, at=40), steps=6);
check_rope(path, r, "overhand");
ropes_part("A", "orange") rope(path, r=r);
