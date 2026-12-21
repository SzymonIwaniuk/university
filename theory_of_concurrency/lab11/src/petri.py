"""Własny analizator sieci Petriego (tylko biblioteka standardowa).

Zawiera: definicję sieci i macierz incydencji, graf osiągalności (BFS),
graf pokrycia Karpa-Millera z symbolem omega, analizę własności
(ograniczoność, bezpieczeństwo, deadlock, żywotność, odwracalność)
oraz niezmienniki P i T algorytmem Farkasa.
"""
from collections import deque
from math import gcd, inf
from functools import reduce

OMEGA = inf  # symbol omega: dowolnie wiele znaczników


class Net:
    """Sieć miejsc i przejść z wagami łuków. Znakowanie to krotka liczb."""

    def __init__(self, name, places, transitions, pre, post, m0):
        self.name = name
        self.places = places            # lista identyfikatorów miejsc
        self.transitions = transitions  # lista identyfikatorów przejść
        self.m0 = tuple(m0)
        np_, nt = len(places), len(transitions)
        pi = {p: i for i, p in enumerate(places)}
        ti = {t: j for j, t in enumerate(transitions)}
        self.pre = [[0] * nt for _ in range(np_)]
        self.post = [[0] * nt for _ in range(np_)]
        for t, arcs in pre.items():
            for p, w in arcs.items():
                self.pre[pi[p]][ti[t]] = w
        for t, arcs in post.items():
            for p, w in arcs.items():
                self.post[pi[p]][ti[t]] = w
        # macierz incydencji C = Post - Pre (wiersze: miejsca, kolumny: przejścia)
        self.C = [[self.post[i][j] - self.pre[i][j] for j in range(nt)]
                  for i in range(np_)]

    @property
    def np(self):
        return len(self.places)

    @property
    def nt(self):
        return len(self.transitions)

    def enabled(self, m, j):
        return all(m[i] >= self.pre[i][j] for i in range(self.np))

    def fire(self, m, j):
        return tuple(m[i] - self.pre[i][j] + self.post[i][j]
                     for i in range(self.np))


class Graph:
    """Graf znakowań: węzły to znakowania, krawędzie (src, j, dst)."""

    def __init__(self):
        self.nodes = []      # znakowania
        self.index = {}      # znakowanie -> numer
        self.edges = []      # (src, j, dst)
        self.out = []        # lista krawędzi wychodzących (j, dst)
        self.truncated = False
        self.boundary = set()  # węzły, z których pominięto następniki

    def add(self, m):
        if m in self.index:
            return self.index[m], False
        self.index[m] = len(self.nodes)
        self.nodes.append(m)
        self.out.append([])
        return self.index[m], True

    def link(self, s, j, d):
        self.edges.append((s, j, d))
        self.out[s].append((j, d))


def reachability(net, cap=None, max_states=200000):
    """Graf osiągalności (BFS). cap: {indeks miejsca: max znaczników};
    znakowania przekraczające cap są pomijane (obcięcie nieskończonego grafu)."""
    g = Graph()
    g.add(net.m0)
    queue = deque([0])
    while queue:
        s = queue.popleft()
        m = g.nodes[s]
        for j in range(net.nt):
            if not net.enabled(m, j):
                continue
            m2 = net.fire(m, j)
            if cap and any(m2[i] > c for i, c in cap.items()):
                g.truncated = True
                g.boundary.add(s)
                continue
            d, new = g.add(m2)
            g.link(s, j, d)
            if new:
                if len(g.nodes) > max_states:
                    raise RuntimeError("zbyt wiele znakowań")
                queue.append(d)
    return g


def coverability(net):
    """Graf pokrycia Karpa-Millera: akceleracja do omega względem przodków
    w drzewie odkrywania, węzły o tym samym znakowaniu są scalane."""
    g = Graph()
    g.add(net.m0)
    parent = {0: None}
    queue = deque([0])
    while queue:
        s = queue.popleft()
        m = g.nodes[s]
        for j in range(net.nt):
            if not net.enabled(m, j):
                continue
            m2 = list(net.fire(m, j))
            # akceleracja: przodek a <= m2 (a != m2) => rosnące miejsca -> omega
            a = s
            while a is not None:
                anc = g.nodes[a]
                if all(anc[i] <= m2[i] for i in range(net.np)) and \
                        any(anc[i] < m2[i] for i in range(net.np)):
                    for i in range(net.np):
                        if anc[i] < m2[i]:
                            m2[i] = OMEGA
                a = parent[a]
            m2 = tuple(m2)
            d, new = g.add(m2)
            g.link(s, j, d)
            if new:
                parent[d] = s
                queue.append(d)
    return g


# ---------------------------------------------------------------- grafy

def sccs(g):
    """Silnie spójne składowe (Tarjan, iteracyjnie). Zwraca listę komp. i comp[v]."""
    n = len(g.nodes)
    idx = [None] * n
    low = [0] * n
    on = [False] * n
    comp = [None] * n
    stack, comps, counter = [], [], 0
    for r in range(n):
        if idx[r] is not None:
            continue
        work = [(r, 0)]
        while work:
            v, i = work.pop()
            if i == 0:
                idx[v] = low[v] = counter
                counter += 1
                stack.append(v)
                on[v] = True
            recurse = False
            while i < len(g.out[v]):
                w = g.out[v][i][1]
                i += 1
                if idx[w] is None:
                    work.append((v, i))
                    work.append((w, 0))
                    recurse = True
                    break
                elif on[w]:
                    low[v] = min(low[v], idx[w])
            if recurse:
                continue
            if low[v] == idx[v]:
                c = []
                while True:
                    w = stack.pop()
                    on[w] = False
                    comp[w] = len(comps)
                    c.append(w)
                    if w == v:
                        break
                comps.append(c)
            if work:
                u = work[-1][0]
                low[u] = min(low[u], low[v])
    return comps, comp


def reach_from(g, start):
    seen = {start}
    q = deque([start])
    while q:
        v = q.popleft()
        for _, w in g.out[v]:
            if w not in seen:
                seen.add(w)
                q.append(w)
    return seen


def shortest_path(g, target_pred):
    """Najkrótsza sekwencja przejść z M0 do węzła spełniającego target_pred."""
    prev = {0: None}
    q = deque([0])
    while q:
        v = q.popleft()
        if target_pred(v):
            seq = []
            while prev[v] is not None:
                v, j = prev[v]
                seq.append(j)
            return seq[::-1]
        for j, w in g.out[v]:
            if w not in prev:
                prev[w] = (v, j)
                q.append(w)
    return None


def levels_bounded(net, g):
    """Poziomy żywotności przejść L0, L1, L3 (=L2 w grafie skończonym), L4."""
    comps, comp = sccs(g)
    bottom = [c for c in range(len(comps))
              if all(comp[w] == c for v in comps[c] for _, w in g.out[v])]
    fired = {j for _, j, _ in g.edges}
    on_cycle = {j for s, j, d in g.edges if comp[s] == comp[d]}
    live = set(range(net.nt))
    for c in bottom:
        internal = {j for v in comps[c] for j, w in g.out[v] if comp[w] == c}
        live &= internal
    res = []
    for j in range(net.nt):
        if j in live:
            res.append("L4")
        elif j in on_cycle:
            res.append("L3")
        elif j in fired:
            res.append("L1")
        else:
            res.append("L0")
    return res, len(comps), len(bottom)


# ---------------------------------------------------------- niezmienniki

def _norm(v):
    g = reduce(gcd, [abs(x) for x in v if x], 0)
    return [x // g for x in v] if g > 1 else list(v)


def farkas(A):
    """Minimalne nieujemne całkowite y != 0, że y^T A = 0 (A: m x n).
    Algorytm Farkasa: macierz [A | I], eliminacja kolejnych kolumn A
    przez nieujemne kombinacje wierszy o przeciwnych znakach."""
    m = len(A)
    n = len(A[0]) if m else 0
    rows = [list(A[i]) + [1 if k == i else 0 for k in range(m)] for i in range(m)]
    for col in range(n):
        keep = [r for r in rows if r[col] == 0]
        pos = [r for r in rows if r[col] > 0]
        neg = [r for r in rows if r[col] < 0]
        for p in pos:
            for q in neg:
                a, b = p[col], -q[col]
                new = _norm([b * x + a * y for x, y in zip(p, q)])
                keep.append(new)
        rows = keep
    inv = []
    for r in rows:
        y = r[n:]
        if any(y) and y not in inv:
            inv.append(y)
    # tylko minimalne nośniki
    supp = [frozenset(i for i, x in enumerate(y) if x) for y in inv]
    res = [y for k, y in enumerate(inv)
           if not any(supp[o] < supp[k] for o in range(len(inv)))]
    return sorted(res, key=lambda y: (sum(1 for x in y if x), y))


def p_invariants(net):
    inv = farkas(net.C)
    for y in inv:  # sprawdzenie y^T C = 0
        for j in range(net.nt):
            assert sum(y[i] * net.C[i][j] for i in range(net.np)) == 0
    return inv


def t_invariants(net):
    ct = [[net.C[i][j] for i in range(net.np)] for j in range(net.nt)]
    inv = farkas(ct)
    for x in inv:  # sprawdzenie C x = 0
        for i in range(net.np):
            assert sum(net.C[i][j] * x[j] for j in range(net.nt)) == 0
    return inv


# ------------------------------------------------------------- analiza

def analyze(net, cap_k=8):
    """Pełna analiza własności sieci; zwraca słownik z wynikami."""
    res = {"net": net}
    kg = coverability(net)
    omega_places = sorted({i for m in kg.nodes for i, x in enumerate(m)
                           if x == OMEGA})
    bounded = not omega_places
    res["bounded"] = bounded
    res["omega_places"] = omega_places
    res["kg"] = kg
    dead = [v for v in range(len(kg.nodes)) if not kg.out[v]]
    res["dead"] = dead
    res["dead_path"] = (shortest_path(kg, lambda v: v in set(dead))
                        if dead else None)
    pinv, tinv = p_invariants(net), t_invariants(net)
    res["p_inv"], res["t_inv"] = pinv, tinv
    res["p_covered"] = [any(y[i] for y in pinv) for i in range(net.np)]
    res["t_covered"] = [any(x[j] for x in tinv) for j in range(net.nt)]
    # zachowawczość: istnieje y > 0 (suma niezmienników obejmuje wszystkie miejsca)
    res["conservative"] = all(res["p_covered"])
    res["cons_weights"] = ([sum(y[i] for y in pinv) for i in range(net.np)]
                           if res["conservative"] else None)
    res["strict_conservative"] = all(
        sum(net.pre[i][j] for i in range(net.np)) ==
        sum(net.post[i][j] for i in range(net.np)) for j in range(net.nt))
    if bounded:
        g = kg
        res["graph"] = g
        res["k"] = max(max(m) for m in g.nodes)
        res["safe"] = res["k"] <= 1
        res["place_bounds"] = [max(m[i] for m in g.nodes) for i in range(net.np)]
        res["levels"], res["n_scc"], res["n_bottom"] = levels_bounded(net, g)
        res["live"] = all(l == "L4" for l in res["levels"])
        rev = len(reach_from(rev_graph(g), 0)) == len(g.nodes)
        res["reversible"] = rev
        res["rev_exact"] = True
        res["live_exact"] = True
    else:
        res["k"] = None
        res["safe"] = False
        res["place_bounds"] = [OMEGA if i in omega_places else
                               max(m[i] for m in kg.nodes)
                               for i in range(net.np)]
        cap = {i: cap_k for i in omega_places}
        tg = reachability(net, cap=cap)
        res["trunc"] = tg
        res["cap_k"] = cap_k
        fired = {j for _, j, _ in kg.edges}  # quasi-żywość dokładnie z KM
        comps, comp = sccs(tg)
        on_cycle = {j for s, j, d in tg.edges if comp[s] == comp[d]}
        # L4 sprawdzone na grafie obciętym: z każdego węzła osiągalny węzeł,
        # w którym przejście jest dozwolone (w rzeczywistej sieci)
        lv = []
        interior = [v for v in range(len(tg.nodes))
                    if all(tg.nodes[v][i] <= cap_k // 2 for i in omega_places)]
        res["interior"] = len(interior)
        for j in range(net.nt):
            ok = all(any(net.enabled(tg.nodes[w], j) for w in reach_from(tg, v))
                     for v in interior)
            if ok:
                lv.append("L4")
            elif j in on_cycle:
                lv.append("L3")
            elif j in fired:
                lv.append("L1")
            else:
                lv.append("L0")
        res["levels"] = lv
        res["live"] = all(l == "L4" for l in lv)
        res["live_exact"] = False
        # odwracalność: miejsce monotoniczne (C[p,:] >= 0), które urosło
        mono = [i for i in range(net.np) if all(c >= 0 for c in net.C[i])
                and any(c > 0 for c in net.C[i])]
        witness = None
        for i in mono:
            for v, m in enumerate(tg.nodes):
                if m[i] > net.m0[i]:
                    witness = (i, v)
                    break
            if witness:
                break
        res["rev_witness"] = witness
        if witness:
            res["reversible"] = False
            res["rev_exact"] = True
        else:
            res["reversible"] = all(0 in reach_from(tg, v)
                                    for v in interior)
            res["rev_exact"] = False
    return res


def rev_graph(g):
    r = Graph()
    r.nodes = g.nodes
    r.out = [[] for _ in g.nodes]
    for s, j, d in g.edges:
        r.out[d].append((j, s))
    return r
