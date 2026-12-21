"""Generowanie rysunków TikZ: sieć Petriego oraz graf osiągalności/pokrycia."""
import math
from petri import OMEGA

HEADER = r"""\begin{tikzpicture}[
  x=NSCALEcm,y=NSCALEcm,every node/.style={font=\scriptsize},
  place/.style={circle,draw,minimum size=7mm,inner sep=0pt,thick},
  trans/.style={rectangle,draw,fill=black,minimum width=1.6mm,minimum height=7mm,inner sep=0pt},
  arc/.style={-{Latex[length=2mm]},semithick}]
"""


def mark_fmt(m):
    return "(" + ",".join(r"\omega" if x == OMEGA else str(x) for x in m) + ")"


def _tokens(n):
    if n == 0:
        return ""
    if n <= 3:
        return f",tokens={n}"
    return ""


def net_tikz(spec, m0=None):
    net = spec.net
    m0 = m0 or net.m0
    out = [HEADER.replace('NSCALE', str(spec.nscale))]
    for i, pid in enumerate(net.places):
        _, desc, x, y, pos = spec.pdesc[pid]
        lab = rf"\textbf{{{pid}}}" + (rf"\\{desc}" if desc else "")
        n = m0[i]
        tok = "" if n <= 3 else ""
        style = "place,tokens=%d" % n if 0 < n <= 3 else "place"
        content = str(n) if n > 3 else ""
        out.append(rf"\node[{style},label={{[align=center,inner sep=1pt]{pos}:{lab}}}] "
                   rf"({pid}) at ({x:.2f},{y:.2f}) {{{content}}};")
    for tid in net.transitions:
        _, desc, x, y, rot, pos = spec.tdesc[tid]
        lab = rf"\textbf{{{tid}}}" + (rf"\\{desc}" if desc else "")
        out.append(rf"\node[trans,rotate={rot}] ({tid}) at ({x:.2f},{y:.2f}) {{}};")
        r = math.radians(rot)
        bar = (-math.sin(r), math.cos(r))
        d = {"above": (0, 1), "below": (0, -1), "left": (-1, 0), "right": (1, 0)}[pos]
        anchor = {"above": "south", "below": "north", "left": "east", "right": "west"}[pos]
        c = abs(bar[0] * d[0] + bar[1] * d[1])
        gap = 0.1 + 0.35 * c + 0.08 * (1 - c)
        out.append(rf"\node[align=center,inner sep=1pt,anchor={anchor}] at "
                   rf"({x + d[0] * gap:.2f},{y + d[1] * gap:.2f}) {{{lab}}};")
    for i, pid in enumerate(net.places):
        for j, tid in enumerate(net.transitions):
            for a, b, w, forward in ((pid, tid, net.pre[i][j], True),
                                     (tid, pid, net.post[i][j], False)):
                if w == 0:
                    continue
                other = net.post[i][j] if forward else net.pre[i][j]
                bend = spec.bends.get((a, b), "")
                if not bend and other:
                    bend = "bend left=18"
                opt = ",".join(x for x in ["arc", bend] if x)
                lab = f" node[midway,fill=white,inner sep=1pt]{{{w}}}" if w > 1 else ""
                out.append(rf"\draw[{opt}] ({a}) to{lab} ({b});")
    out.append(r"\end{tikzpicture}")
    return "\n".join(out)


def _layered(g, dx, dy):
    """Układ warstwowy (BFS), w warstwie kolejność z heurystyki barycentrycznej."""
    n = len(g.nodes)
    depth = [None] * n
    depth[0] = 0
    order = [0]
    for v in order:
        for _, w in g.out[v]:
            if depth[w] is None:
                depth[w] = depth[v] + 1
                order.append(w)
    layers = {}
    for v in order:
        layers.setdefault(depth[v], []).append(v)
    pos = {}
    for d, vs in layers.items():
        for k, v in enumerate(vs):
            pos[v] = float(k)
    nb = {v: set() for v in range(n)}
    for s, _, d in g.edges:
        if s != d:
            nb[s].add(d)
            nb[d].add(s)
    for _ in range(6):
        for d in sorted(layers):
            vs = layers[d]

            def bary(v):
                ns = [pos[w] for w in nb[v] if abs(depth[w] - d) == 1]
                return sum(ns) / len(ns) if ns else pos[v]
            vs.sort(key=bary)
            for k, v in enumerate(vs):
                pos[v] = float(k)
    xy = {}
    for d, vs in layers.items():
        for k, v in enumerate(vs):
            xy[v] = ((k - (len(vs) - 1) / 2) * dx, -d * dy)
    return xy


def _hits(p, q, xy, skip, w=2.1, h=1.0):
    """Czy odcinek p-q przechodzi przez prostokąt innego węzła."""
    for v, (x, y) in xy.items():
        if v in skip:
            continue
        for k in range(1, 20):
            t = k / 20
            px, py = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            if abs(px - x) < w / 2 and abs(py - y) < h / 2:
                return True
    return False


def graph_tikz(g, net, pos=None, dead=(), bends=None, dx=2.6, dy=1.9,
               node_w="19mm"):
    """Rysuje graf znakowań: numer + znakowanie, czerwone = martwe,
    gruby obrys = znakowanie początkowe. pos: {węzeł: (x, y)} lub układ BFS."""
    xy = pos or _layered(g, dx, dy)
    bends = bends or {}
    out = [r"\begin{tikzpicture}[",
           r"  every node/.style={font=\scriptsize},",
           rf"  st/.style={{rectangle,rounded corners=2pt,draw,minimum width={node_w},minimum height=8mm,inner sep=1pt,align=center,fill=blue!8}},",
           r"  dead/.style={fill=red!25},",
           r"  init/.style={very thick},",
           r"  ed/.style={-{Latex[length=1.8mm]},thin}]"]
    for v, m in enumerate(g.nodes):
        st = "st" + (",dead" if v in dead else "") + (",init" if v == 0 else "")
        x, y = xy[v]
        out.append(rf"\node[{st}] (s{v}) at ({x:.2f},{y:.2f}) "
                   rf"{{\textbf{{S$_{{{v}}}$}}\\${mark_fmt(m)}$}};")
    pairs = {}
    for s, j, d in g.edges:
        pairs.setdefault((s, d), []).append(j)
    for (s, d), js in pairs.items():
        lab = ",".join(net.transitions[j] for j in js)
        if s == d:
            out.append(rf"\draw[ed] (s{s}) to[loop right,looseness=6] node[right,inner sep=1pt]{{{lab}}} (s{s});")
            continue
        bend = bends.get((s, d))
        if bend is None:
            if (d, s) in pairs:
                bend = "bend left=24"
            elif _hits(xy[s], xy[d], xy, {s, d}):
                bend = "bend left=30"
            else:
                bend = ""
        opt = ",".join(x for x in ["ed", bend] if x)
        big = bend.startswith("bend") and int(bend.split("=")[1]) >= 45
        at = "pos=0.22" if big else "midway"
        out.append(rf"\draw[{opt}] (s{s}) to node[{at},fill=white,inner sep=1pt]{{{lab}}} (s{d});")
    out.append(r"\end{tikzpicture}")
    return "\n".join(out)
