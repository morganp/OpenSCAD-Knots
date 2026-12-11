// One of each basic element, swept as a rope, laid out in a row.
include <../lib/knot_elements.scad>
r = 1.5;
module show(path, c) { color(c) rope(catmull(path, steps=10), r=r); }

show(straight([0,0,0],[30,0,0]),                                "gray");                       // straight
translate([0,25,0])  show(bight(w=12, depth=20),                     "crimson");               // bight
translate([0,60,0])  show(chain([straight([-10,0,0],[0,0,0]), loop(R=8,k=2.5,lift=4)]), "royalblue");   // overhand loop
translate([0,90,0])  show(chain([straight([-10,0,0],[0,0,0]), loop(R=8,k=2.5,lift=-4)]), "seagreen");   // underhand loop
translate([50,25,0]) { color("white") translate([0,0,-6]) cylinder(r=5,h=22,$fn=40);                  // round turn on a post
    show(chain([tangent_lead(6.7,0,0,len=15,dir=-1), turn(6.7,0,720,0,8), tangent_lead(6.7,720,8,len=15,dir=1)]), "orange"); }
check_rope(chain([straight([-10,0,0],[0,0,0]), loop(R=8,k=2.5,lift=4)]) , r, "overhand loop", skip=8*r);
