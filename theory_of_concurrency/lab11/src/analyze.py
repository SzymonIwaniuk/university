"""Uruchamia analizę wszystkich sieci i generuje pliki dla sprawozdania.

Wyjście: raport/gen/*.tex (rysunki TikZ, tabele, równania, makra z liczbami)
oraz raport/gen/wyniki.txt (czytelne podsumowanie).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import petri
import nets
import tikz
from petri import OMEGA

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, "raport", "gen")
NAME = {"swiatla": "Swiatla", "proces": "Proces", "nieodwracalna": "Nieodw",
        "wykluczanie": "Wyklucz", "ograniczony": "Ogran",
        "nieograniczony": "Nieogran", "zakleszczenie": "Zakl"}


def tex_ids(ids, net_ids, sep=", "):
    return sep.join(f"${i[0]}_{{{i[1:]}}}$" for i in ids)


def sub(i):
    return f"{i[0]}_{{{i[1:]}}}"


def inv_equation(net, y):
    terms = []
    for i, c in enumerate(y):
        if c:
            terms.append((str(c) if c > 1 else "") + f"M({sub(net.places[i])})")
    rhs = sum(c * m for c, m in zip(y, net.m0))
    return "+".join(terms) + f"={rhs}"


def t_vec(net, x):
    return ",".join(str(c) for c in x)


def t_support(net, x):
    return "+".join((str(c) if c > 1 else "") + sub(net.transitions[j])
                    for j, c in enumerate(x) if c)


def marking_str(m):
    return "$" + tikz.mark_fmt(m) + "$"


def write(name, text):
    with open(os.path.join(GEN, name), "w", encoding="utf-8") as f:
        f.write(text)


def props_table(spec, r):
    net = spec.net
    kg = r["kg"]
    rows = []
    if r["bounded"]:
        rows.append(("Ograniczona", f"tak, $k={r['k']}$"))
    else:
        om = ", ".join(f"${sub(net.places[i])}$" for i in r["omega_places"])
        rows.append(("Ograniczona", f"nie (miejsce {om}: $\\omega$)"))
    rows.append(("Bezpieczna", "tak" if r["safe"] else "nie"))
    kind = "graf osiągalności" if r["bounded"] else "graf pokrycia"
    rows.append((f"Węzły / krawędzie ({kind})", f"{len(kg.nodes)} / {len(kg.edges)}"))
    if r["dead"]:
        d = "; ".join(marking_str(kg.nodes[v]) for v in r["dead"])
        rows.append(("Znakowania martwe", f"{len(r['dead'])}: {d}"))
    else:
        rows.append(("Znakowania martwe", "brak"))
    lv = r["levels"]
    if len(set(lv)) == 1:
        rows.append(("Żywotność przejść", f"wszystkie {lv[0]}"))
    else:
        rows.append(("Żywotność przejść", ", ".join(
            f"${sub(t)}$: {l}" for t, l in zip(net.transitions, lv))))
    rows.append(("Sieć żywa", "tak" if r["live"] else "nie"))
    rev = "tak" if r["reversible"] else "nie"
    rows.append(("Odwracalna", rev))
    cons = "tak" if r["conservative"] else "nie"
    if r["conservative"]:
        cons += " (ściśle: " + ("tak" if r["strict_conservative"] else "nie") + ")"
    rows.append(("Zachowawcza", cons))
    pc = "tak" if all(r["p_covered"]) else "nie (brak " + tex_ids(
        [net.places[i] for i, c in enumerate(r["p_covered"]) if not c], None) + ")"
    tc = "tak" if all(r["t_covered"]) else "nie"
    rows.append(("Pokrycie miejsc / przejść niezmiennikami", f"{pc} / {tc}"))
    body = "\\\\\n".join(f"{a} & {b}" for a, b in rows)
    return ("\\begin{tabular}{@{}l p{9.5cm}@{}}\n\\hline\n" + body +
            "\\\\\n\\hline\n\\end{tabular}\n").replace("@{}", "")


def inv_block(spec, r):
    net = spec.net
    p = "; ".join(f"${inv_equation(net, y)}$" for y in r["p_inv"]) or "brak"
    t = "; ".join(f"$x=({t_vec(net, x)})^{{T}}$ ($={t_support(net, x)}$)"
                  for x in r["t_inv"]) or "brak"
    return ("\\par\\smallskip\\noindent\\textbf{P-niezmienniki} ($y^{T}C=0$): " + p +
            ".\\\\\n\\noindent\\textbf{T-niezmienniki} ($Cx=0$): " + t + ".\\par\\smallskip\n")


def check_invariants_on_graph(net, r, graph):
    """Test: każde osiągalne znakowanie spełnia y^T M = y^T M0."""
    for y in r["p_inv"]:
        c = sum(a * b for a, b in zip(y, net.m0))
        for m in graph.nodes:
            if OMEGA in m:
                continue
            assert sum(a * b for a, b in zip(y, m)) == c, (net.name, y, m)


def main():
    os.makedirs(GEN, exist_ok=True)
    macros = []
    txt = []
    results = {}

    def mac(name, val):
        macros.append(f"\\newcommand{{\\{name}}}{{{val}}}")

    for spec in nets.all_specs():
        net = spec.net
        r = petri.analyze(net)
        results[spec.key] = r
        kg = r["kg"]
        N = NAME[spec.key]
        graph_for_check = r["graph"] if r["bounded"] else r["trunc"]
        check_invariants_on_graph(net, r, graph_for_check)
        if r["bounded"]:
            # graf pokrycia bez omega pokrywa się z grafem osiągalności
            rg = petri.reachability(net)
            assert rg.nodes == kg.nodes and sorted(rg.edges) == sorted(kg.edges)
        pos = {v: spec.gpos(m) for v, m in enumerate(kg.nodes)} if spec.gpos else None
        if callable(spec.gbends):
            gb = spec.gbends(kg, pos)
        else:
            gb = {(kg.index[a], kg.index[b]): v for (a, b), v in spec.gbends.items()}
        write(f"{spec.key}_net.tex", tikz.net_tikz(spec) + "\n")
        write(f"{spec.key}_graph.tex", tikz.graph_tikz(
            kg, net, pos=pos, dead=set(r["dead"]), bends=gb, node_w=spec.gw) + "\n")
        write(f"{spec.key}_props.tex", props_table(spec, r))
        write(f"{spec.key}_inv.tex", inv_block(spec, r))
        mac(f"n{N}Stany", len(kg.nodes))
        mac(f"n{N}Kraw", len(kg.edges))
        mac(f"n{N}Martwe", len(r["dead"]))
        if r["bounded"]:
            mac(f"n{N}K", r["k"])
        if r["dead_path"] is not None:
            mac(f"n{N}Sciezka", ",\\,".join(f"T_{{{net.transitions[j][1:]}}}" for j in r["dead_path"]))
            mac(f"n{N}SciezkaDl", len(r["dead_path"]))
        mac(f"n{N}Pinv", len(r["p_inv"]))
        mac(f"n{N}Tinv", len(r["t_inv"]))
        txt.append(f"== {spec.key} ({spec.title})")
        txt.append(f"  M0={net.m0}  bounded={r['bounded']} k={r['k']} safe={r['safe']}")
        txt.append(f"  nodes={len(kg.nodes)} edges={len(kg.edges)} dead={[kg.nodes[v] for v in r['dead']]}")
        txt.append(f"  dead_path={[net.transitions[j] for j in r['dead_path']] if r['dead_path'] else None}")
        txt.append(f"  levels={dict(zip(net.transitions, r['levels']))} live={r['live']} (exact={r['live_exact']})")
        txt.append(f"  reversible={r['reversible']} (exact={r['rev_exact']})")
        txt.append(f"  P-inv={r['p_inv']} T-inv={r['t_inv']}")
        txt.append(f"  conservative={r['conservative']} weights={r['cons_weights']} strict={r['strict_conservative']}")
        txt.append(f"  P covered={r['p_covered']} T covered={r['t_covered']}")
        if not r["bounded"]:
            txt.append(f"  trunc K={r['cap_k']}: nodes={len(r['trunc'].nodes)} edges={len(r['trunc'].edges)} interior={r['interior']}")
            txt.append(f"  rev witness={r['rev_witness']}")

    # nieograniczony bufor: rozmiar obciętego grafu osiągalności w funkcji K
    spec = nets.unbounded_pc()
    rows = []
    for K in (5, 10, 100, 1000):
        g = petri.reachability(spec.net, cap={2: K})
        rows.append((K, len(g.nodes), len(g.edges)))
        mac(f"nBuf{['A', 'B', 'C', 'D'][len(rows) - 1]}K", K)
        mac(f"nBuf{['A', 'B', 'C', 'D'][len(rows) - 1]}Stany", len(g.nodes))
        mac(f"nBuf{['A', 'B', 'C', 'D'][len(rows) - 1]}Kraw", len(g.edges))
    txt.append(f"== bufor nieograniczony, obcięcie: (K, stany, krawędzie) = {rows}")
    body = "\\\\\n".join(f"{K} & {s} & {e}" for K, s, e in rows)
    write("bufor_trunc.tex",
          "\\begin{tabular}{rrr}\n\\hline\n$K$ & znakowania & krawędzie\\\\\n\\hline\n"
          + body + "\\\\\n\\hline\n\\end{tabular}\n")

    # zadanie 2: witness nieodwracalności
    r2 = results["nieodwracalna"]
    i, v = r2["rev_witness"]
    mac("nNieodwSwiadekMiejsce", f"P_{{{r2['net'].places[i][1:]}}}")
    mac("nNieodwSwiadekWart", r2["trunc"].nodes[v][i])

    # obcięty graf osiągalności dla sieci nieograniczonych (K, węzły, wnętrze)
    for k in ("nieodwracalna", "nieograniczony"):
        rr = results[k]
        mac(f"n{NAME[k]}ObcK", rr["cap_k"])
        mac(f"n{NAME[k]}ObcStany", len(rr["trunc"].nodes))
        mac(f"n{NAME[k]}ObcWewn", rr["interior"])
        mac(f"n{NAME[k]}ObcWewnK", rr["cap_k"] // 2)

    # tabela zbiorcza
    keys = ["swiatla", "proces", "nieodwracalna", "wykluczanie", "ograniczony",
            "nieograniczony", "zakleszczenie"]
    heads = {"swiatla": "Światła", "proces": "Proces (zad. 1)",
             "nieodwracalna": "Zad. 2", "wykluczanie": "Zad. 3",
             "ograniczony": "Zad. 4", "nieograniczony": "Zad. 5",
             "zakleszczenie": "Zad. 6"}
    lines = []
    for k in keys:
        r = results[k]
        kg = r["kg"]
        lines.append(" & ".join([
            heads[k],
            f"{len(kg.nodes)}" + ("*" if not r["bounded"] else ""),
            (str(r["k"]) if r["bounded"] else "$\\omega$"),
            "tak" if r["safe"] else "nie",
            str(len(r["dead"])),
            "tak" if r["live"] else "nie",
            "tak" if r["reversible"] else "nie",
            "tak" if r["conservative"] else "nie",
            f"{len(r['p_inv'])} / {len(r['t_inv'])}"]))
    write("zbiorcza.tex",
          "\\begin{tabular}{lrcccccc c}\n\\hline\nSieć & węzły & $k$ & bezp. & martwe & żywa & odwr. & zach. & niezm. P/T\\\\\n\\hline\n"
          + "\\\\\n".join(lines) + "\\\\\n\\hline\n\\end{tabular}\n")
    write("numbers.tex", "\n".join(macros) + "\n")
    write("wyniki.txt", "\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
