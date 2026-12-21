#!/usr/bin/env python3
"""Teoria śladów: relacja zależności, ślad, postać normalna Foaty i graf zależności.

Tylko biblioteka standardowa. Uruchomienie:

    python3 -I src/traces.py data/zad1_I.txt
    python3 -I src/traces.py --alphabet "a b c d" --independence "(a,d) (b,c)" --word baadcb

Format pliku wejściowego (wiersze zaczynające się od # to komentarze):

    alphabet: a b c d
    independence: (a,d) (b,c)        # zamknięcie symetryczne dodawane automatycznie
    word: baadcb

albo, zamiast alphabet/independence, lista akcji (I wynika z odczytów i zapisów):

    actions:
      a: x := x + y
      b: y := y + 2z
"""
from __future__ import annotations

import argparse
import random
import re
import sys
from collections import deque
from typing import NamedTuple

MARK = "*"  # znacznik na stosach (litery alfabetu nie mogą być gwiazdką)


# --------------------------------------------------------------------------
# Dane wejściowe
# --------------------------------------------------------------------------
class Problem(NamedTuple):
    alphabet: tuple          # kolejność liter, np. ('a', 'b', 'c', 'd')
    independence: frozenset  # zbiór par (x, y), symetryczny, bez par (x, x)
    word: str
    actions: dict            # litera -> (tekst akcji, zapisy, odczyty); puste, gdy I podano wprost


def parse_assignment(text):
    """'x := 3x + z' -> (zapisywana zmienna, zbiór odczytywanych zmiennych)."""
    m = re.fullmatch(r"\s*([A-Za-z_]\w*)\s*(?::=|<-|←)\s*(.+?)\s*", text)
    if not m:
        raise ValueError(f"nie rozpoznano przypisania: {text!r}")
    return m.group(1), frozenset(re.findall(r"[A-Za-z_]\w*", m.group(2)))


def independence_from_actions(alphabet, actions):
    """Dwie akcje są zależne, gdy jedna zapisuje zmienną odczytywaną lub zapisywaną przez drugą."""
    I = set()
    for a in alphabet:
        for b in alphabet:
            if a == b:
                continue
            _, wa, ra = actions[a]
            _, wb, rb = actions[b]
            if not (wa & (rb | wb)) and not (wb & (ra | wa)):
                I.add((a, b))
    return frozenset(I)


def parse_independence(text, alphabet):
    pairs = re.findall(r"\(\s*(\w)\s*,\s*(\w)\s*\)", text)
    I = set()
    for x, y in pairs:
        if x not in alphabet or y not in alphabet:
            raise ValueError(f"para ({x},{y}) zawiera literę spoza alfabetu")
        if x == y:
            raise ValueError(f"para ({x},{y}): akcja zawsze zależy od samej siebie")
        I.add((x, y))
        I.add((y, x))
    return frozenset(I)


def parse_input(text, word=None):
    alphabet, indep_text, actions_raw, w = None, "", [], None
    section = None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if not raw[0].isspace() and ":" in line:
            key, _, value = line.partition(":")
            key = key.strip().lower()
            section = key
            value = value.strip()
            if key == "alphabet":
                alphabet = tuple(value.split())
            elif key == "independence":
                indep_text = value
            elif key == "word":
                w = value
            elif key == "actions":
                pass
            else:
                raise ValueError(f"nieznany klucz: {key}")
        elif section == "actions":
            actions_raw.append(line.strip())
        else:
            raise ValueError(f"nieoczekiwany wiersz: {raw!r}")
    if word is not None:
        w = word
    return build_problem(alphabet, indep_text, actions_raw, w)


def build_problem(alphabet, indep_text, actions_raw, w):
    actions = {}
    if actions_raw:
        for line in actions_raw:
            letter, _, rhs = line.partition(":")
            letter = letter.strip()
            lhs_var, reads = parse_assignment(rhs)
            actions[letter] = (rhs.strip(), frozenset([lhs_var]), reads)
        if alphabet is None:
            alphabet = tuple(actions)
        missing = [x for x in alphabet if x not in actions]
        if missing:
            raise ValueError(f"brak definicji akcji dla liter: {missing}")
        I = independence_from_actions(alphabet, actions)
    else:
        if alphabet is None:
            raise ValueError("brak alfabetu (alphabet:) lub listy akcji (actions:)")
        I = parse_independence(indep_text, alphabet)
    if w is None:
        raise ValueError("brak słowa (word:)")
    for x in alphabet:
        if len(x) != 1 or not x.isalnum():
            raise ValueError(f"litera alfabetu musi być pojedynczym znakiem alfanumerycznym: {x!r}")
    bad = sorted(set(w) - set(alphabet))
    if bad:
        raise ValueError(f"słowo zawiera litery spoza alfabetu: {bad}")
    return Problem(tuple(alphabet), I, w, actions)


# --------------------------------------------------------------------------
# 1. Relacja zależności  D = (A x A) \ I
# --------------------------------------------------------------------------
def dependence(alphabet, I):
    return frozenset((a, b) for a in alphabet for b in alphabet if (a, b) not in I)


# --------------------------------------------------------------------------
# 2. Ślad [w]: przeszukiwanie wszerz po zamianach sąsiednich liter niezależnych
# --------------------------------------------------------------------------
class TraceTooLarge(Exception):
    pass


def trace(w, I, limit=None):
    seen = {w}
    queue = deque([w])
    while queue:
        cur = queue.popleft()
        for i in range(len(cur) - 1):
            if (cur[i], cur[i + 1]) in I:
                nxt = cur[:i] + cur[i + 1] + cur[i] + cur[i + 2:]
                if nxt not in seen:
                    seen.add(nxt)
                    if limit is not None and len(seen) > limit:
                        raise TraceTooLarge(f"ślad ma więcej niż {limit} słów")
                    queue.append(nxt)
    return sorted(seen)


# --------------------------------------------------------------------------
# 3. FNF algorytmem ze stosami (Diekert, Métivier, "Partial Commutation and Traces")
# --------------------------------------------------------------------------
# >>> stosy
def build_stacks(w, alphabet, D, log=None):
    """Faza 1: słowo czytane od prawej do lewej; litera na swój stos, znacznik na stosy liter zależnych."""
    stacks = {x: [] for x in alphabet}
    for a in reversed(w):
        stacks[a].append(a)
        for b in alphabet:
            if b != a and (a, b) in D:
                stacks[b].append(MARK)
        if log is not None:
            log.append((a, {x: "".join(s) for x, s in stacks.items()}))
    return stacks


def layers_from_stacks(stacks, alphabet, D, log=None):
    """Faza 2: warstwą są litery leżące na wierzchu własnych stosów; zdejmujemy je i po jednym znaczniku."""
    layers = []
    while any(stacks[x] for x in alphabet):
        layer = sorted(x for x in alphabet if stacks[x] and stacks[x][-1] == x)
        assert layer, "pusta warstwa przy niepustych stosach"
        for a in layer:
            stacks[a].pop()
            for b in alphabet:
                if b != a and (a, b) in D:
                    assert stacks[b] and stacks[b][-1] == MARK, "oczekiwano znacznika"
                    stacks[b].pop()
        layers.append(layer)
        if log is not None:
            log.append((layer, {x: "".join(s) for x, s in stacks.items()}))
    return layers


# <<< stosy
def fnf_stacks(w, alphabet, D, log=None):
    return layers_from_stacks(build_stacks(w, alphabet, D, log), alphabet, D, log)


def fnf_string(layers):
    return "".join("(" + "".join(layer) + ")" for layer in layers)


# --------------------------------------------------------------------------
# 4. Graf zależności słowa i jego redukcja przechodnia (diagram Hassego)
# --------------------------------------------------------------------------
def dependency_graph(w, D):
    """Krawędź i -> j (i < j), gdy litery na pozycjach i oraz j są zależne. Wierzchołki: 0..n-1."""
    n = len(w)
    return frozenset((i, j) for i in range(n) for j in range(i + 1, n) if (w[i], w[j]) in D)


def successors(n, edges):
    succ = [[] for _ in range(n)]
    for i, j in sorted(edges):
        succ[i].append(j)
    return succ


# >>> redukcja
def transitive_reduction(n, edges):
    """Zostawia krawędź (i, j) tylko wtedy, gdy nie ma ścieżki i -> k -> ... -> j z k != j.

    Zbiory osiągalnych wierzchołków trzymamy jako maski bitowe; przetwarzamy od końca słowa,
    bo wszystkie krawędzie prowadzą od mniejszego do większego indeksu. Krawędź (i, j) jest
    zbędna, gdy j jest osiągalny z któregoś mniejszego następnika k < j wierzchołka i.
    """
    succ = successors(n, edges)
    reach = [0] * n  # reach[i]: maska wierzchołków osiągalnych z i ścieżką o >= 1 krawędzi
    for i in range(n - 1, -1, -1):
        for j in succ[i]:
            reach[i] |= (1 << j) | reach[j]
    kept = set()
    for i in range(n):
        covered = 0  # wierzchołki osiągalne przez wcześniejszych (mniejszych) następników i
        for j in succ[i]:  # następniki rosnąco; z k > j nie da się dojść do j
            if not (covered >> j) & 1:
                kept.add((i, j))
            covered |= reach[j]
    return frozenset(kept)
# <<< redukcja


# --------------------------------------------------------------------------
# 5. FNF z grafu: warstwy = kolejne zbiory wierzchołków bez poprzedników (BFS od źródeł)
# --------------------------------------------------------------------------
def graph_layers(n, edges):
    succ = successors(n, edges)
    indeg = [0] * n
    for _, j in edges:
        indeg[j] += 1
    layer = [i for i in range(n) if indeg[i] == 0]
    layers = []
    while layer:
        layers.append(layer)
        nxt = []
        for v in layer:
            for u in succ[v]:
                indeg[u] -= 1
                if indeg[u] == 0:
                    nxt.append(u)
        layer = sorted(nxt)
    assert sum(len(l) for l in layers) == n, "graf ma cykl"
    return layers


def fnf_graph(w, edges):
    layers = graph_layers(len(w), edges)
    return [sorted(w[i] for i in layer) for layer in layers]


# --------------------------------------------------------------------------
# Kontrole poprawności
# --------------------------------------------------------------------------
def check_foata(layers, D, w):
    """Warunki postaci Foaty: litery w warstwie są parami niezależne, a każda litera
    z warstwy k > 0 zależy od jakiejś litery z warstwy k-1. Warstwy są multizbiorem liter w."""
    assert sorted("".join("".join(l) for l in layers)) == sorted(w)
    for k, layer in enumerate(layers):
        for i, x in enumerate(layer):
            for y in layer[i + 1:]:
                assert (x, y) not in D, f"zależne litery {x},{y} w jednej warstwie"
            if k > 0:
                assert any((x, y) in D for y in layers[k - 1]), f"litera {x} mogłaby wejść do warstwy {k}"
    return True


# --------------------------------------------------------------------------
# Wyjście: DOT i TikZ
# --------------------------------------------------------------------------
def to_dot(w, edges):
    lines = ["digraph g {"]
    for i, c in enumerate(w, 1):
        lines.append(f"  {i} [label={c}]")
    for i, j in sorted(edges):
        lines.append(f"  {i + 1} -> {j + 1}")
    lines.append("}")
    return "\n".join(lines) + "\n"


def _segment_distance(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** 0.5


def _crossings(pos, edges):
    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    es = sorted(edges)
    count = 0
    for m, (i, j) in enumerate(es):
        for k, l in es[m + 1:]:
            if len({i, j, k, l}) == 4:
                if side(pos[i], pos[j], pos[k]) * side(pos[i], pos[j], pos[l]) < 0 and \
                   side(pos[k], pos[l], pos[i]) * side(pos[k], pos[l], pos[j]) < 0:
                    count += 1
    return count


def layout(layers, edges, dx=2.0, dy=1.5, iterations=30):
    """Współrzędne (x, y) wierzchołków; wiersze to warstwy FNF.

    Początkowo wiersze są wyśrodkowane. Potem kilkakrotnie przesuwamy wierzchołki ku średniej
    położeń sąsiadów (z zachowaniem odstępu dx) i spośród wszystkich kroków wybieramy rysunek
    z odstępem wierzchołków od cudzych krawędzi co najmniej 0,6 (jeśli się da), a przy remisie
    z najmniejszą liczbą przecięć krawędzi.
    """
    nbrs = {}
    for i, j in edges:
        nbrs.setdefault(i, []).append(j)
        nbrs.setdefault(j, []).append(i)
    layers = [list(l) for l in layers]
    x = {}
    for row in layers:
        for p, v in enumerate(row):
            x[v] = (p - (len(row) - 1) / 2) * dx
    y = {v: -r * dy for r, row in enumerate(layers) for v in row}

    def score(xs):
        pos = {v: (xs[v], y[v]) for v in xs}
        clear = min((_segment_distance(pos[v], pos[i], pos[j]) for i, j in edges for v in pos if v not in (i, j)),
                    default=1.0)
        length = sum(abs(xs[i] - xs[j]) for i, j in edges)
        return (min(clear, 0.6), -_crossings(pos, edges), -length)

    best, best_score = dict(x), score(x)
    for _ in range(iterations):
        for row in layers:
            want = {v: (sum(x[u] for u in nbrs[v]) / len(nbrs[v]) if v in nbrs else x[v]) for v in row}
            row.sort(key=lambda v: (want[v], v))
            pos, prev = {}, None
            for v in row:
                pos[v] = want[v] if prev is None else max(want[v], prev + dx)
                prev = pos[v]
            shift = sum(want[v] - pos[v] for v in row) / len(row)
            for v in row:
                x[v] = pos[v] + shift
        cand = dict(x)
        sc = score(cand)
        if sc > best_score:
            best, best_score = cand, sc
    # lokalne poprawianie: losowe przesunięcia pojedynczych wierzchołków (stałe ziarno = powtarzalny wynik)
    rng = random.Random(0)
    row_of = {v: r for r, row in enumerate(layers) for v in row}
    for _ in range(3000):
        v = rng.choice(list(best))
        cand = dict(best)
        cand[v] += rng.uniform(-0.7, 0.7)
        if any(u != v and row_of[u] == row_of[v] and abs(cand[u] - cand[v]) < 1.2 for u in cand):
            continue
        sc = score(cand)
        if sc >= best_score:
            best, best_score = cand, sc
    mid = (max(best.values()) + min(best.values())) / 2
    return {v: (best[v] - mid, y[v]) for v in best}


def to_tikz(w, edges, dx=2.0, dy=1.5):
    """Rysunek: wiersze to warstwy FNF, indeks dolny litery to numer pozycji w słowie."""
    pos = layout(graph_layers(len(w), edges), edges, dx, dy)
    out = [
        r"\begin{tikzpicture}[v/.style={circle,draw,minimum size=7mm,inner sep=0pt},"
        r"e/.style={-{Stealth[length=2mm]},shorten >=0.3pt}]"
    ]
    for v in sorted(pos, key=lambda v: (-pos[v][1], pos[v][0])):
        out.append(rf"  \node[v] (n{v + 1}) at ({pos[v][0]:.2f},{pos[v][1]:.2f}) {{$ {w[v]}_{{{v + 1}}} $}};")
    for i, j in sorted(edges):
        out.append(rf"  \draw[e] (n{i + 1}) -- (n{j + 1});")
    out.append(r"\end{tikzpicture}")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------
# Całość i interfejs wiersza poleceń
# --------------------------------------------------------------------------
def pairs_str(pairs):
    return "{" + ", ".join(f"({x},{y})" for x, y in sorted(pairs)) + "}"


def analyse(problem, trace_limit=100000, stacks_log=None):
    A, I, w = problem.alphabet, problem.independence, problem.word
    D = dependence(A, I)
    res = {"D": D}
    try:
        res["trace"] = trace(w, I, trace_limit)
    except TraceTooLarge:
        res["trace"] = None
    res["fnf_stacks"] = fnf_stacks(w, A, D, stacks_log)
    res["full"] = dependency_graph(w, D)
    res["reduced"] = transitive_reduction(len(w), res["full"])
    res["fnf_graph"] = fnf_graph(w, res["reduced"])
    assert res["fnf_stacks"] == res["fnf_graph"], "obie metody FNF dają różne wyniki"
    check_foata(res["fnf_stacks"], D, w)
    if res["trace"] is not None:
        flat = "".join("".join(layer) for layer in res["fnf_stacks"])
        assert flat in res["trace"], "FNF nie należy do śladu"
    return res


def report(problem, res, stacks_log=None):
    A, I, w = problem.alphabet, problem.independence, problem.word
    out = []
    p = out.append
    p(f"Alfabet A: {' '.join(A)}")
    for x in A:
        if x in problem.actions:
            text, wr, rd = problem.actions[x]
            p(f"Akcja {x}: {text}  (zapis {{{','.join(sorted(wr))}}}, odczyt {{{','.join(sorted(rd))}}})")
    p(f"Relacja niezależności I: {pairs_str(I)}")
    p(f"Słowo w: {w}")
    p(f"Relacja zależności D ({len(res['D'])} par): {pairs_str(res['D'])}")
    if res["trace"] is None:
        p("Ślad [w]: pominięty (za duży)")
    else:
        p(f"Ślad [w] ({len(res['trace'])} słów): {' '.join(res['trace'])}")
    if stacks_log is not None:
        p("Stosy (spód -> wierzchołek):")
        for step, (what, st) in enumerate(stacks_log, 1):
            label = f"dodano {what}" if isinstance(what, str) else f"warstwa ({''.join(what)})"
            p(f"  {step:2d}. {label:<12} " + "  ".join(f"{x}:{st[x] or '-'}" for x in A))
    p(f"Warstwy Foaty (stosy): {res['fnf_stacks']}")
    p(f"FNF([w]) ze stosów = {fnf_string(res['fnf_stacks'])}")
    p(f"Graf zależności: {len(res['full'])} krawędzi, po redukcji przechodniej {len(res['reduced'])}")
    p("  krawędzie: " + " ".join(f"{i + 1}->{j + 1}" for i, j in sorted(res["reduced"])))
    p("  wierzchołki: " + " ".join(f"{i + 1}={c}" for i, c in enumerate(w)))
    p(f"FNF([w]) z grafu   = {fnf_string(res['fnf_graph'])}")
    p("Zgodność obu metod: OK")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Teoria śladów: D, ślad, FNF, graf zależności")
    ap.add_argument("file", nargs="?", help="plik wejściowy (alphabet/independence/actions/word)")
    ap.add_argument("--alphabet", help='litery oddzielone spacjami, np. "a b c d"')
    ap.add_argument("--independence", help='pary, np. "(a,d) (b,c)"')
    ap.add_argument("--action", action="append", default=[], help='akcja, np. "a: x := x + y" (można powtarzać)')
    ap.add_argument("--word", help="słowo w (nadpisuje plik)")
    ap.add_argument("--dot", metavar="PLIK", help="zapisz graf w formacie DOT")
    ap.add_argument("--tikz", metavar="PLIK", help="zapisz graf jako tikzpicture")
    ap.add_argument("--stacks", action="store_true", help="pokaż kolejne stany stosów")
    ap.add_argument("--trace-limit", type=int, default=100000, help="maks. liczba słów śladu")
    args = ap.parse_args(argv)
    try:
        if args.file:
            with open(args.file, encoding="utf-8") as f:
                problem = parse_input(f.read(), args.word)
        else:
            problem = build_problem(
                tuple(args.alphabet.split()) if args.alphabet else None,
                args.independence or "", args.action, args.word)
        log = [] if args.stacks else None
        res = analyse(problem, args.trace_limit, log)
    except (ValueError, OSError) as e:
        print(f"błąd: {e}", file=sys.stderr)
        return 2
    print(report(problem, res, log))
    if args.dot:
        with open(args.dot, "w", encoding="utf-8") as f:
            f.write(to_dot(problem.word, res["reduced"]))
    if args.tikz:
        with open(args.tikz, "w", encoding="utf-8") as f:
            f.write(to_tikz(problem.word, res["reduced"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
