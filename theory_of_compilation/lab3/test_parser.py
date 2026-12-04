import io
import os
from contextlib import redirect_stdout

from scanner import Scanner
from Mparser import Mparser
import TreePrinter

for name in sorted(os.listdir(".")):
    if not (name.startswith("example") and name.endswith(".m")):
        continue

    text = open(name).read()
    output = io.StringIO()
    with redirect_stdout(output):
        parser = Mparser()
        ast = parser.parse(Scanner().tokenize(text))
        if ast is not None and not parser.errors:
            ast.printTree()

    actual = [line for line in output.getvalue().splitlines() if line.strip()]
    expected = [line.rstrip("\r\n") for line in open(name[:-2] + ".tree", newline="") if line.strip()]

    print(("OK   " if actual == expected else "FAIL ") + name)
    if actual != expected:
        for a, e in zip(actual, expected):
            if a != e:
                print(f"  expected {e!r}, got {a!r}")
                break
        if len(actual) != len(expected):
            print(f"  expected {len(expected)} lines, got {len(actual)}")
