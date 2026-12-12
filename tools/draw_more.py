"""Draws the second batch of crossing diagrams in knots/ from way-points.

    python3 tools/draw_more.py

A rope is a list of grid way-points joined by straight runs. Which strand is on top
where two runs cross is given either
  ou="OUO..."     one letter per crossing, in the order this rope meets strands that
                  are already drawn (O = this rope goes over), or
  layers=[...]    one height per run; at a crossing the higher run is on top.
The script refuses a miscounted string, so a slip shows up here and not in the model.
After running it:  tools/check.sh
"""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'knots')


class D:
    def __init__(s):
        s.cells = {}          # (x,y) -> [char, kind, layer, tag]   kind: h v corner end
        s.nrope = 0
        s.log = []            # crossings: (new tag, old tag, new_over)

    def _line(s, pts, endch, layers=None, ou=None, rule=None, tags=None):
        rid = s.nrope
        s.nrope += 1
        ou = list(ou) if ou is not None else None
        nseg = len(pts) - 1
        if layers is not None:
            assert len(layers) == nseg, "need %d layers, got %d" % (nseg, len(layers))
        for i in range(nseg):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            assert (x0 == x1) != (y0 == y1), "run %s-%s is not axis-aligned" % (pts[i], pts[i + 1])
            kind = 'h' if y0 == y1 else 'v'
            dx = (x1 > x0) - (x1 < x0)
            dy = (y1 > y0) - (y1 < y0)
            tag = tags[i] if tags else (rid, i)
            lay = layers[i] if layers is not None else None
            n = abs(x1 - x0) + abs(y1 - y0)
            for t in range(n + 1):
                x, y = x0 + dx * t, y0 + dy * t
                first, last = (i == 0 and t == 0), (i == nseg - 1 and t == n)
                if t == 0 and i > 0:
                    continue                      # vertex already placed by the previous run
                if first or last:
                    assert (x, y) not in s.cells, "rope end on a used cell %s" % ((x, y),)
                    s.cells[(x, y)] = [endch, 'end', lay, tag]
                    continue
                if t == n:                        # interior vertex
                    (x2, y2) = pts[i + 2]
                    straight = ((y2 == y1) == (kind == 'h'))
                    if not straight:
                        assert (x, y) not in s.cells, "corner on a used cell %s" % ((x, y),)
                        s.cells[(x, y)] = ['+', 'corner', lay, tag]
                        continue
                ch = '-' if kind == 'h' else '|'
                old = s.cells.get((x, y))
                if old is None:
                    s.cells[(x, y)] = [ch, kind, lay, tag]
                    continue
                assert old[1] in 'hv' and old[1] != kind, \
                    "run %s-%s overlaps something at %s" % (pts[i], pts[i + 1], (x, y))
                if ou is not None:
                    assert ou, "more crossings than letters (at %s)" % ((x, y),)
                    over = ou.pop(0) == 'O'
                elif rule is not None:
                    over = rule(tag, old[3])
                else:
                    assert lay is not None and old[2] is not None and lay != old[2], \
                        "no way to decide the crossing at %s" % ((x, y),)
                    over = lay > old[2]
                s.log.append((tag, old[3], over, (x, y)))
                if over:
                    s.cells[(x, y)] = [ch, kind, lay, tag]
        assert not ou, "letters left over: %s" % ''.join(ou or [])

    def rope(s, pts, **kw):
        s._line(pts, '>', **kw)

    def post(s, p, q, layer=None):
        s._line([p, q], 'P', layers=[layer], tags=['post'])

    def force(s, x, y, ch):
        """Redraw one crossing by hand: ch is the strand to show on top."""
        assert s.cells[(x, y)][1] in 'hv'
        s.cells[(x, y)][0] = ch

    def origin(s):
        return min(x for x, _ in s.cells), min(y for _, y in s.cells)

    def cell(s, x, y):
        ox, oy = s.origin()
        return "%d,%d" % (x - ox, y - oy)

    def text(s):
        ox, oy = s.origin()
        W = max(x for x, _ in s.cells) - ox + 1
        H = max(y for _, y in s.cells) - oy + 1
        return '\n'.join(''.join(s.cells.get((x + ox, y + oy), [' '])[0] for x in range(W)).rstrip()
                         for y in range(H))


# relaxation steps for knots that are drawn loose and need longer to pull snug
RELAX = {'fishermans_knot': 500, 'double_fishermans': 2000, 'double_overhand': 700,
         'zeppelin_bend': 900, 'figure_eight_loop': 900, 'alpine_butterfly': 3000,
         'man_harness': 700, 'handcuff_knot': 3000, 'firemans_chair': 3000,
         'double_sheet_bend': 500, 'slip_knot': 500, 'noose': 500, 'highwaymans_hitch': 700,
         'truckers_hitch': 2500, 'prusik': 3000, 'constrictor': 1200, 'cow_hitch': 600,
         'marlinspike_hitch': 500}


# these let a strand slip through another at speed 3, so they take the slow road
SLOW = {'double_fishermans', 'alpine_butterfly', 'truckers_hitch', 'prusik'}


def save(name, head, d):
    head = head.strip('\n')
    if name in RELAX:
        head += '\n#! relax %d' % RELAX[name]
        if name not in SLOW:
            head += '\n#! speed 3'
    open(os.path.join(OUT, name + '.txt'), 'w').write(head + '\n' + d.text() + '\n')


def doubled(pts, ou, d=None, post=None):
    """A rope laid double along `pts` (a knot tied in a bight): out along one side,
    round the tip at the last point, back along the other. Crossings copy those of the
    single path, which are given by `ou`."""
    single = D()
    single.rope(pts, ou=ou)
    table = {}
    for new, old, over, _ in single.log:
        table[(new[1], old[1])] = over
        table[(old[1], new[1])] = not over

    def nrm(a, b):
        dx = (b[0] > a[0]) - (b[0] < a[0]); dy = (b[1] > a[1]) - (b[1] < a[1])
        return (dy, -dx)
    n = len(pts)
    off = []
    for i in range(n):
        if i == 0:
            o = nrm(pts[0], pts[1])
        elif i == n - 1:
            o = nrm(pts[-2], pts[-1])
        else:
            a, b = nrm(pts[i - 1], pts[i]), nrm(pts[i], pts[i + 1])
            o = a if a == b else (a[0] + b[0], a[1] + b[1])
        off.append(o)
    L = [(p[0] + o[0], p[1] + o[1]) for p, o in zip(pts, off)]
    R = [(p[0] - o[0], p[1] - o[1]) for p, o in zip(pts, off)]
    path = L + R[::-1]
    tags = [('s', i) for i in range(n - 1)] + [('s', 'tip')] + [('s', i) for i in range(n - 2, -1, -1)]

    def rule(new, old):
        if old == 'post':
            return post(new)
        return table[(new[1], old[1])]
    d = d or D()
    d.rope(path, rule=rule, tags=tags)
    tip = ((L[-1][0] + R[-1][0]) // 2, (L[-1][1] + R[-1][1]) // 2)
    return d, tip


# =============================================================================
# Bends (two ropes)
# =============================================================================
def fishermans(double):
    d = D()
    if not double:
        d.rope([(4, 28), (4, 6), (16, 6), (16, 2), (8, 2), (8, 10), (12, 10), (12, -4)], ou="UOU")
        d.rope([(14, -4), (14, 18), (2, 18), (2, 22), (10, 22), (10, 14), (6, 14), (6, 28)], ou="UOUOUOU")
    else:
        d.rope([(4, 34), (4, 10), (18, 10), (18, 8), (8, 8), (8, 6), (18, 6), (18, 4), (6, 4),
                (6, 14), (12, 14), (12, -4)], ou="OUOUO")
        d.rope([(14, -4), (14, 20), (0, 20), (0, 22), (10, 22), (10, 24), (0, 24), (0, 26), (12, 26),
                (12, 16), (6, 16), (6, 34)], ou="OUOUOUOUOUOUO")
    return d


save('fishermans_knot', '''
# FISHERMAN'S KNOT. The two ropes lie side by side, pointing opposite ways. Each end
# ties an overhand knot round the other rope's standing part; the other rope runs
# through that knot alongside the end that tied it. Pulled, the two knots slide together.
#
# Checks: each rope on its own is an overhand (trefoil). Joining A's short end to B's
# standing part (they leave A's knot side by side) turns A's knot into a slipped
# overhand that pulls out, and likewise for B, so that closure must be the unknot.
#! expect_each trefoil
#! expect unknot
#! join A0-B0
''', fishermans(False))

save('double_fishermans', '''
# DOUBLE FISHERMAN'S (grapevine). As the fisherman's knot, but each end takes two
# turns round the other rope before tucking back through both turns.
#
# Checks: each rope on its own is a double overhand (cinquefoil); joined as for the
# fisherman's knot the whole thing pulls out to the unknot.
#! expect_each cinquefoil
#! expect unknot
#! join A0-B0
''', fishermans(True))

d = D()
d.rope([(4, 40), (4, 10), (18, 10), (18, 8), (8, 8), (8, 6), (18, 6), (18, 4), (6, 4),
        (6, 14), (12, 14), (12, -4)], ou="OUOUO")
save('double_overhand', '''
# DOUBLE OVERHAND. Two turns, then the end back through both: a bulkier stopper, and
# each half of a double fisherman's.
#! expect cinquefoil
''', d)

d = D()
d.rope([(-6, 10), (12, 10), (12, 2), (4, 2), (4, 18)], ou="O")
d.rope([(20, 6), (0, 6), (0, 14), (8, 14), (8, -4)], ou="OOUOUOU")
save('carrick_bend', '''
# CARRICK BEND, laid out flat. Rope A makes a loop; rope B weaves through it over and
# under alternately, eight crossings in all. Standing parts leave on opposite sides,
# and so do the two short ends.
#
# Check: joining the ropes end to end round the outside gives the carrick mat, which
# is the knot 8_18. Any single wrong over/under gives something else.
# Kept nearly flat (few relaxation steps): pulled hard, a carrick bend capsizes.
#! expect 8_18
#! join A0-B0 A1-B1
#! relax 120
''', d)

d = D()
d.rope([(14, 0), (14, 12), (22, 12), (22, 10), (16, 10), (16, 8), (22, 8), (22, 6), (12, 6),
        (12, 16), (8, 16)], ou="O")
d.rope([(20, 22), (20, 2), (10, 2), (10, 4), (18, 4), (18, 19)], ou="UOUOUOOUOU")
save('double_sheet_bend', '''
# DOUBLE SHEET BEND. As sheet_bend.txt, but the hitching rope goes round both legs of
# the bight twice before it is tucked under its own standing part.
# The bight is the rope with two ends at the bottom right.
#
# No knot-type prediction for this one: it is the sheet bend diagram with one more turn
# drawn in. Compare with a picture.
''', d)

d = D()
d.rope([(16, -12), (16, 20), (32, 20), (32, 8), (4, 8), (4, 14), (48, 14)], ou="OUO")
d.rope([(34, 42), (34, 10), (18, 10), (18, 22), (46, 22), (46, 16), (2, 16)], ou="UUOUUOOUU")
save('zeppelin_bend', '''
# ZEPPELIN BEND, from the "6 and 9" method. Rope A makes a 6 (end over its standing
# part), rope B a 9 (end under its standing part); the 6 is laid on the 9. A's end goes
# behind both loops and up through the middle, B's end in front and down through the
# middle. Standing parts leave up and down, the ends left and right.
#
# Check: each rope on its own is an overhand (trefoil), and the two are mirror images.
# That does NOT tell a Zeppelin from the other interlocked-overhand bends (Hunter's,
# Ashley's), which differ in how the two overhands thread each other. Compare with a
# picture.
#! expect_each trefoil
''', d)

# =============================================================================
# Loops
# =============================================================================
d = D()
d.post((30, 2), (30, 14))
d, tip = doubled([(0, 12), (24, 12), (24, 4), (12, 4), (12, 20), (4, 20), (4, 8), (36, 8)], "OUOU",
                 d=d, post=lambda new: False)
# the spar goes over one leg of the eye and under the other
d.force(30, 7, '-'); d.force(30, 9, '|')
save('figure_eight_loop', '''
# FIGURE-EIGHT LOOP (figure-eight on a bight). A figure-eight knot tied with the rope
# doubled; the doubled end is the loop. Shown round a spar, which keeps the eye open.
#
# Check: cut at the tip of the loop, each of the two strands is a figure-eight knot.
# (The whole rope is unknotted, as for every knot that can be tied in a bight.)
#! expect unknot
#! halves %s figure8 figure8
#! post_radius 3
''' % d.cell(*tip), d)

d = D()
# palm strands s3, s1, s2 at x = 4, 12, 20 (height 1); the strands round the back of the
# hand at x = 8, 16 (height 0); the bight goes out over everything (4) and comes back
# between the palm strands and the hand (0.5)
pts = [(12, 52), (12, 16), (16, 16), (16, 46), (20, 46), (20, 40), (-2, 40), (-2, 32), (32, 32), (32, 30),
       (-4, 30), (-4, 22), (20, 22), (20, 16), (20, 12), (8, 12), (8, 46), (4, 46), (4, 2)]
lay = [1, 0, 0, 0, 1, 4, 4, 0.5, 0.5, 0.5, 4, 4, 1, 0, 0, 0, 0, 1]
d.rope(pts, layers=lay)
save('alpine_butterfly', '''
# ALPINE BUTTERFLY, from the hand-wrap method. Three turns across the palm, the
# second laid at the fingertips and the third back by the thumb. The fingertip turn is
# picked up, carried over the other two and tucked back under them; that bight is the
# loop (pointing right here). The standing parts leave top and bottom.
#
# Check: the whole rope is unknotted (it is tied in the bight), and cut at the tip of
# the loop each piece is an overhand (trefoil) - the butterfly is two interlocked
# overhands. A first drawing of this knot failed that check and was thrown away.
# The check does not tell it from other loops with the same property.
#! expect unknot
#! halves %s trefoil trefoil
#! pin %s %s
''' % (d.cell(32, 31), d.cell(32, 30), d.cell(32, 32)), d)

d = D()
d.post((6, 24), (22, 24), layer=-1.25)
d.rope([(-6, 20), (20, 20), (20, 4), (16, 4), (16, 16), (16, 22), (16, 28), (12, 28), (12, 16), (12, 4),
        (8, 4), (8, 12), (32, 12)],
       layers=[0, 0, 0, 3, -1.5, -1.5, -1, -1, 3, 0, 0, 2])
save('man_harness', '''
# MAN HARNESS KNOT (artillery loop). Make a loop and lay the standing part across it;
# pull the far side of the loop over that standing part and under the near side.
# The pulled-out bight is the loop, shown round a spar.
#
# Check: unknotted when the loop is pulled out (tied in the bight). That is a weak
# check; the weave (over one, under the next) is what is drawn. Compare with a picture.
#! expect unknot
#! post_radius 3
''', d)

def handcuff(chair):
    d = D()
    t1, t2 = (44, -14) if chair else (40, -8)
    if not chair:
        d.post((36, 8), (36, 22), layer=-1.25)
        d.post((-4, 6), (-4, 24), layer=2.25)
    pre_pts = [(-2, 34), (-2, 6), (-6, 6), (-6, 26), (2, 26)] if chair else [(-12, 26)]
    pre_lay = [3, 3, 1.2, 3.5] if chair else []
    post_pts = [(36, 18), (36, 8), (34, 8), (34, 30)] if chair else [(48, 18)]
    post_lay = [0.5, -2, -2, 0.2] if chair else [0.5]
    pts = pre_pts + [(20, 26), (20, 16), (26, 16), (t1, 16), (t1, 14), (26, 14), (20, 14), (20, 8), (4, 8),
                     (4, 22), (24, 22), (30, 22), (30, 12), (8, 12), (t2, 12), (t2, 18), (8, 18),
                     (26, 18)] + post_pts
    lay = pre_lay + [1, 1, 1, -1, -1, -1.5, 1, 1, 1,
                     1, 1.5, 0, 0, 0, 2, 2, 2.5,
                     0] + post_lay
    d.rope(pts, layers=lay)
    return d, t1, t2


d, t1, t2 = handcuff(False)
save('handcuff_knot', '''
# HANDCUFF KNOT. Two turns made the same way and overlapped as for a clove hitch;
# the inner edge of each turn is pulled out through the other turn, giving two
# adjustable loops (shown round two spars).
#
# Check: unknotted when the loops are pulled out (tied in the bight) - a weak check.
# Drawn from the tying method; compare with a picture. Made with opposite turns it
# would be a Tom fool's knot.
#! expect unknot
#! post_radius 3
''', d)

d, t1, t2 = handcuff(True)
save('firemans_chair', '''
# FIREMAN'S CHAIR KNOT. A handcuff knot (handcuff_knot.txt) with each end then tied in
# a half hitch round the neck of the loop next to it, which locks the loop sizes.
#
# Check: unknotted when the loops are pulled out - a weak check. Compare with a picture.
#! expect unknot
#! pin %s %s %s %s
''' % (d.cell(t1, 14), d.cell(t1, 16), d.cell(t2, 12), d.cell(t2, 18)), d)

# =============================================================================
# Hitches
# =============================================================================
d = D()
d.post((-2, 10), (22, 10), layer=0)
d.rope([(8, 26), (8, 4), (4, 4), (4, 14), (16, 14), (16, 4), (12, 4), (12, 26)],
       layers=[1, 1, -1, 2, -1, 1, 1])
save('cow_hitch', '''
# COW HITCH (lark's head) on a spar. Both ends come down the front of the spar; the
# bight goes over the top, down the back, and its bridge crosses in front of both ends.
#
# Check: unknotted with the spar removed - true of every hitch that can be tied in the
# bight, so a weak check. Compare with a picture.
#! expect unknot
''', d)

d = D()
d.post((6, 10), (36, 10))
d.rope([(18, 26), (18, 4), (12, 4), (12, 14), (26, 14), (26, 4), (30, 4), (30, 18), (16, 18),
        (16, 12), (22, 12), (22, 0)], ou="OUOOUOUUO")
save('constrictor', '''
# CONSTRICTOR KNOT on a spar. A clove hitch (clove_hitch.txt) with one more tuck: the
# end crosses over the standing part and then passes under both the riding turn and the
# standing part, so the two ends are half-knotted beneath the riding turn.
#
# Check: unknotted with the spar removed (a constrictor can be tied in the bight and
# dropped over the end of a spar) - a weak check. Compare with a picture.
#! expect unknot
''', d)

d = D()
d.post((2, 14), (30, 14), layer=0)
d.rope([(20, 34), (20, 12), (20, 6), (12, 6), (12, 12), (12, 18), (8, 18), (8, 10), (24, 10), (24, 22),
        (18, 22), (18, 8), (18, 2), (14, 2), (14, 8), (14, 34)],
       layers=[1, -2, -2, -2, 1, 1, -1, -1, -1, 2, 1, -3, -3, -3, 1])
save('highwaymans_hitch', '''
# HIGHWAYMAN'S HITCH on a spar (quick release). Three bights: the first goes up behind
# the spar; a bight of the standing part comes up in front and through the first; a
# bight of the short end comes up in front and through the second. Load on the standing
# part (right-hand end at the bottom) locks it; a pull on the short end spills it.
#
# Check: unknotted (all bights) - a weak check. Compare with a picture.
#! expect unknot
#! pin %s %s
#! tails A0=6 A1=14
''' % (d.cell(18, 2), d.cell(14, 2)), d)

d = D()
d.post((14, -4), (14, 28), layer=1)
d.rope([(-6, 20), (20, 20), (20, 4), (8, 4), (8, 12), (32, 12)], layers=[0, 0, 0, 0, -1])
d.force(14, 12, '-')
save('marlinspike_hitch', '''
# MARLINSPIKE HITCH. A loop is laid on top of the standing part and the spike goes over
# one side of the loop, under the standing part and over the other side. Pulling on the
# rope grips the spike; pull the spike out and the hitch vanishes.
#
# Check: unknotted with the spike removed - a weak check. Compare with a picture.
#! expect unknot
#! post_radius 1.6
''', d)

d = D()
d.rope([(0, 20), (38, 20)], layers=[0])
d.rope([(16, 36), (16, 14), (14, 14), (14, 24), (12, 24), (12, 14), (10, 14), (10, 26), (28, 26),
        (28, 14), (26, 14), (26, 24), (24, 24), (24, 14), (22, 14), (22, 36)],
       layers=[1, 1, -1, -1, 1, 1, -1, 2, -1, 1, 1, 1, -1, 1, 1])
save('prusik', '''
# PRUSIK. A thin cord (rope B, the two ends at the bottom are the two sides of a
# sling) wrapped round a thicker rope (A): a cow hitch with two turns on each side.
# Both ends come down the front in the middle; the turns work outwards; the bridge
# crosses in front of both ends.
#
# Check: each rope on its own is unknotted - a weak check. Compare with a picture.
#! expect_each unknot
#! radius A 1.2
#! radius B 0.8
''', d)

# =============================================================================
# Slipped knots
# =============================================================================
d = D()
d.rope([(0, 12), (24, 12), (24, 4), (12, 4), (12, 20), (18, 20), (18, -4), (20, -4), (20, 30)], ou="UOUUO")
save('slip_knot', '''
# SLIP KNOT. An overhand knot in which a bight of the SHORT end is pulled through
# instead of the end itself: pulling the short end (bottom) spills the knot.
#
# Check: the whole rope is unknotted (it pulls out), and cut at the tip of the bight one
# piece is an overhand (trefoil) while the other is a plain strand.
#! expect unknot
#! halves %s trefoil unknot
#! pin %s %s
#! tails A0=16 A1=6
''' % (d.cell(19, -4), d.cell(18, -4), d.cell(20, -4)), d)

d = D()
d.post((12, 0), (26, 0))
d.rope([(0, 12), (24, 12), (24, 4), (12, 4), (12, 20), (18, 20), (18, -4), (20, -4), (20, 30)], ou="UOUOUUO")
save('noose', '''
# NOOSE (running knot) round a spar. The same structure as slip_knot.txt with the ends
# swapped over: here the bight is made from the STANDING part (the long end, bottom),
# so a pull on it draws the loop tight round the spar.
#
# Check: as for the slip knot.
#! expect unknot
#! halves %s trefoil unknot
#! post_radius 4
#! tails A0=6 A1=16
''' % d.cell(19, -4), d)

d = D()
d.post((20, 46), (44, 46))
d.rope([(0, -12), (24, -12), (24, -4), (12, -4), (12, -20), (18, -20), (18, 0), (16, 0), (16, 10), (22, 10),
        (22, 0), (20, 0), (20, -24), (38, -24), (38, 50), (26, 50), (26, 6), (12, 6), (12, 14), (32, 14),
        (32, 28), (20, 28), (20, 24), (30, 24), (30, 36), (20, 36), (20, 40), (34, 40), (34, 32), (16, 32)],
       ou="UOUUO" + "O" + "U" + "OU" + "O" + "OUOOUUO")
save('truckers_hitch', '''
# TRUCKER'S HITCH. From the anchor end (top left): a slipped overhand makes a loop in
# the standing part; the rope goes down round the hook (the spar), back up through the
# loop - which then works as a pulley - down again, and is made fast with two half
# hitches round the line.
#
# No knot-type prediction for the whole system. Its parts are the checked patterns of
# slip_knot.txt and two_half_hitches.txt.
''', d)

# two half hitches: the round-turn diagram with a single turn round the post
import draw_hitches
save('two_half_hitches', '''
# TWO HALF HITCHES. Once round the post, then two half hitches round the standing part,
# both made the same way (a clove hitch on the standing part).
#
# Check: with the post pulled out this is a granny knot.
#! post_radius 2.5
#! expect granny
''', draw_hitches.hitch_on_standing_part(False, 1))
