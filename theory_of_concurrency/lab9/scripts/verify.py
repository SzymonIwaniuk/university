"""Sprawdza wyniki zadania 2: liczby linii z programu Node.js kontra niezależne zliczanie w Pythonie."""
import re
import sys
from pathlib import Path

NEWLINE = re.compile(r"\r\n|[\n\r\u0085\u2028\u2029]")


def parse(path, tree):
    counts, total = {}, None
    for line in Path(path).read_text().splitlines():
        if line.startswith("TOTAL "):
            total = int(line.split()[1])
        else:
            f, c = line.rsplit(" ", 1)
            counts[f] = int(c)
    return counts, total


tree = Path(sys.argv[1])
ref = {}
for p in sorted(tree.rglob("*")):
    if p.is_file():
        text = p.read_bytes().decode("utf-8", errors="replace")
        ref[str(p.relative_to(tree))] = len(NEWLINE.findall(text))
ref_total = sum(ref.values())
print(f"python: {len(ref)} files, sum {ref_total}")
ok = True
for name in sys.argv[2:]:
    counts, total = parse(name, tree)
    same = counts == ref and total == ref_total == sum(counts.values())
    ok &= same
    print(f"{name}: {len(counts)} files, sum {total}, matches Python file by file: {same}")
sys.exit(0 if ok else 1)
