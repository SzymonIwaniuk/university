import io
import re
from contextlib import redirect_stdout

from scanner import Scanner
from Mparser import Mparser
from TypeChecker import TypeChecker

expected = {
    "example1.m": [],
    "init.m": [3],
    "control_transfer.m": [4, 8],
    "opers.m": [2, 20],
    "opers_fixed.m": [4, 8, 13, 17, 20, 20, 21],
}

for name, lines in expected.items():
    output = io.StringIO()
    with redirect_stdout(output):
        ast = Mparser().parse(Scanner().tokenize(open(name).read()))
        if ast is not None:
            TypeChecker().visit(ast)

    found = [int(n) for n in re.findall(r"[Ll]ine (\d+)", output.getvalue())]
    print(("OK   " if found == lines else "FAIL ") + name)
    if found != lines:
        print(f"  expected lines {lines}, got {found}")
        print(output.getvalue(), end="")
