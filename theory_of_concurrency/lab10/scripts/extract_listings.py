"""Wycina z src/traces.py fragmenty między znacznikami '# >>> nazwa' i '# <<< nazwa'
do raport/gen/nazwa.py, żeby listingi w raporcie zawsze zgadzały się z kodem."""
import os
import re
import sys

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
src = open(os.path.join(root, "src", "traces.py"), encoding="utf-8").read().splitlines()
out_dir = os.path.join(root, "raport", "gen")
os.makedirs(out_dir, exist_ok=True)
name, buf, found = None, [], []
for line in src:
    m = re.fullmatch(r"# (>>>|<<<) (\w+)", line.strip())
    if m and m.group(1) == ">>>":
        name, buf = m.group(2), []
    elif m and m.group(1) == "<<<":
        with open(os.path.join(out_dir, name + ".py"), "w", encoding="utf-8") as f:
            while buf and not buf[-1].strip():
                buf.pop()
            out = []
            for ln in buf:  # kolejne puste wiersze scalamy w jeden
                if ln.strip() or (out and out[-1].strip()):
                    out.append(ln)
            f.write("\n".join(out) + "\n")
        found.append(name)
        name = None
    elif name:
        buf.append(line)
if sorted(found) != ["redukcja", "stosy"]:
    sys.exit(f"brak znaczników: znaleziono {found}")
