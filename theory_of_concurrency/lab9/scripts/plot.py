"""Wykresy z csv/times.csv (bench.js) -> plots/; wypisuje liczby użyte w sprawozdaniu."""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
out = ROOT / "plots"
out.mkdir(exist_ok=True)
for stale in out.glob("*.png"):
    stale.unlink()

data = defaultdict(list)
total_lines, nfiles, walk = set(), set(), []
with open(ROOT / "csv" / "times.csv") as f:
    for r in csv.DictReader(f):
        data[r["experiment"], r["variant"], int(r["param"])].append(float(r["count_ms"]))
        total_lines.add(int(r["total_lines"]))
        nfiles.add(int(r["files"]))
        walk.append(float(r["walk_ms"]))
assert len(total_lines) == 1 and len(nfiles) == 1, "sumy linii musza byc identyczne we wszystkich uruchomieniach"


def stats(v):
    a = np.array(v)
    q1, med, q3 = np.percentile(a, [25, 50, 75])
    return dict(n=len(a), min=a.min(), q1=q1, med=med, q3=q3, max=a.max())


S = {k: stats(v) for k, v in data.items()}
COLOR = {"blocking": "tab:gray", "seq": "tab:blue", "par": "tab:green"}
LABEL = {"blocking": "blokująco\n(readFileSync)", "seq": "strumienie,\njeden po drugim", "par": "strumienie,\nwszystkie naraz"}
rng = np.random.default_rng(0)

# ---------- 1. wersja sekwencyjna vs równoległa
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for i, v in enumerate(("blocking", "seq", "par")):
    vals = data["main", v, {"blocking": 0, "seq": 1, "par": 0}[v]]
    s = S["main", v, {"blocking": 0, "seq": 1, "par": 0}[v]]
    ax.bar(i, s["med"], 0.55, color=COLOR[v], alpha=0.55)
    ax.vlines(i, s["q1"], s["q3"], color="black", lw=3)
    ax.plot([i, i], [s["min"], s["max"]], color="black", lw=1, marker="_", ms=10)
    ax.scatter(i + rng.uniform(-0.18, 0.18, len(vals)), vals, s=9, color="black", alpha=0.45, zorder=3)
    ax.text(i + 0.32, s["med"], f"{s['med']:.0f} ms", va="center", fontsize=9)
ax.set_xticks(range(3), [LABEL[v] for v in ("blocking", "seq", "par")], fontsize=9)
ax.set_ylabel("czas liczenia linii [ms]")
ax.set_xlim(-0.6, 2.9)
ax.grid(True, axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(out / "main.png", dpi=140, bbox_inches="tight")
plt.close(fig)

# ---------- 2. limit współbieżności i rozmiar puli wątków
fig, ax = plt.subplots(1, 2, figsize=(11, 3.7))
ks = sorted(k[2] for k in S if k[0] == "limit")
a = ax[0]
a.plot(ks, [S["limit", "limit", k]["med"] for k in ks], "-o", ms=4, color="tab:green")
a.fill_between(ks, [S["limit", "limit", k]["q1"] for k in ks], [S["limit", "limit", k]["q3"] for k in ks],
               color="tab:green", alpha=0.25, label="rozstęp międzykwartylowy (IQR)")
a.axhline(S["main", "seq", 1]["med"], ls="--", color="tab:blue", lw=1, label="jeden po drugim (mediana)")
a.set_xscale("log", base=2)
a.set_xticks(ks, [str(k) for k in ks], fontsize=8)
a.set_xlabel("maksymalna liczba plików przetwarzanych naraz")
a.set_ylabel("czas liczenia linii [ms]")
a.grid(True, alpha=0.3)
a.legend(fontsize=8)
ps = sorted(k[2] for k in S if k[0] == "pool")
a = ax[1]
a.plot(ps, [S["pool", "par", p]["med"] for p in ps], "-o", ms=4, color="tab:green")
a.fill_between(ps, [S["pool", "par", p]["q1"] for p in ps], [S["pool", "par", p]["q3"] for p in ps],
               color="tab:green", alpha=0.25, label="rozstęp międzykwartylowy (IQR)")
a.set_xscale("log", base=2)
a.set_xticks(ps, [str(p) for p in ps])
a.set_xlabel("UV_THREADPOOL_SIZE (wszystkie pliki naraz)")
a.set_ylabel("czas liczenia linii [ms]")
a.grid(True, alpha=0.3)
a.legend(fontsize=8)
fig.tight_layout()
fig.savefig(out / "limits.png", dpi=140, bbox_inches="tight")
plt.close(fig)

# ---------- liczby do sprawozdania
print(f"== plików {nfiles.pop()}, suma linii {total_lines.pop()}, walkdir mediana {np.median(walk):.1f} ms (min {min(walk):.1f}, max {max(walk):.1f})")
print("== czas liczenia [ms]: n min q1 med q3 max")
for k in sorted(S):
    s = S[k]
    print(f"{k[0]:6s} {k[1]:9s} param={k[2]:<5d} n={s['n']:<3d} {s['min']:7.1f} {s['q1']:7.1f} {s['med']:7.1f} {s['q3']:7.1f} {s['max']:7.1f}")
seq, par, blk = S["main", "seq", 1]["med"], S["main", "par", 0]["med"], S["main", "blocking", 0]["med"]
print(f"== przyspieszenie seq/par (mediany) {seq / par:.2f}, blocking/par {blk / par:.2f}, seq/blocking {seq / blk:.2f}")
best = min(ks, key=lambda k: S["limit", "limit", k]["med"])
print(f"== najlepszy limit: {best}, {S['limit', 'limit', best]['med']:.1f} ms")
print("== limit: przyspieszenie względem k=1 (mediany)")
for k in ks:
    print(f"k={k:<5d} {S['limit', 'limit', 1]['med'] / S['limit', 'limit', k]['med']:.2f}")
print("== pula wątków: przyspieszenie względem 1 wątku")
for p in ps:
    print(f"pool={p:<3d} {S['pool', 'par', 1]['med'] / S['pool', 'par', p]['med']:.2f}")
print("saved", *sorted(p.name for p in out.glob("*.png")))
