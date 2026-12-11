#!/usr/bin/env python3
"""ascii_knot.py - turn ASCII knot diagrams into OpenSCAD control-point data.

    python3 tools/ascii_knot.py knots/*.txt -o lib/knot_data.scad [--report]

Diagram notation (the over/under convention and end markers follow
https://github.com/johnhw/blender_knots, MIT licence; this is an independent
re-implementation):

  - | +        straight pieces and an undirected corner
  / \\         corners that reflect the direction of travel
  > < ^ v V    end of a rope (any of them; a digit 0-9 also works)
  P            end of a POST (a thick rope that never moves; use for spars/posts)
  (space)      nothing
  # ...        comment line (only at the start of a line)

A rope that runs into a cell drawn with the *other* orientation (a '-' rope
meeting a '|') passes UNDER that cell's rope and carries straight on:

            |                 the '|' rope is OVER, the '-' rope is under
        >---|---<

Output per rope: [name, is_post, cells [[x,y]..] (cell units, y up), keys
[[cell_index, zr, zp]..]]. At a crossing zr is +1 (over) / -1 (under) against another
rope, zp the same against the post. The OpenSCAD side scales them with the rope radius,
so the same data works for any size.
"""
import argparse, math, os, sys

ENDS = set("><^vV0123456789P")
H_OK = set("-+/\\") | ENDS      # characters a horizontal move may land on
V_OK = set("|+/\\") | ENDS
DIRS = {"R": (1, 0), "L": (-1, 0), "D": (0, 1), "U": (0, -1)}


class DiagramError(Exception):
    pass


def load(path):
    rows = [l.rstrip("\n").expandtabs(1) for l in open(path)
            if not l.lstrip().startswith("#")]
    w = max((len(r) for r in rows), default=0)
    return [r.ljust(w) for r in rows]


def ch(g, x, y):
    return g[y][x] if 0 <= y < len(g) and 0 <= x < len(g[0]) else " "


def find_ends(g):
    ends = []
    for y, row in enumerate(g):
        for x, c in enumerate(row):
            if c not in ENDS:
                continue
            nb = []
            for dn, (dx, dy) in DIRS.items():
                n = ch(g, x + dx, y + dy)
                ok = (n in H_OK - ENDS) if dx else (n in V_OK - ENDS)
                if n != " " and ok:
                    nb.append(dn)
            if len(nb) == 1:
                ends.append((x, y, nb[0]))
    return ends


def trace(g, start):
    """Follow one rope from an end cell. Returns cells [(x, y, kind)] with kind
    'own' (rope visible in this cell) or 'under' (rope hidden beneath the cell's
    own rope), and the far end cell."""
    x, y, dn = start
    d = DIRS[dn]
    cells = [(x, y, "own")]
    guard = 0
    while True:
        guard += 1
        if guard > 5000:
            raise DiagramError("runaway trace from %s" % (start,))
        nx, ny = x + d[0], y + d[1]
        c = ch(g, nx, ny)
        horiz = d[0] != 0
        if c == " ":
            raise DiagramError("rope runs off the diagram at (%d,%d) going %s" % (nx, ny, dn))
        if c in ENDS:
            cells.append((nx, ny, "own"))
            return cells, (nx, ny)
        if (c == "-" and horiz) or (c == "|" and not horiz):
            cells.append((nx, ny, "own"))
            x, y = nx, ny
        elif c in "-|":                       # perpendicular rope on top: go under
            x, y = nx, ny
            cells.append((x, y, "under"))
        elif c == "/":
            d = (-d[1], -d[0]); cells.append((nx, ny, "own")); x, y = nx, ny
        elif c == "\\":
            d = (d[1], d[0]); cells.append((nx, ny, "own")); x, y = nx, ny
        elif c == "+":
            cand = []
            for ndn, nd in DIRS.items():
                if nd == d or nd == (-d[0], -d[1]):
                    continue
                n2 = ch(g, nx + nd[0], ny + nd[1])
                straight = (n2 in H_OK) if nd[0] else (n2 in V_OK)
                crossing = (n2 == "|") if nd[0] else (n2 == "-")   # goes under at once
                if n2 != " " and (straight or crossing):
                    cand.append(nd)
            if len(cand) != 1:
                raise DiagramError("ambiguous '+' corner at (%d,%d): %d exits" % (nx, ny, len(cand)))
            d = cand[0]; cells.append((nx, ny, "own")); x, y = nx, ny
        else:
            raise DiagramError("unexpected %r at (%d,%d)" % (c, nx, ny))
        dn = [k for k, v in DIRS.items() if v == d][0]


def build(path):
    g = load(path)
    ends = find_ends(g)
    ropes, used = [], set()
    for e in ends:
        if (e[0], e[1]) in used:
            continue
        cells, far = trace(g, e)
        used.add((e[0], e[1])); used.add(far)
        ropes.append({"cells": cells, "post": ch(g, e[0], e[1]) == "P"})
    # cells owned by each rope -> crossings
    owner = {}
    for i, r in enumerate(ropes):
        for (x, y, k) in r["cells"]:
            if k == "own":
                owner[(x, y)] = i
    leftover = [(x, y) for y, row in enumerate(g) for x, c in enumerate(row)
                if c != " " and (x, y) not in owner]
    if leftover:
        raise DiagramError("%s: characters not part of any rope: %s" % (path, leftover[:6]))
    return g, ropes, owner


def smooth(frac):                              # cosine ease 0..1
    return 0.5 - 0.5 * math.cos(math.pi * frac)


def z_profile(ri, ropes, owner):
    """z components per cell of rope `ri`: keys at crossings, eased between."""
    rope = ropes[ri]
    n = len(rope["cells"])
    under_at = {}
    for j, r2 in enumerate(ropes):
        for (x, y, k) in r2["cells"]:
            if k == "under":
                under_at.setdefault((x, y), []).append(j)
    keys = []                                  # (index, zr, zp)
    if not rope["post"]:                       # the post never moves
        for idx, (x, y, k) in enumerate(rope["cells"]):
            if k == "under":
                sign, partner = -1, owner[(x, y)]
            elif (x, y) in under_at:
                sign, partner = +1, under_at[(x, y)][0]
            else:
                continue
            post = ropes[partner]["post"]
            keys.append((idx, 0 if post else sign, sign if post else 0))
    out = []
    for idx in range(n):
        if not keys:
            out.append((0.0, 0.0)); continue
        prev = max((k for k in keys if k[0] <= idx), default=None, key=lambda k: k[0])
        nxt = min((k for k in keys if k[0] >= idx), default=None, key=lambda k: k[0])
        if prev is None:
            out.append((nxt[1], nxt[2]))
        elif nxt is None or nxt[0] == prev[0]:
            out.append((prev[1], prev[2]))
        else:
            f = smooth((idx - prev[0]) / (nxt[0] - prev[0]))
            out.append((prev[1] + (nxt[1] - prev[1]) * f, prev[2] + (nxt[2] - prev[2]) * f))
    return out, keys


def names(ropes):
    out, i = [], 0
    for r in ropes:
        if r["post"]:
            out.append("post")
        else:
            out.append(chr(ord("A") + i)); i += 1
    return out


def fmt(v):
    return ("%.3f" % v).rstrip("0").rstrip(".") if v else "0"


def emit(name, g, ropes, owner, report):
    nm = names(ropes)
    h = len(g)
    lines = ["KNOT_%s = [" % name]
    for ri, (r, n) in enumerate(zip(ropes, nm)):
        _, keys = z_profile(ri, ropes, owner)
        pts = ",".join("[%d,%d]" % (x, h - 1 - y) for (x, y, _) in r["cells"])
        ks = ",".join("[%d,%d,%d]" % k for k in keys)
        lines.append('  ["%s", %s, [%s], [%s]],' % (n, "true" if r["post"] else "false", pts, ks))
        if report:
            ov = sum(1 for k in keys if k[1] > 0 or k[2] > 0)
            un = sum(1 for k in keys if k[1] < 0 or k[2] < 0)
            print("  %-4s %3d cells, over %d, under %d%s" %
                  (n, len(r["cells"]), ov, un, "  (post)" if r["post"] else ""))
    lines.append("];")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    blocks = ["// GENERATED by tools/ascii_knot.py from knots/*.txt - do not edit by hand.",
              "// Each rope: [name, is_post, [[x,y]...], [[cell_index, z_rope_level, z_post_level]...]] in cell units."]
    for f in a.files:
        name = os.path.splitext(os.path.basename(f))[0]
        if a.report:
            print(name)
        try:
            g, ropes, owner = build(f)
        except DiagramError as e:
            sys.exit("%s: %s" % (f, e))
        blocks.append(emit(name, g, ropes, owner, a.report))
    open(a.out, "w").write("\n".join(blocks) + "\n")


if __name__ == "__main__":
    main()
