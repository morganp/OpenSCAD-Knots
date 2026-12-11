"""Draws the larger crossing diagrams in knots/ on a character grid, so columns line up.

    python3 tools/draw_hitches.py      # rewrites knots/{overhand,clove_hitch,...}.txt

Hand-editing the .txt files is fine too; this is only a convenience for the big ones.
After changing a diagram run:  python3 tools/knots.py build knots/*.txt -o lib/knot_data.scad
"""
import os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'knots')
class C:
    def __init__(s): s.g={}
    def put(s,x,y,c): s.g[(x,y)]=c
    def h(s,y,x0,x1,c='-'):
        for x in range(min(x0,x1),max(x0,x1)+1): s.g[(x,y)]=c
    def v(s,x,y0,y1,c='|'):
        for y in range(min(y0,y1),max(y0,y1)+1): s.g[(x,y)]=c
    def text(s):
        W=max(x for x,_ in s.g)+1; H=max(y for _,y in s.g)+1
        return '\n'.join(''.join(s.g.get((x,y),' ') for x in range(W)).rstrip() for y in range(H))
    def rot180(s,W,H):
        o=C()
        for (x,y),c in s.g.items(): o.g[(W-x,H-y)]=c
        return o
def save(name,head,body):
    open(os.path.join(OUT,name+'.txt'),'w').write(head.strip('\n')+'\n'+body+'\n')

# ---------------- overhand ----------------
c=C()
c.put(4,3,'>'); c.h(3,5,15); c.put(12,3,'|'); c.put(16,3,'+')
c.put(16,2,'|'); c.put(16,1,'+'); c.h(1,9,15); c.put(8,1,'+')
c.put(8,2,'|'); c.put(8,4,'|'); c.put(8,5,'+'); c.h(5,9,11); c.put(12,5,'+')
c.put(12,4,'|'); c.put(12,2,'|'); c.put(12,0,'^')
save('overhand','''
# OVERHAND KNOT (thumb knot). Make a loop and pass the end through it.
# Three crossings, alternately over and under: the trefoil.
#! expect trefoil
''',c.text().replace('            ^','            ^\n            |',1))

# ---------------- clove hitch ----------------
c=C(); b=5
c.put(1,b,'P'); c.h(b,2,20); c.put(21,b,'P')
A,S1,S3,D,B=7,9,11,13,15
for col in (S1,S3,D): c.put(col,b,'|')           # rope in front of the spar
c.put(S3,0,'^'); c.v(S3,1,4); c.v(S3,6,8); c.put(S3,9,'+'); c.h(9,S3+1,B-1); c.put(B,9,'+')
c.v(B,6,8); c.v(B,3,4); c.put(B,2,'+'); c.h(2,D+1,B-1); c.put(D,2,'+'); c.v(D,3,4); c.put(D,6,'|')
c.put(D,7,'+'); c.h(7,A+1,D-1); c.put(A,7,'+'); c.put(A,6,'|'); c.v(A,3,4); c.put(A,2,'+'); c.h(2,A+1,S1-1); c.put(S1,2,'+')
c.v(S1,3,4); c.put(S1,6,'|'); c.v(S1,8,11); c.put(S1,12,'v')
save('clove_hitch','''
# CLOVE HITCH on a spar (the P----P line). Seen from the front; a rope drawn across
# the spar is in front of it, a rope hidden by the spar is behind it.
#
# Following the rope from the bottom end: up the front of the spar, over the top and
# down the back (first turn), then diagonally across the front, OVER the first strand,
# round the spar again in the same direction (second turn), and the end comes up the
# front UNDER that same diagonal. Both ends are nipped under the one diagonal, and they
# leave in opposite directions.
#
# Check: slide the spar out and nothing is left (two simple kinks) -> unknot.
#! post_radius 2.5
#! expect unknot
''',c.text())

# ---------------- hitches round the rope's own standing part ----------------
def hitch_on_standing_part(extra_turn, turns_on_post):
    c=C(); b=8
    # post (vertical) and the standing part S along row b, load to the right
    c.put(4,0,'P'); c.v(4,1,14); c.put(4,15,'P')
    last = 29 if extra_turn else 25
    c.put(last,b,'<'); c.h(b,2,last-1)
    if turns_on_post==2:      # round turn: over, under, over, under
        c.put(1,b,'/'); c.put(1,b+1,'\\'); c.h(b+1,2,6); c.put(4,b+1,'|'); c.put(7,b+1,'\\')
        c.put(7,b+2,'/'); c.h(b+2,2,6); c.put(1,b+2,'/'); c.put(1,b+3,'\\'); c.put(4,b+3,'|')
        c.h(b+3,2,3); start=5
    else:                     # single turn: over, under
        c.put(2,b,'/'); c.put(2,b+1,'\\'); c.put(3,b+1,'-'); c.put(4,b+1,'|'); c.h(b+1,5,6)
        c.put(7,b+1,'\\'); c.put(7,b+2,'|'); c.put(7,b+3,'\\'); start=8
    if extra_turn: c0,c1p,c0p,c1,c3,c4,c5 = 10,12,14,16,18,20,22
    else:          c0,c1,c3,c4,c5 = 10,12,14,16,18
    c.h(b+3,start,c1-1); c.put(c1,b+3,'/')                 # returning part R, then up = strand 1
    c.put(c1,b+1,'|'); c.put(c1,b,'|'); c.v(c1,b-2,b-1); c.put(c1,b-3,'\\')
    if extra_turn:
        c.h(b-3,c0p+1,c1-1); c.put(c0p,b-3,'/'); c.v(c0p,b-2,b-1); c.put(c0p,b+1,'/')
        c.h(b+1,c1p+1,c0p-1); c.put(c1p,b+1,'\\'); c.put(c1p,b,'|'); c.v(c1p,b-2,b-1); c.put(c1p,b-3,'\\')
        c.h(b-3,c0+1,c1p-1)
    else:
        c.h(b-3,c0+1,c1-1)
    c.put(c0,b-3,'/'); c.v(c0,b-2,b-1); c.put(c0,b+1,'|'); c.put(c0,b+2,'\\')
    c.h(b+2,c0+1,c4-1); c.put(c4,b+2,'/')                  # the diagonal: over strand 1 and strand 3
    c.put(c4,b+1,'|'); c.put(c4,b,'|'); c.v(c4,b-2,b-1); c.put(c4,b-3,'/')
    c.h(b-3,c4+1,c5-1); c.put(c5,b-3,'\\'); c.v(c5,b-2,b-1); c.v(c5,b+1,b+3); c.put(c5,b+4,'/')
    c.h(b+4,c3+1,c5-1); c.put(c3,b+4,'\\'); c.put(c3,b+3,'|'); c.put(c3,b+1,'|'); c.put(c3,b,'|')
    c.v(c3,b-4,b-1); c.put(c3,b-5,'^')
    return c
save('round_turn_two_half_hitches','''
# ROUND TURN AND TWO HALF HITCHES. The post is the vertical P..P line; the standing
# part runs off to the right (to the load).
#
# Round turn: the rope passes in front of the post, behind, in front and behind again.
# Two half hitches: the returning part then ties a clove hitch round the standing part,
# first hitch nearer the post, second further out, both made in the same direction
# (the same structure as clove_hitch.txt with the standing part as the spar).
#
# Check: with the post pulled out this is a granny knot (two half hitches are a
# capsized granny; reversed half hitches would give a reef/square knot instead).
#! post_radius 2.5
#! expect granny
''',hitch_on_standing_part(False,2).text())
save('taut_line_hitch','''
# TAUT-LINE HITCH (ABOK 1856, the version taught in Scouting). The stake is the vertical
# P..P line; the standing part runs off to the right (to the tent).
#
# The rope goes round the stake, comes back alongside the standing part and makes TWO
# turns round it working back towards the stake (inside the loop), then crosses over
# those turns and finishes with ONE half hitch on the far side (outside the loop), made
# in the same direction. It is a clove hitch round the standing part with one extra turn.
#
# Check: with the stake pulled out this is a double overhand (cinquefoil) followed by an
# overhand (trefoil) of the same hand.
#! post_radius 2
#! expect cinquefoil+trefoil
''',hitch_on_standing_part(True,1).text())

# ---------------- timber hitch ----------------
c=C(); b=14
c.put(1,b,'P'); c.h(b,2,17); c.put(18,b,'P')
c.put(12,0,'v'); c.v(12,1,15); c.put(12,16,'/'); c.h(16,7,11); c.put(6,16,'\\')
c.put(6,15,'|'); c.v(6,12,13); c.put(6,3,'/'); c.h(3,7,13); c.put(12,3,'|'); c.put(14,3,'\\'); c.put(14,4,'/')
c.h(4,5,13); c.put(4,4,'/')
for r in (5,7,9,11):
    c.put(4,r,'\\'); c.put(5,r,'-'); c.put(6,r,'|'); c.put(7,r,'-')
    if r<11: c.put(8,r,'\\')
for r in (6,8,10):
    c.put(8,r,'/'); c.h(r,5,7); c.put(4,r,'/')
c.h(11,8,9); c.put(10,11,'>')
save('timber_hitch','''
# TIMBER HITCH on a log (the P----P line). The standing part comes down from the top.
#
# The rope goes down the front of the log, under it and up the back; the end is then
# passed round the standing part and twisted three times round its own part (the part
# that has just come round the log).
#
# Check: with the log pulled out and the end carried away, an end hooked round the
# standing part and closed over 6 half-twists is a twist knot (8_1, or 7_2 if the twists
# run the other way). In use it holds only because the log is in the loop and the
# twists are jammed against it.
#! post_radius 5
#! expect twist6
''',c.text())

# ---------------- sheepshank ----------------
W,H=36,8
L=C()
L.put(0,2,'>'); L.h(2,1,12); L.put(9,2,'|'); L.put(13,2,'\\'); L.v(13,3,6); L.put(13,7,'/')
L.h(7,10,12); L.put(9,7,'\\'); L.put(9,5,'|'); L.put(9,3,'|'); L.put(9,1,'/')
L.h(1,10,15); L.put(16,1,'\\'); L.put(16,2,'\\')
L.put(6,4,'/'); L.put(6,5,'|'); L.put(6,6,'\\')
R=L.rot180(W,H)
c=C()
c.h(2,17,W-7); c.h(4,7,W-7); c.h(6,7,W-17)      # the three parts
c.g.update(L.g); c.g.update(R.g)
c.put(13,4,'|'); c.put(13,6,'|'); c.put(9,4,'-'); c.put(9,6,'-')
c.put(W-13,4,'|'); c.put(W-13,2,'|'); c.put(W-9,4,'-'); c.put(W-9,2,'-')
c.put(W,6,'>')
save('sheepshank','''
# SHEEPSHANK. The rope is folded into three parallel parts (an S), and at each end the
# standing part takes a half hitch round the bight next to it.
#
# Each half hitch: the standing part goes down in front of the two legs of the bight,
# up behind them, and then passes between its own incoming part and the bight before
# carrying on, so the incoming part bears down on it. (Crossing the other way would be
# a plain turn that slides off.)
#
# Check: it is only a shortening, so pulling the bights out leaves a straight rope ->
# unknot. The bight tips are pinned while relaxing, as tension would pull them out.
#! pin 6,5 30,3
#! expect unknot
''',c.text())
