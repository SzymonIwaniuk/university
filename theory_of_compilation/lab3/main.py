import sys
from scanner import Scanner
from Mparser import Mparser
import TreePrinter


if __name__ == '__main__':

    filename = sys.argv[1] if len(sys.argv) > 1 else "example1.m"
    with open(filename, "r") as file:
        text = file.read()


    lexer = Scanner()
    parser = Mparser()

    ast = parser.parse(lexer.tokenize(text))
    if ast is not None and not parser.errors:
        ast.printTree()
