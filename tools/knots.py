#!/usr/bin/env python3
"""knots.py - ASCII knot diagrams -> verified, relaxed 3D rope paths for OpenSCAD.

    python3 tools/knots.py build knots/*.txt -o lib/knot_data.scad

For every diagram this
  1. parses the drawing into ropes (and rigid posts),
  2. lifts it to 3D (over = +z, under = -z),
  3. computes knot invariants (Kauffman bracket / Jones polynomial) and checks
     them against the `#! expect` line, if the diagram has one,
  4. relaxes the boxy lift into smooth rope curves (tension + no-overlap),
  5. re-computes the invariants (must be unchanged) and the clearances,
  6. writes the paths, in units of the rope radius, to an OpenSCAD data file.

Diagram notation (over/under convention as in github.com/johnhw/blender_knots,
MIT licence; independent implementation):

  - |          rope
  + / \\        corners ('+' = find the only way on; '/' '\\' reflect the heading)
  > < ^ v V    a rope end (digits work too)
  P            end of a rigid POST (spar, stake, log) drawn as a straight line
  # text       comment            #! key value   directive (see below)

A rope that runs into a cell drawn with the other orientation passes UNDER it:

            |          the '|' rope is over,
        >---|---<      the '-' rope goes under and carries straight on.

Directives:
  #! post_radius 2.5         post radius, in rope radii (default 2.5)
  #! tail 9                  length of free end kept beyond the knot, in rope radii
  #! radius A 0.8            radius of one rope, relative to the others
  #! pin 6,5 44,3            cells (col,row from top-left) held still while relaxing
  #! relax 600               relaxation steps (default 500; 0 = keep the boxy lift)
  #! speed 3                 smoothing passes per collision pass: long slack ropes
                             pull snug sooner (the invariant check still guards it)
  #! expect trefoil          knot type of the ropes with the posts removed and every
                             rope end carried away behind the diagram
  #! join A0-B0 A1-B1        for `expect`: which rope ends are joined (0 = first end
                             in reading order, 1 = the other); default each rope to itself
  #! expect_each trefoil     knot type of every rope on its own (the others removed)
  #! halves 6,5 trefoil unknot   cut rope at this cell (the tip of a loop): the knot
                             types of the two pieces, in either order
  #! tails A0=16 A1=6        free-end length per rope end, overriding `tail`
"""
import argparse, math, os, sys
import numpy as np

# ----------------------------------------------------------------------------
# 1. parsing
# ----------------------------------------------------------------------------
ENDS = set("><^vV0123456789P")
LINE_H = set("-+/\\")
LINE_V = set("|+/\\")
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]          # y grows downwards in the text


class DiagramError(Exception):
    pass


def read_diagram(path):
    rows, directives = [], []
    for l in open(path):
        l = l.rstrip("\n").expandtabs(1)
        if l.startswith("#!"):
            parts = l[2:].split()
            if parts:
                directives.append((parts[0], parts[1:]))
        elif l.lstrip().startswith("#"):
            continue
        else:
            rows.append(l)
    w = max((len(r) for r in rows), default=0)
    return [r.ljust(w) for r in rows], directives


def _ch(g, x, y):
    return g[y][x] if 0 <= y < len(g) and 0 <= x < len(g[0]) else " "


def _find_ends(g):
    ends = []
    for y, row in enumerate(g):
        for x, c in enumerate(row):
            if c not in ENDS:
                continue
            nb = [d for d in DIRS
                  if _ch(g, x + d[0], y + d[1]) in (LINE_H if d[0] else LINE_V)]
            if len(nb) != 1:
                raise DiagramError("end marker %r at col %d row %d must touch exactly one "
                                   "rope cell (touches %d)" % (c, x, y, len(nb)))
            ends.append((x, y, nb[0]))
    return ends


def _trace(g, start):
    x, y, d = start
    cells = [(x, y, "own")]
    for _ in range(100000):
        nx, ny = x + d[0], y + d[1]
        c = _ch(g, nx, ny)
        horiz = d[0] != 0
        if c == " ":
            raise DiagramError("rope runs off into blank space at col %d row %d" % (nx, ny))
        if c in ENDS:
            cells.append((nx, ny, "own"))
            return cells
        if (c == "-" and horiz) or (c == "|" and not horiz):
            cells.append((nx, ny, "own"))
        elif c in "-|":
            cells.append((nx, ny, "under"))
        elif c == "/":
            d = (-d[1], -d[0]); cells.append((nx, ny, "own"))
        elif c == "\\":
            d = (d[1], d[0]); cells.append((nx, ny, "own"))
        elif c == "+":
            cand = []
            for nd in DIRS:
                if nd == d or nd == (-d[0], -d[1]):
                    continue
                n2 = _ch(g, nx + nd[0], ny + nd[1])
                if n2 == " ":
                    continue
                if n2 in (LINE_H if nd[0] else LINE_V) or n2 in ENDS or n2 in "-|":
                    cand.append(nd)
            if len(cand) != 1:
                raise DiagramError("'+' at col %d row %d has %d ways on; use '/' or '\\'"
                                   % (nx, ny, len(cand)))
            d = cand[0]; cells.append((nx, ny, "own"))
        else:
            raise DiagramError("unexpected %r at col %d row %d" % (c, nx, ny))
        x, y = nx, ny
    raise DiagramError("runaway rope from %s" % (start,))


def parse(path):
    g, directives = read_diagram(path)
    ropes, used = [], set()
    for e in _find_ends(g):
        if (e[0], e[1]) in used:
            continue
        cells = _trace(g, e)
        used.add((e[0], e[1])); used.add(cells[-1][:2])
        ropes.append({"cells": cells, "post": _ch(g, e[0], e[1]) == "P"})
    owner, under_at = {}, {}
    for i, r in enumerate(ropes):
        for (x, y, k) in r["cells"]:
            if k == "own":
                if (x, y) in owner:
                    raise DiagramError("cell col %d row %d is used twice" % (x, y))
                owner[(x, y)] = i
            else:
                under_at.setdefault((x, y), []).append(i)
    stray = [(x, y) for y, row in enumerate(g) for x, c in enumerate(row)
             if c != " " and (x, y) not in owner]
    if stray:
        raise DiagramError("characters that belong to no rope at (col,row) %s" % stray[:6])
    n = 0
    for r in ropes:
        if r["post"]:
            r["name"] = "post"
        else:
            r["name"] = chr(ord("A") + n); n += 1
        r["radius"] = 1.0
        r["keys"] = []                                   # (cell index, +1 over / -1 under)
        for idx, (x, y, k) in enumerate(r["cells"]):
            if k == "under":
                r["keys"].append((idx, -1))
            elif (x, y) in under_at:
                r["keys"].append((idx, +1))
    posts = [r for r in ropes if r["post"]]
    for i, r in enumerate(posts):
        if len(posts) > 1:
            r["name"] = "post%d" % (i + 1)
    k = {"name": os.path.splitext(os.path.basename(path))[0], "rows": len(g),
         "ropes": ropes, "post_radius": 2.5, "relax": 500, "tail": 9.0, "expect": None,
         "join": None, "pins": [],
         "expect_each": None, "speed": 1, "halves": [], "tails": {}}
    for key, args in directives:
        if key == "post_radius":
            k["post_radius"] = float(args[0])
        elif key == "radius":
            for r in ropes:
                if r["name"] == args[0]:
                    r["radius"] = float(args[1])
        elif key == "relax":
            k["relax"] = int(args[0])
        elif key == "speed":
            k["speed"] = int(args[0])
        elif key == "tail":
            k["tail"] = float(args[0])
        elif key == "expect":
            k["expect"] = args[0]
        elif key == "join":
            k["join"] = [tuple(a.split("-")) for a in args]
        elif key == "expect_each":
            k["expect_each"] = args[0]
        elif key == "halves":
            k["halves"].append((tuple(int(v) for v in args[0].split(",")), sorted(args[1:3])))
        elif key == "tails":
            for a in args:
                e, v = a.split("=")
                k["tails"][(e[:-1], int(e[-1]))] = float(v)
        elif key == "pin":
            k["pins"] += [tuple(int(v) for v in a.split(",")) for a in args]
        else:
            raise DiagramError("unknown directive #! %s" % key)
    for r in posts:
        r["radius"] = k["post_radius"]
    return k


# ----------------------------------------------------------------------------
# 2. lifting to 3D   (units: rope radius = 1)
# ----------------------------------------------------------------------------
CELL = 4.0          # one text cell
LEVEL = 1.1         # over/under height: crossing strands are 2.2 apart
GAP = 0.2           # clearance kept between rope surfaces


def _catmull(ctrl, steps):
    P = np.vstack([2 * ctrl[0] - ctrl[1], ctrl, 2 * ctrl[-1] - ctrl[-2]])
    out = []
    for i in range(len(ctrl) - 1):
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        for s in range(steps):
            t = s / steps
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(ctrl[-1])
    return np.array(out)


def _zlevel(keys, t, hw=0.3):
    if not keys:
        return 0.0
    prev = [k for k in keys if k[0] <= t]
    nxt = [k for k in keys if k[0] >= t]
    if not prev:
        return float(nxt[0][1])
    if not nxt:
        return float(prev[-1][1])
    p, n = prev[-1], nxt[0]
    if t - p[0] <= hw or p[0] == n[0]:
        return float(p[1])
    if n[0] - t <= hw:
        return float(n[1])
    f = (t - p[0] - hw) / (n[0] - p[0] - 2 * hw)
    f = 0.5 - 0.5 * math.cos(math.pi * min(1.0, max(0.0, f)))
    return p[1] + (n[1] - p[1]) * f


def resample(P, spacing, anchors=None):
    """Uniform re-spacing; anchor points (always incl. both ends) stay where they are."""
    anchors = sorted(set((anchors or []) + [0, len(P) - 1]))
    out, new_anchors = [], []
    for a, b in zip(anchors[:-1], anchors[1:]):
        seg = P[a:b + 1]
        d = np.linalg.norm(np.diff(seg, axis=0), axis=1)
        s = np.concatenate([[0], np.cumsum(d)])
        n = max(1, int(round(s[-1] / spacing)))
        t = np.linspace(0, s[-1], n + 1)
        q = np.stack([np.interp(t, s, seg[:, j]) for j in range(3)], axis=1)
        new_anchors.append(len(out))
        out.extend(q[:-1])
    new_anchors.append(len(out))
    out.append(P[-1])
    return np.array(out), new_anchors


def lift(k, spacing=0.5, steps=8):
    """-> list of curves: dict(name, post, radius, P (n,3), anchors [idx])."""
    H = k["rows"]
    curves = []
    for r in k["ropes"]:
        xy = np.array([[x * CELL, (H - 1 - y) * CELL] for (x, y, _) in r["cells"]], float)
        if r["post"]:
            P = np.array([[xy[0][0], xy[0][1], 0.0], [xy[-1][0], xy[-1][1], 0.0]])
            curves.append({"name": r["name"], "post": True, "radius": r["radius"],
                           "P": P, "anchors": [0, 1]})
            continue
        C = _catmull(xy, steps)
        z = np.array([_zlevel(r["keys"], m / steps) * LEVEL for m in range(len(C))])
        P = np.column_stack([C, z])
        anchors = [0, len(P) - 1]
        for (px, py) in k["pins"]:
            for idx, (x, y, _) in enumerate(r["cells"]):
                if (x, y) == (px, py):
                    anchors.append(idx * steps)
        P, anchors = resample(P, spacing, anchors)
        curves.append({"name": r["name"], "post": False, "radius": r["radius"],
                       "P": P, "anchors": anchors})
    return curves


# ----------------------------------------------------------------------------
# 3. relaxation: tension (curve shortening) under a no-overlap constraint
# ----------------------------------------------------------------------------
def _collide(ropes, posts, post_r, spacing, gap, passes=3):
    for _ in range(passes):
        pos = np.vstack([c["P"] for c in ropes])
        rad = np.concatenate([np.full(len(c["P"]), c["radius"]) for c in ropes])
        rid = np.concatenate([np.full(len(c["P"]), i) for i, c in enumerate(ropes)])
        idx = np.concatenate([np.arange(len(c["P"])) for c in ropes])
        fixed = np.zeros(len(pos), bool)
        off = 0
        for c in ropes:
            fixed[[off + a for a in c["anchors"]]] = True
            off += len(c["P"])
        cut = np.ceil(3.1 * rad / spacing)
        sq = (pos ** 2).sum(1)
        d2 = sq[:, None] + sq[None, :] - 2 * pos @ pos.T
        D = rad[:, None] + rad[None, :] + gap
        bad = d2 < D ** 2
        bad &= (rid[:, None] != rid[None, :]) | (np.abs(idx[:, None] - idx[None, :]) > cut[:, None])
        bad = np.triu(bad, 1)
        I, J = np.nonzero(bad)
        if len(I):
            diff = pos[I] - pos[J]
            d = np.maximum(np.linalg.norm(diff, axis=1), 1e-9)
            push = ((D[I, J] - d) / d)[:, None] * diff
            wi = np.where(fixed[I], 0.0, np.where(fixed[J], 1.0, 0.5))
            wj = np.where(fixed[J], 0.0, np.where(fixed[I], 1.0, 0.5))
            disp = np.zeros_like(pos); cnt = np.zeros(len(pos))
            np.add.at(disp, I, push * wi[:, None]); np.add.at(cnt, I, 1)
            np.add.at(disp, J, -push * wj[:, None]); np.add.at(cnt, J, 1)
            pos += disp / np.maximum(cnt, 1)[:, None]
        for p, pr in zip(posts, post_r):
            a, b = p["P"][0], p["P"][1]
            u = (b - a) / np.linalg.norm(b - a)
            w = pos - a
            t = w @ u
            perp = w - t[:, None] * u
            dist = np.maximum(np.linalg.norm(perp, axis=1), 1e-9)
            need = pr + rad + gap
            m = (dist < need) & (t > -need) & (t < np.linalg.norm(b - a) + need) & ~fixed
            pos[m] += perp[m] / dist[m, None] * (need[m] - dist[m])[:, None]
        off = 0
        for c in ropes:
            c["P"] = pos[off:off + len(c["P"])].copy()
            off += len(c["P"])


def relax(curves, iters, gap=GAP, coarse=1.0, fine=0.4, log=None, speed=1):
    ropes = [c for c in curves if not c["post"]]
    posts = [c for c in curves if c["post"]]
    target = [p["radius"] for p in posts]
    post_r = [min(0.05, t) for t in target]
    for c in ropes:
        c["P"], c["anchors"] = resample(c["P"], coarse, c["anchors"])

    def smooth(a):
        for c in ropes:
            P = c["P"]
            keep = P[c["anchors"]].copy()
            P[1:-1] += a * (0.5 * (P[:-2] + P[2:]) - P[1:-1])
            P[c["anchors"]] = keep

    grow = max(1, int(max(target, default=0) / 0.02))
    for it in range(max(iters, grow if posts else 0)):
        if it < iters:
            for _ in range(speed):
                smooth(0.5)
        post_r = [min(t, r + 0.02) for t, r in zip(target, post_r)]
        _collide(ropes, posts, post_r, coarse, gap)
        if it % 4 == 3:
            for c in ropes:
                c["P"], c["anchors"] = resample(c["P"], coarse, c["anchors"])
    for c in ropes:                                      # refine
        c["P"], c["anchors"] = resample(c["P"], fine, c["anchors"])
    for it in range(60):
        smooth(0.3)
        _collide(ropes, posts, target, fine, gap, passes=2)
    for it in range(40):
        _collide(ropes, posts, target, fine, gap + 0.02, passes=1)
    return curves


def clearance(curves):
    """Smallest surface-to-surface gaps: (rope/rope incl. self, rope/post)."""
    ropes = [c for c in curves if not c["post"]]
    posts = [c for c in curves if c["post"]]
    fine = []
    for c in ropes:
        P, _ = resample(c["P"], 0.15)
        fine.append(P)
    best_rr, best_rp = 1e9, 1e9
    for i, A in enumerate(fine):
        for j in range(i, len(fine)):
            B = fine[j]
            ra, rb = ropes[i]["radius"], ropes[j]["radius"]
            for s in range(0, len(A), 400):
                a = A[s:s + 400]
                d = np.sqrt(np.maximum(((a[:, None, :] - B[None, :, :]) ** 2).sum(2), 0))
                if i == j:
                    ia = np.arange(s, s + len(a))[:, None]; ib = np.arange(len(B))[None, :]
                    d[np.abs(ia - ib) * 0.15 <= 3.6 * ra] = 1e9
                best_rr = min(best_rr, d.min() - ra - rb)
        for p in posts:
            a, b = p["P"]
            u = (b - a) / np.linalg.norm(b - a)
            w = A - a; t = np.clip(w @ u, 0, np.linalg.norm(b - a))
            d = np.linalg.norm(w - t[:, None] * u, axis=1)
            best_rp = min(best_rp, d.min() - ropes[i]["radius"] - p["radius"])
    return best_rr, best_rp


# ----------------------------------------------------------------------------
# 4. knot invariants (Kauffman bracket by a state sum over the planar diagram)
# ----------------------------------------------------------------------------
def _padd(a, b, k=1):
    for e, c in b.items():
        v = a.get(e, 0) + k * c
        if v:
            a[e] = v
        else:
            a.pop(e, None)
    return a


def _pmul(a, b):
    out = {}
    for e1, c1 in a.items():
        for e2, c2 in b.items():
            out[e1 + e2] = out.get(e1 + e2, 0) + c1 * c2
    return {e: c for e, c in out.items() if c}


DELTA = {2: -1, -2: -1}


def _pdiv_delta(a):
    a, q = dict(a), {}
    while a:
        e = max(a)
        c = -a[e]
        q[e - 2] = c
        _padd(a, {e: -c, e - 4: -c}, -1)
        if len(q) > 10000:
            raise ArithmeticError("bracket not divisible by delta")
    return q


def _ppow(a, n):
    out = {0: 1}
    for _ in range(n):
        out = _pmul(out, a)
    return out


def _mono(e, sign=1):
    return {e: sign}


def _crossings(loops, shear=(0.0137, 0.0071)):
    """Project closed 3D polylines along (almost) -z and list the crossings."""
    seg_a, seg_b, comp, sidx = [], [], [], []
    for c, L in enumerate(loops):
        n = len(L)
        for i in range(n):
            seg_a.append(L[i]); seg_b.append(L[(i + 1) % n]); comp.append(c); sidx.append(i)
    A = np.array(seg_a); B = np.array(seg_b); comp = np.array(comp); sidx = np.array(sidx)
    nseg = np.array([len(L) for L in loops])[comp]
    a2 = A[:, :2] + np.outer(A[:, 2], shear); b2 = B[:, :2] + np.outer(B[:, 2], shear)
    r = b2 - a2
    out = []
    M = len(A)
    for s in range(0, M, 500):
        e = min(M, s + 500)
        qp = a2[None, :, :] - a2[s:e, None, :]                      # (m, M, 2)
        rxs = r[s:e, None, 0] * r[None, :, 1] - r[s:e, None, 1] * r[None, :, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (qp[..., 0] * r[None, :, 1] - qp[..., 1] * r[None, :, 0]) / rxs
            u = (qp[..., 0] * r[s:e, None, 1] - qp[..., 1] * r[s:e, None, 0]) / rxs
        hit = (np.abs(rxs) > 1e-12) & (t > 0) & (t <= 1) & (u > 0) & (u <= 1)
        I, J = np.nonzero(hit)
        for i, j in zip(I + s, J):
            if j <= i:
                continue
            if comp[i] == comp[j]:
                dd = abs(sidx[i] - sidx[j])
                if dd <= 1 or dd >= nseg[i] - 1:
                    continue
            ti, uj = t[i - s, j], u[i - s, j]
            zi = A[i, 2] + ti * (B[i, 2] - A[i, 2]); zj = A[j, 2] + uj * (B[j, 2] - A[j, 2])
            if abs(zi - zj) < 1e-6:
                raise ArithmeticError("strands touch in projection")
            pt = a2[i] + ti * r[i]
            over, under = ((i, ti), (j, uj)) if zi > zj else ((j, uj), (i, ti))
            out.append({"x": pt[0], "over": over, "under": under,
                        "do": r[over[0]], "du": r[under[0]],
                        "self": comp[i] == comp[j]})
    return out, comp, sidx


def bracket(loops):
    """-> (Kauffman bracket <D> as {exponent of A: coeff}, writhe, self-writhe, n crossings)."""
    X, comp, sidx = _crossings(loops)
    visits = {}                                   # component -> list of (pos, crossing, role)
    for ci, x in enumerate(X):
        for role in ("over", "under"):
            s, t = x[role]
            visits.setdefault(comp[s], []).append((sidx[s] + t, ci, role))
    edge, n_edges = {}, 0                         # (crossing, role, 'in'/'out') -> edge id
    for c, v in visits.items():
        v.sort()
        ids = list(range(n_edges, n_edges + len(v))); n_edges += len(v)
        for m, (_, ci, role) in enumerate(v):
            edge[(ci, role, "in")] = ids[m]
            edge[(ci, role, "out")] = ids[(m + 1) % len(v)]
    free = len(loops) - len(visits)
    writhe = selfw = 0
    pd = []
    for ci, x in enumerate(X):
        o, u = x["do"], x["du"]
        s = 1 if (o[0] * u[1] - o[1] * u[0]) > 0 else -1
        writhe += s
        selfw += s if x["self"] else 0
        a, c = edge[(ci, "under", "in")], edge[(ci, "under", "out")]
        oi, oo = edge[(ci, "over", "in")], edge[(ci, "over", "out")]
        ccw = [a, oi, c, oo] if (u[0] * o[1] - u[1] * o[0]) > 0 else [a, oo, c, oi]
        pd.append((x["x"], ccw))
    pd.sort(key=lambda p: p[0])
    states = {(): {0: 1}}

    def join(m, p, q):                            # m: dict end -> partner; returns loops closed
        if p == q:
            return 1
        pp, qq = m.pop(p, None), m.pop(q, None)
        if pp == q:
            return 1
        if pp is not None:
            m.pop(pp, None)
        if qq is not None:
            m.pop(qq, None)
        x, y = (pp if pp is not None else p), (qq if qq is not None else q)
        m[x] = y; m[y] = x
        return 0

    for _, (i, j, k_, l) in pd:
        new = {}
        for key, poly in states.items():
            for pairs, e in ((((i, j), (k_, l)), 1), (((i, l), (j, k_)), -1)):
                m = dict(key)
                m.update({b: a for a, b in key})
                loops_closed = sum(join(m, p, q) for p, q in pairs)
                nk = tuple(sorted((a, b) for a, b in m.items() if a < b))
                term = _pmul(poly, _mono(e))
                if loops_closed:
                    term = _pmul(term, _ppow(DELTA, loops_closed))
                _padd(new.setdefault(nk, {}), term)
        states = {k: v for k, v in new.items() if v}
    Z = states.get((), {0: 1}) if X else {0: 1}
    if X:
        Z = _pdiv_delta(Z)
        Z = _pmul(Z, _ppow(DELTA, free))
    else:
        Z = _ppow(DELTA, len(loops) - 1)
    return Z, writhe, selfw, len(X)


_SMOOTH_SIGN = None


def _calibrate():
    """Find which writhe sign makes the bracket of a kinked unknot normalise to 1."""
    global _SMOOTH_SIGN
    t = np.linspace(0, 2 * np.pi, 200, endpoint=False)
    # a figure-of-eight shaped unknot: one crossing
    L = np.column_stack([np.sin(2 * t) * 10, np.sin(t) * 20, np.cos(t) * 2])
    Z, w, _, n = bracket([L])
    assert n == 1, n
    for sgn in (1, -1):
        if _pmul(Z, _ppow({3: -1}, 1) if sgn * w < 0 else {-3: -1}) == {0: 1}:
            _SMOOTH_SIGN = sgn
            return
    raise AssertionError("bracket calibration failed: %s w=%d" % (Z, w))


def _normalise(Z, w):
    """(-A^3)^(-w) <D>, with the sign convention found by _calibrate()."""
    if _SMOOTH_SIGN is None:
        _calibrate()
    w = w * _SMOOTH_SIGN
    f = {-3: -1} if w > 0 else {3: -1}
    return _pmul(Z, _ppow(f, abs(w)))


def jones(loop):
    """Jones polynomial of one closed curve as {exponent of t: coeff}."""
    Z, w, _, n = bracket([loop])
    f = _normalise(Z, w)
    assert all(e % 4 == 0 for e in f), f
    return {-e // 4: c for e, c in f.items()}, n


def link_signature(loops):
    """Invariant of an unoriented link: the bracket normalised by self-writhe only."""
    Z, _, sw, n = bracket(loops)
    return _normalise(Z, sw), n


def _mirror(v):
    return {-e: c for e, c in v.items()}


_TREFOIL = {1: 1, 3: 1, 4: -1}
_CINQUEFOIL = {2: 1, 4: 1, 5: -1, 6: 1, 7: -1}
KNOWN = {
    "unknot": [{0: 1}],
    "trefoil": [_TREFOIL],
    "figure8": [{2: 1, 1: -1, 0: 1, -1: -1, -2: 1}],
    "cinquefoil": [_CINQUEFOIL],
    "granny": [_pmul(_TREFOIL, _TREFOIL)],
    "square": [_pmul(_TREFOIL, _mirror(_TREFOIL))],
    "cinquefoil+trefoil": [_pmul(_CINQUEFOIL, _TREFOIL)],
    # 6_1 (stevedore): a clasp closed over 4 half-twists
    "stevedore": [{2: 1, 1: -1, 0: 2, -1: -2, -2: 1, -3: -1, -4: 1}],
    # what the published bowline diagram closes up to; used to tie sheet_bend.txt to it
    "bowline-closure": [{1: -1, 0: 2, -1: -1, -2: 2, -3: -1, -4: 1, -5: -1}],
    "8_18": [{4: 1, 3: -4, 2: 6, 1: -7, 0: 9, -1: -7, -2: 6, -3: -4, -4: 1}],
    "twist6": [   # a clasp closed over 6 half-twists: 8_1, or 7_2 if the twists run the other way
        {2: 1, 1: -1, 0: 2, -1: -2, -2: 2, -3: -2, -4: 1, -5: -1, -6: 1},
        {-1: 1, -2: -1, -3: 2, -4: -2, -5: 2, -6: -1, -7: 1, -8: -1}],
}


def identify(v):
    for name, polys in KNOWN.items():
        for p in polys:
            if v == p or v == _mirror(p):
                return name
    return None


def fmt_poly(v, var="t"):
    if not v:
        return "0"
    out = []
    for e in sorted(v, reverse=True):
        c = v[e]
        mag = "" if abs(c) == 1 and e != 0 else str(abs(c))
        out.append(("-" if c < 0 else "+") + mag + ("" if e == 0 else var if e == 1 else "%s^%d" % (var, e)))
    s = " ".join(out)
    return s[1:] if s.startswith("+") else s


def close_up(curves, join=None, include_posts=True, depth=2000.0):
    """Close every rope/post into a loop by carrying its ends away behind the diagram.

    join: [("A0","B0"), ...] to tie the ends of different ropes together instead."""
    comps = [c for c in curves if include_posts or not c["post"]]
    by = {c["name"]: c for c in comps}
    partner = {}
    for c in comps:
        partner[(c["name"], 0)] = (c["name"], 1)
        partner[(c["name"], 1)] = (c["name"], 0)
    joined = set()
    for a, b in (join or []):
        ea, eb = (a[:-1], int(a[-1])), (b[:-1], int(b[-1]))
        partner[ea] = eb; partner[eb] = ea
        joined |= {ea, eb}
    # ends whose own other end has been joined elsewhere: close them on each other
    loose = sorted(e for e in partner if e not in joined and (e[0], 1 - e[1]) in joined)
    if len(loose) not in (0, 2):
        raise DiagramError("join: say how to join the remaining ends %s" % loose)
    if loose:
        partner[loose[0]] = loose[1]; partner[loose[1]] = loose[0]
    depth_of, n = {}, 0
    for e in sorted(partner):
        if e not in depth_of:
            depth_of[e] = depth_of[partner[e]] = depth * (1 + 0.37 * n); n += 1

    def drop(e):
        P = by[e[0]]["P"]
        p, q = (P[0], P[1]) if e[1] == 0 else (P[-1], P[-2])
        d = (p - q); d = d / np.linalg.norm(d)
        return p + np.array([d[0] * 3, d[1] * 3, -depth_of[e]])

    loops, seen = [], set()
    for c in comps:
        if (c["name"], 0) in seen:
            continue
        pts, e = [], (c["name"], 0)
        while e not in seen:
            seen.add(e)
            P = by[e[0]]["P"]
            P = P if e[1] == 0 else P[::-1]
            pts.extend(P)
            far = (e[0], 1 - e[1]); seen.add(far)
            nxt = partner[far]
            pts.append(drop(far)); pts.append(drop(nxt))
            e = nxt
        loops.append(np.array(pts))
    return loops


# ----------------------------------------------------------------------------
# 5. build
# ----------------------------------------------------------------------------
def coarse_copy(curves, spacing=0.8):
    out = []
    for c in curves:
        d = dict(c)
        if not c["post"]:
            d["P"], _ = resample(c["P"], spacing)
        out.append(d)
    return out


def analyse(curves, k):
    """-> (signature of everything incl. posts, Jones/type of the ropes alone or None)."""
    sig, ncr = link_signature(close_up(coarse_copy(curves)))
    ropes_only = close_up(coarse_copy(curves), join=k["join"], include_posts=False)
    v = name = None
    if len(ropes_only) == 1:
        v, _ = jones(ropes_only[0])
        name = identify(v)
    return sig, ncr, v, name


def extra_checks(curves, k, log=print):
    """expect_each / halves: knot types of single ropes and of the two pieces of a rope
    cut at a loop tip. Raises DiagramError on a mismatch."""
    H = k["rows"]
    cc = coarse_copy(curves)
    if k["expect_each"]:
        for c in cc:
            if c["post"]:
                continue
            v, _ = jones(close_up([c])[0])
            nm = identify(v)
            log("   rope %s alone: %s" % (c["name"], nm or fmt_poly(v)))
            if nm != k["expect_each"]:
                raise DiagramError("%s: rope %s alone should be %s, is %s" % (
                    k["name"], c["name"], k["expect_each"], nm or fmt_poly(v)))
    for (cx, cy), want in k["halves"]:
        target = np.array([cx * CELL, (H - 1 - cy) * CELL])
        best = None
        for c in cc:
            if c["post"]:
                continue
            d = np.linalg.norm(c["P"][:, :2] - target, axis=1)
            if best is None or d.min() < best[0]:
                best = (d.min(), c, int(d.argmin()))
        if best is None or best[0] > CELL:
            raise DiagramError("%s: halves cell %d,%d is not on a rope" % (k["name"], cx, cy))
        _, c, i = best
        got = []
        for piece in (c["P"][:i + 1], c["P"][i:]):
            v, _ = jones(close_up([dict(c, P=piece)])[0])
            got.append(identify(v) or fmt_poly(v))
        log("   cut at the loop tip: the two pieces are %s and %s" % tuple(got))
        if sorted(got) != want:
            raise DiagramError("%s: pieces should be %s, are %s" % (k["name"], want, got))


def build_one(path, log=print):
    k = parse(path)
    curves = lift(k)
    sig0, ncr, v0, name0 = analyse(curves, k)
    ropes = [c["name"] for c in curves if not c["post"]]
    log("%s: ropes %s%s, %d crossings in the diagram" % (
        k["name"], "+".join(ropes), " + post" if any(c["post"] for c in curves) else "",
        sum(len(r["keys"]) for r in k["ropes"] if not r["post"]) // 2 +
        0))
    status = "no expectation"
    extra_checks(curves, k, log)
    if v0 is not None:
        log("   ropes alone, ends carried away: V(t) = %s  -> %s" % (fmt_poly(v0), name0 or "(not in table)"))
    if k["expect"]:
        if name0 != k["expect"]:
            raise DiagramError("%s: expected %s, diagram is %s (V = %s)" %
                               (k["name"], k["expect"], name0, fmt_poly(v0) if v0 else "-"))
        status = "matches " + k["expect"]
    if k["relax"] > 0:
        relax(curves, k["relax"], speed=k["speed"])
        sig1, _, v1, name1 = analyse(curves, k)
        if sig1 != sig0 or v1 != v0:
            raise DiagramError("%s: relaxation changed the knot (a strand passed through another)" % k["name"])
    rr, rp = clearance(curves)
    log("   after relaxing: invariants unchanged; smallest gap rope/rope %.2f r%s" % (
        rr, "" if rp > 1e8 else ", rope/post %.2f r" % rp))
    if rr < 0.1 or rp < 0.1:
        raise DiagramError("%s: ropes overlap after relaxation (gap %.2f / %.2f)" % (k["name"], rr, rp))
    trim_tails(curves, k["tail"], k["tails"])
    sig2, _, v2, _ = analyse(curves, k)
    if sig2 != sig0 or v2 != v0:
        raise DiagramError("%s: trimming the ends changed the knot" % k["name"])
    allp = np.vstack([c["P"] for c in curves if not c["post"]])
    centre = (allp.max(0) + allp.min(0)) / 2
    for c in curves:
        c["P"] = c["P"] - centre
    return k, curves, {"status": status, "type": name0, "jones": v0, "gap": rr, "gap_post": rp}


def trim_tails(curves, tail, tails=None, near=3.4):
    """Cut each free end back to `tail` beyond the last place the rope touches anything,
    and shorten posts to a little more than the rope's extent along them."""
    ropes = [c for c in curves if not c["post"]]
    posts = [c for c in curves if c["post"]]
    fine = [resample(c["P"], 0.25)[0] for c in ropes]
    for i, c in enumerate(ropes):
        P = fine[i]
        touch = np.zeros(len(P), bool)
        for j, Q in enumerate(fine):
            d = np.sqrt(((P[:, None, :] - Q[None, :, :]) ** 2).sum(2))
            if i == j:
                ia = np.arange(len(P))
                d[np.abs(ia[:, None] - ia[None, :]) * 0.25 < 8.0] = 1e9
            touch |= d.min(1) < near * (c["radius"] + ropes[j]["radius"]) / 2
        for p in posts:
            a, b = p["P"]
            u = (b - a) / np.linalg.norm(b - a)
            w = P - a
            d = np.linalg.norm(w - np.outer(w @ u, u), axis=1)
            touch |= d < p["radius"] + c["radius"] + 1.0
        idx = np.nonzero(touch)[0]
        if len(idx) == 0:
            continue
        tails = tails or {}
        n0 = int(round(tails.get((c["name"], c.get("flip", 0)), tail) / 0.25))
        n1 = int(round(tails.get((c["name"], 1 - c.get("flip", 0)), tail) / 0.25))
        c["P"] = P[max(0, idx[0] - n0): idx[-1] + n1 + 1]
        c["anchors"] = [0, len(c["P"]) - 1]
    if ropes:
        allp = np.vstack([c["P"] for c in ropes])
        for p in posts:
            a, b = p["P"]
            u = (b - a) / np.linalg.norm(b - a)
            t = (allp - a) @ u
            p["P"] = np.array([a + (t.min() - 6) * u, a + (t.max() + 6) * u])


def write_scad(results, out):
    L = ["// GENERATED by tools/knots.py from knots/*.txt - do not edit by hand.",
         "// Units: rope radius = 1. Each rope: [name, is_post, radius, [[x,y,z], ...]].",
         "// The diagram plane is XY; +Z is towards the viewer."]
    names = []
    for k, curves, info in results:
        names.append(k["name"])
        L.append("KNOT_%s = [" % k["name"])
        for c in curves:
            pts = ",".join("[%.3f,%.3f,%.3f]" % tuple(p) for p in c["P"])
            L.append('  ["%s", %s, %.3f, [%s]],' % (c["name"], "true" if c["post"] else "false",
                                                    c["radius"], pts))
        L.append("];")
    L.append("KNOT_NAMES = [%s];" % ", ".join('"%s"' % n for n in names))
    L.append("function knot_data(name) = %s undef;" % " ".join(
        'name == "%s" ? KNOT_%s :' % (n, n) for n in names))
    open(out, "w").write("\n".join(L) + "\n")


def _build_job(f):
    """One knot in a worker process: -> (result, log lines) or an error string."""
    import hashlib, pickle
    lines = []
    here = os.path.dirname(os.path.abspath(__file__))
    key = hashlib.sha1(open(f, "rb").read() + open(os.path.abspath(__file__), "rb").read()).hexdigest()
    cache = os.path.join(here, ".cache", os.path.basename(f) + "." + key[:16])
    if os.path.exists(cache):                 # same diagram, same tool: reuse the result
        return pickle.load(open(cache, "rb"))
    try:
        out = (build_one(f, log=lines.append), lines, None)
    except (DiagramError, ArithmeticError, AssertionError) as e:
        return None, lines, "%s: %s" % (f, e)
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    pickle.dump(out, open(cache, "wb"))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "check"])
    ap.add_argument("files", nargs="+")
    ap.add_argument("-o", "--out")
    ap.add_argument("-j", "--jobs", type=int, default=os.cpu_count() or 1)
    a = ap.parse_args()
    if a.cmd == "check":
        for f in a.files:
            try:
                k = parse(f)
                curves = lift(k)
                _, _, v, name = analyse(curves, k)
                print("%s: %s  %s" % (k["name"], name or "(not in table)", fmt_poly(v) if v else ""))
                extra_checks(curves, k)
            except (DiagramError, ArithmeticError, AssertionError) as e:
                sys.exit("%s: %s" % (f, e))
        return
    if not a.out:
        sys.exit("build needs -o")
    if a.jobs > 1 and len(a.files) > 1:
        import multiprocessing
        with multiprocessing.Pool(min(a.jobs, len(a.files))) as pool:
            done = pool.map(_build_job, a.files, chunksize=1)
    else:
        done = [_build_job(f) for f in a.files]
    results, failed = [], []
    for res, lines, err in done:
        print("\n".join(lines))
        if err:
            failed.append(err)
        else:
            results.append(res)
    if failed:
        sys.exit("\n".join(failed))
    write_scad(results, a.out)
    print("wrote %s (%d knots)" % (a.out, len(results)))


if __name__ == "__main__":
    main()
