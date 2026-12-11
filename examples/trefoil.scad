// Single-rope trefoil (closed loop). Parametric curve -> rope().
include <../lib/knots.scad>
R = 12; r = 2.2;
path = [for (i = [0:119]) let(t = 360*i/120)
    [R*(sin(t) + 2*sin(2*t)), R*(cos(t) - 2*cos(2*t)), -R*sin(3*t)] / 2.2];
color("orange") rope(path, r=r, closed=true);
