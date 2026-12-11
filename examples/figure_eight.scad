// Figure-eight (stopper) knot: the 4_1 knot cut open, with straight tails.
include <../lib/knot_elements.scad>
r = 2;
closed = [for (i = [0:159]) let(t = 360*i/160)
    [10*(2+cos(2*t))*cos(3*t), 10*(2+cos(2*t))*sin(3*t), 20*sin(4*t)]];
path = catmull(open_knot(closed, gap=6, tail=30, at=85), steps=6);
check_rope(path, r, "figure-eight");
ropes_part("A", "teal") rope(path, r=r);
