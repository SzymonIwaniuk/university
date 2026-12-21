"""Testy: wyniki policzone ręcznie (część I) oraz porównania losowe między metodami."""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import traces as T  # noqa: E402

DATA = os.path.join(HERE, "..", "data")
RANDOM_CASES = 3000


def load(name, word=None):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return T.parse_input(f.read(), word)


def sym(*pairs):
    return frozenset(pairs) | frozenset((y, x) for x, y in pairs)


class HandResults(unittest.TestCase):
    """Wartości z ręcznych rozwiązań z części I sprawozdania."""

    def test_zad1_I_D(self):
        p = load("zad1.txt")
        self.assertEqual(p.independence, sym(("a", "d"), ("b", "c")))
        D = T.dependence(p.alphabet, p.independence)
        self.assertEqual(len(D), 12)
        self.assertEqual(D, T.dependence(p.alphabet, sym(("a", "d"), ("b", "c"))))

    def test_zad2_I(self):
        p = load("zad2.txt")
        self.assertEqual(p.independence, sym(("a", "d"), ("b", "e"), ("c", "d"), ("c", "f")))
        self.assertEqual(len(T.dependence(p.alphabet, p.independence)), 28)

    def test_explicit_equals_derived(self):
        for derived, explicit in (("zad1.txt", "zad1_I.txt"), ("zad2.txt", "zad2_I.txt")):
            a, b = load(derived), load(explicit)
            self.assertEqual((a.alphabet, a.independence, a.word), (b.alphabet, b.independence, b.word))

    def test_zad1_trace(self):
        p = load("zad1.txt")
        self.assertEqual(T.trace(p.word, p.independence),
                         sorted(["baadcb", "baadbc", "badacb", "badabc", "bdaacb", "bdaabc"]))

    def test_zad1_stack_states(self):
        p = load("zad1.txt")
        D = T.dependence(p.alphabet, p.independence)
        log = []
        T.fnf_stacks(p.word, p.alphabet, D, log)
        expected = [
            ("b", dict(a="*", b="b", c="", d="*")),
            ("c", dict(a="**", b="b", c="c", d="**")),
            ("d", dict(a="**", b="b*", c="c*", d="**d")),
            ("a", dict(a="**a", b="b**", c="c**", d="**d")),
            ("a", dict(a="**aa", b="b***", c="c***", d="**d")),
            ("b", dict(a="**aa*", b="b***b", c="c***", d="**d*")),
            (["b"], dict(a="**aa", b="b***", c="c***", d="**d")),
            (["a", "d"], dict(a="**a", b="b*", c="c*", d="**")),
            (["a"], dict(a="**", b="b", c="c", d="**")),
            (["b", "c"], dict(a="", b="", c="", d="")),
        ]
        self.assertEqual(log, expected)

    def test_zad1_fnf_and_graph(self):
        p = load("zad1.txt")
        res = T.analyse(p)
        self.assertEqual(T.fnf_string(res["fnf_stacks"]), "(b)(ad)(a)(bc)")
        self.assertEqual(T.fnf_string(res["fnf_graph"]), "(b)(ad)(a)(bc)")
        # wierzchołki 0..5 = b a a d c b
        self.assertEqual(res["reduced"], frozenset({(0, 1), (0, 3), (1, 2), (2, 4), (2, 5), (3, 4), (3, 5)}))
        self.assertEqual(len(res["full"]), 11)

    def test_zad2_fnf_and_graph(self):
        p = load("zad2.txt")
        res = T.analyse(p)
        self.assertEqual(len(res["trace"]), 27)
        self.assertEqual(T.fnf_string(res["fnf_stacks"]), "(ad)(cf)(c)(be)(b)")
        self.assertEqual(T.fnf_string(res["fnf_graph"]), "(ad)(cf)(c)(be)(b)")
        # wierzchołki 0..7 = a c d c f b b e
        self.assertEqual(res["reduced"], frozenset(
            {(0, 1), (0, 4), (1, 3), (2, 4), (3, 5), (3, 7), (4, 5), (4, 7), (5, 6)}))
        self.assertEqual(len(res["full"]), 21)

    def test_all_independent(self):
        p = load("niezalezne.txt")
        self.assertEqual(len(p.independence), 30)
        res = T.analyse(p)
        self.assertEqual(len(res["trace"]), 720)
        self.assertEqual(res["fnf_stacks"], [["a", "b", "c", "d", "e", "f"]])
        self.assertEqual(res["fnf_graph"], res["fnf_stacks"])
        self.assertEqual(res["reduced"], frozenset())

    def test_dot(self):
        p = load("zad1.txt")
        dot = T.to_dot(p.word, T.analyse(p)["reduced"])
        self.assertIn("1 [label=b]", dot)
        self.assertIn("3 -> 6", dot)
        self.assertTrue(dot.startswith("digraph g {"))


def linear_extensions(n, edges):
    preds = [0] * n
    for i, j in edges:
        preds[j] |= 1 << i
    count = [0] * (1 << n)
    count[0] = 1
    for mask in range(1 << n):
        if count[mask]:
            for v in range(n):
                if not (mask >> v) & 1 and (preds[v] & ~mask) == 0:
                    count[mask | (1 << v)] += count[mask]
    return count[(1 << n) - 1]


def closure(n, edges):
    reach = [set() for _ in range(n)]
    for i in range(n - 1, -1, -1):
        for a, b in edges:
            if a == i:
                reach[i] |= {b} | reach[b]
    return reach


class RandomChecks(unittest.TestCase):
    def test_random(self):
        rng = random.Random(10)
        for _ in range(RANDOM_CASES):
            k = rng.randint(2, 5)
            A = tuple("abcde"[:k])
            I = set()
            for x in A:
                for y in A:
                    if x < y and rng.random() < 0.4:
                        I |= {(x, y), (y, x)}
            I = frozenset(I)
            w = "".join(rng.choice(A) for _ in range(rng.randint(1, 9)))
            D = T.dependence(A, I)
            res = T.analyse(T.Problem(A, I, w, {}))
            n = len(w)
            # dwa algorytmy FNF zgodne (assert w analyse) i FNF jest wspólna dla całego śladu
            fnf = res["fnf_stacks"]
            for u in res["trace"]:
                self.assertEqual(T.fnf_stacks(u, A, D), fnf)
            # liczba słów śladu = liczba rozszerzeń liniowych zbioru częściowo uporządkowanego
            self.assertEqual(len(res["trace"]), linear_extensions(n, res["reduced"]))
            self.assertEqual(len(res["trace"]), linear_extensions(n, res["full"]))
            # redukcja zachowuje domknięcie przechodnie i jest minimalna
            self.assertEqual(closure(n, res["full"]), closure(n, res["reduced"]))
            for e in res["reduced"]:
                smaller = res["reduced"] - {e}
                self.assertNotEqual(closure(n, smaller), closure(n, res["full"]))
            # liczba warstw = długość najdłuższej ścieżki + 1
            depth = [1] * n
            for i in range(n):
                for a, b in res["reduced"]:
                    if b == i:
                        depth[i] = max(depth[i], depth[a] + 1)
            self.assertEqual(len(fnf), max(depth))
        sys.stderr.write(f"\n[losowe: {RANDOM_CASES} przypadków]\n")


class Cli(unittest.TestCase):
    def test_bad_input(self):
        with self.assertRaises(ValueError):
            T.build_problem(("a", "b"), "(a,a)", [], "ab")
        with self.assertRaises(ValueError):
            T.build_problem(("a", "b"), "(a,c)", [], "ab")
        with self.assertRaises(ValueError):
            T.build_problem(("a", "b"), "(a,b)", [], "abz")

    def test_main(self):
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            code = T.main(["--alphabet", "a b c d", "--independence", "(a,d) (b,c)", "--word", "baadcb"])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
