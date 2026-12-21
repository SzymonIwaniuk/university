"""Generuje raport/sprawozdanie.tex z body.tex: wstawia kod z src/, logi, tabele i liczby z csv/."""
import csv, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
LAB = HERE.parent.parent
LAB4 = LAB.parent / "lab4/raport/sprawozdanie.tex"


def fmt(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


# ---- dane z csv
data = defaultdict(list)
walk = []
for r in csv.DictReader(open(LAB / "csv/times.csv")):
    data[r["experiment"], r["variant"], int(r["param"])].append(float(r["count_ms"]))
    walk.append(float(r["walk_ms"]))
    total, files = int(r["total_lines"]), int(r["files"])
S = {}
for k, v in data.items():
    a = np.array(v)
    q1, med, q3 = np.percentile(a, [25, 50, 75])
    S[k] = dict(n=len(a), min=a.min(), q1=q1, med=med, q3=q3, max=a.max(), mean=a.mean())
NUM = {"total": f"{total:,}".replace(",", "\\,"), "files": str(files), "walk.med": fmt(np.median(walk)),
       "walk.min": fmt(min(walk)), "walk.max": fmt(max(walk))}
for (e, v, p), s in S.items():
    for st, x in s.items():
        NUM[f"{e}.{v}.{p}.{st}"] = str(int(x)) if st == "n" else fmt(x)
sq, pr, bl = S["main", "seq", 1]["med"], S["main", "par", 0]["med"], S["main", "blocking", 0]["med"]
NUM["ratio.seq_par"] = fmt(sq / pr, 2)
NUM["ratio.seq_blk"] = fmt(sq / bl, 2)
NUM["ratio.par_blk"] = fmt(pr / bl, 2)
ks = sorted(k[2] for k in S if k[0] == "limit")
ps = sorted(k[2] for k in S if k[0] == "pool")
best = min(ks, key=lambda k: S["limit", "limit", k]["med"])
NUM["limit.best_k"] = str(best)
NUM["limit.gap_pct"] = f"{(S['limit', 'limit', 1000]['med'] / S['limit', 'limit', best]['med'] - 1) * 100:.0f}"
NUM["limit.best_med"] = fmt(S["limit", "limit", best]["med"])
NUM["limit.best_sp"] = fmt(S["limit", "limit", 1]["med"] / S["limit", "limit", best]["med"], 2)
for k in ks:
    NUM[f"limit.sp.{k}"] = fmt(S["limit", "limit", 1]["med"] / S["limit", "limit", k]["med"], 2)
for p in ps:
    NUM[f"pool.sp.{p}"] = fmt(S["pool", "par", 1]["med"] / S["pool", "par", p]["med"], 2)
NUM["nreps.main"] = str(S["main", "seq", 1]["n"])
NUM["zero"] = (LAB / "logs/zero_files.txt").read_text().strip()
NUM["nreps.limit"] = str(S["limit", "limit", 1]["n"])

# ---- losowe kolejności z node1.js
runs, cur = [], None
for line in (LAB / "logs/no_wait.txt").read_text().splitlines():
    if line.startswith("---"):
        cur = []
        runs.append(cur)
    else:
        cur.append(line)
rows = []
for i, r in enumerate(runs, 1):
    rows.append(f"{i} & \\texttt{{{' '.join(r)}}} \\\\")
NUM["nowait.distinct"] = str(len({tuple(r[1:]) for r in runs}))
NUM["nowait.runs"] = str(len(runs))
NOWAIT = ("\\begin{table}[H]\n\\centering\n\\begin{tabular}{c|l}\n"
          "uruchomienie & kolejność wypisanych linii \\\\ \\hline\n" + "\n".join(rows) +
          "\n\\end{tabular}\n\\caption{Wyjście programu \\texttt{node1.js} w kolejnych uruchomieniach.}\n\\label{tab:nowait}\n\\end{table}")


def tbl_main():
    out = ["\\begin{table}[H]\n\\centering\n\\begin{tabular}{l|rrrrr}",
           "wariant & min & Q1 & mediana & Q3 & max \\\\ \\hline"]
    for name, key in (("blokująco (\\texttt{readFileSync})", ("main", "blocking", 0)),
                      ("strumienie, jeden po drugim", ("main", "seq", 1)),
                      ("strumienie, wszystkie naraz", ("main", "par", 0))):
        s = S[key]
        out.append(f"{name} & " + " & ".join(fmt(s[x]) for x in ("min", "q1", "med", "q3", "max")) + " \\\\")
    out.append("\\end{tabular}\n\\caption{Czas liczenia linii w " + NUM["files"] + " plikach [ms], " + NUM["nreps.main"] +
               " uruchomień każdego wariantu.}\n\\label{tab:main}\n\\end{table}")
    return "\n".join(out)


def tbl_limit():
    out = ["\\begin{table}[H]\n\\centering\n\\begin{tabular}{r|rrr|r}",
           "$k$ & Q1 & mediana & Q3 & przyspieszenie względem $k=1$ \\\\ \\hline"]
    for k in ks:
        s = S["limit", "limit", k]
        out.append(f"{k} & {fmt(s['q1'])} & {fmt(s['med'])} & {fmt(s['q3'])} & {NUM[f'limit.sp.{k}']} \\\\")
    out.append("\\end{tabular}\n\\caption{Limit $k$ plików przetwarzanych naraz: czas [ms], " + NUM["nreps.limit"] +
               " uruchomień.}\n\\label{tab:limit}\n\\end{table}")
    return "\n".join(out)


def tbl_pool():
    out = ["\\begin{table}[H]\n\\centering\n\\begin{tabular}{r|rrr|r}",
           "\\texttt{UV\\_THREADPOOL\\_SIZE} & Q1 & mediana & Q3 & przyspieszenie względem 1 \\\\ \\hline"]
    for p in ps:
        s = S["pool", "par", p]
        out.append(f"{p} & {fmt(s['q1'])} & {fmt(s['med'])} & {fmt(s['q3'])} & {NUM[f'pool.sp.{p}']} \\\\")
    out.append("\\end{tabular}\n\\caption{Wersja ,,wszystkie naraz'' dla różnych rozmiarów puli wątków libuv: czas [ms].}\n\\label{tab:pool}\n\\end{table}")
    return "\n".join(out)


def src(spec):
    path, rng, cap = spec.split("|")
    m = re.search(r"\\label\{([^}]*)\}", cap)
    lab = f", label={m.group(1)}" if m else ""
    cap = re.sub(r"\\label\{[^}]*\}", "", cap)
    lines = (LAB / path).read_text().splitlines()
    a, b = [int(x) for x in rng.split("-")]
    code = "\n".join(lines[a - 1:b])
    return f"\\needspace{{{min(int((b - a + 1) * 0.8) + 3, 9)}\\baselineskip}}\n\\begin{{lstlisting}}[caption={{{cap}}}{lab}, firstnumber={a}]\n{code}\n\\end{{lstlisting}}"


def log(spec, need=True):
    path, rng, cap = spec.split("|")
    lines = (LAB / path).read_text().splitlines()
    if rng != "all":
        a, b = [int(x) for x in rng.split("-")]
        lines = lines[a - 1:b]
    if path.endswith(("loop_promise.txt", "loop_waterfall.txt")):
        lines = [l for l in lines if not re.fullmatch(r"\d", l)]
    code = "\n".join(lines)
    ns = f"\\needspace{{{int(len(lines) * 0.7) + 3}\\baselineskip}}\n" if need else "\\nopagebreak\n"
    return f"{ns}\\begin{{lstlisting}}[language={{}}, numbers=none, basicstyle=\\ttfamily\\scriptsize, caption={{{cap}}}]\n{code}\n\\end{{lstlisting}}"


body = (HERE / "body.tex").read_text()
body = re.sub(r"^%%SRC (.*)$", lambda m: src(m.group(1)), body, flags=re.M)
body = re.sub(r"^%%LOGK (.*)$", lambda m: log(m.group(1), False), body, flags=re.M)
body = re.sub(r"^%%LOG (.*)$", lambda m: log(m.group(1)), body, flags=re.M)
body = body.replace("%%NOWAIT", NOWAIT).replace("%%TABLE_MAIN", tbl_main()).replace("%%TABLE_LIMIT", tbl_limit()).replace("%%TABLE_POOL", tbl_pool())
missing = []


def sub(m):
    k = m.group(1)
    if k not in NUM:
        missing.append(k)
        return "??"
    return NUM[k]


body = re.sub(r"\{\{([A-Za-z0-9_.]+)\}\}", sub, body)
if missing:
    sys.exit(f"brak kluczy: {missing}")

l4 = LAB4.read_text().splitlines()
pre = "\n".join(l4[:l4.index("\\author{Szymon Iwaniuk}")])
js = r"""
\setcounter{tocdepth}{1}

\lstdefinelanguage{JavaScript}{
  keywords={function,return,const,let,var,if,else,new,for,while,async,await,of,require,throw,true,false,null,undefined},
  sensitive=true, comment=[l]{//}, morecomment=[s]{/*}{*/},
  morestring=[b]', morestring=[b]", morestring=[b]`
}
\lstset{language=JavaScript}
"""
head = r"""\author{Szymon Iwaniuk}
\title{
    \includegraphics[height=45mm]{img/agh-logo.jpg}
    \vspace{10mm}
    \\
    Przetwarzanie asynchroniczne w Node.js}
\date{Teoria Współbieżności 2025/2026, laboratorium 9 \\ 11 grudnia 2026}

\begin{document}

\maketitle
\tableofcontents
\pagebreak
"""
out = LAB / "raport/sprawozdanie.tex"
out.write_text(pre + "\n" + js + "\n" + head + "\n" + body + "\n\\end{document}\n")
print("zapisano", out)
