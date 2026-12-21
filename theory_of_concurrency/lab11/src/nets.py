"""Definicje sieci użytych w sprawozdaniu wraz z układem rysunku (cm)."""
from petri import Net


class Spec:
    """Sieć + opis graficzny: miejsca/przejścia z pozycjami i opisami."""

    def __init__(self, key, title, places, transitions, pre, post, m0,
                 bends=None, gpos=None, gbends=None):
        # places: (id, opis, x, y, pozycja etykiety)
        # transitions: (id, opis, x, y, kąt obrotu, pozycja etykiety)
        self.key = key
        self.title = title
        self.pdesc = {p[0]: p for p in places}
        self.tdesc = {t[0]: t for t in transitions}
        self.net = Net(key, [p[0] for p in places], [t[0] for t in transitions],
                       pre, post, m0)
        self.bends = bends or {}
        self.gpos = gpos          # znakowanie -> (x, y) w rysunku grafu
        self.gbends = gbends or {}  # (znakowanie, znakowanie) -> zakrzywienie
        self.nscale = 0.85         # skala rozmieszczenia sieci w rysunku
        self.gw = "19mm"           # szerokość węzła grafu


def light():
    r = 1.7
    return Spec(
        "swiatla", "Sygnalizacja świetlna",
        [("P0", "zielone", 0, r, "above"),
         ("P1", "żółte", 1.47 * 1.0, -0.85, "right"),
         ("P2", "czerwone", -1.47, -0.85, "left")],
        [("T0", "", 1.47, 0.85, 30, "right"),
         ("T1", "", 0, -r, 90, "below"),
         ("T2", "", -1.47, 0.85, -30, "left")],
        {"T0": {"P0": 1}, "T1": {"P1": 1}, "T2": {"P2": 1}},
        {"T0": {"P1": 1}, "T1": {"P2": 1}, "T2": {"P0": 1}},
        (1, 0, 0))


def process():
    return Spec(
        "proces", "Cykl życia procesu",
        [("P0", "nowy", 0, 0, "below"),
         ("P1", "gotowy", 3.4, 0, "below right"),
         ("P2", "działający", 6.8, 0, "below right"),
         ("P3", "oczekujący", 5.1, -3.0, "below"),
         ("P4", "zakończony", 10.2, 0, "below")],
        [("T0", "przyjęcie", 1.7, 0, 90, "above"),
         ("T1", "przydział", 5.1, 0, 90, "above"),
         ("T2", "wywłaszczenie", 5.1, 1.5, 90, "above"),
         ("T3", "blokada", 6.5, -1.5, 45, "right"),
         ("T4", "wybudzenie", 2.9, -1.5, -45, "left"),
         ("T5", "koniec", 8.5, 0, 90, "above"),
         ("T6", "recykling", 5.1, 3.0, 90, "above")],
        {"T0": {"P0": 1}, "T1": {"P1": 1}, "T2": {"P2": 1}, "T3": {"P2": 1},
         "T4": {"P3": 1}, "T5": {"P2": 1}, "T6": {"P4": 1}},
        {"T0": {"P1": 1}, "T1": {"P2": 1}, "T2": {"P1": 1}, "T3": {"P3": 1},
         "T4": {"P1": 1}, "T5": {"P4": 1}, "T6": {"P0": 1}},
        (1, 0, 0, 0, 0))


def irreversible():
    return Spec(
        "nieodwracalna", "Sieć nieodwracalna",
        [("P0", "", 0, 1.8, "left"), ("P1", "", 2.4, 0, "right"),
         ("P2", "", 0, -1.8, "left"), ("P3", "", 5.0, 0, "right")],
        [("T0", "", 2.4, 1.8, 0, "above"), ("T1", "", 2.4, -1.8, 0, "below"),
         ("T2", "", -1.8, 0, 90, "left")],
        {"T0": {"P0": 1, "P3": 1}, "T1": {"P1": 1}, "T2": {"P2": 1}},
        {"T0": {"P1": 1, "P3": 1}, "T1": {"P2": 1, "P3": 1}, "T2": {"P0": 1}},
        (0, 1, 0, 1))


def mutex():
    return Spec(
        "wykluczanie", "Wzajemne wykluczanie dwóch procesów",
        [("P0", "A: lokalnie", 0, 4.8, "left"),
         ("P1", "A: czeka", 0, 2.4, "left"),
         ("P2", "A: sekcja", 0, 0, "left"),
         ("P3", "B: lokalnie", 7.2, 4.8, "right"),
         ("P4", "B: czeka", 7.2, 2.4, "right"),
         ("P5", "B: sekcja", 7.2, 0, "right"),
         ("P6", "muteks", 3.6, 1.2, "below")],
        [("T0", "żądanie", 0, 3.6, 0, "left"),
         ("T1", "wejście", 0, 1.2, 0, "left"),
         ("T2", "wyjście", 0, -1.4, 0, "left"),
         ("T3", "żądanie", 7.2, 3.6, 0, "right"),
         ("T4", "wejście", 7.2, 1.2, 0, "right"),
         ("T5", "wyjście", 7.2, -1.4, 0, "right")],
        {"T0": {"P0": 1}, "T1": {"P1": 1, "P6": 1}, "T2": {"P2": 1},
         "T3": {"P3": 1}, "T4": {"P4": 1, "P6": 1}, "T5": {"P5": 1}},
        {"T0": {"P1": 1}, "T1": {"P2": 1}, "T2": {"P0": 1, "P6": 1},
         "T3": {"P4": 1}, "T4": {"P5": 1}, "T5": {"P3": 1, "P6": 1}},
        (1, 0, 0, 1, 0, 0, 1),
        bends={("T2", "P0"): "bend right=55", ("T5", "P3"): "bend left=55"})


def _prodcons(key, title, bounded, cap=3):
    if bounded:
        places = [("P0", "P: wytwarza", 0, 3.2, "left"),
                  ("P1", "P: gotowy", 0, 0, "left"),
                  ("P2", "K: gotowy", 9.6, 0, "right"),
                  ("P3", "K: przetwarza", 9.6, 3.2, "right"),
                  ("P4", "bufor: zajęte", 4.8, 2.0, "above"),
                  ("P5", "bufor: wolne", 4.8, -1.6, "below")]
        trans = [("T0", "produkcja", 0, 1.6, 0, "left"),
                 ("T1", "wstawienie", 2.4, 0, 90, "below"),
                 ("T2", "pobranie", 7.2, 0, 90, "below"),
                 ("T3", "konsumpcja", 9.6, 1.6, 0, "right")]
        pre = {"T0": {"P0": 1}, "T1": {"P1": 1, "P5": 1},
               "T2": {"P2": 1, "P4": 1}, "T3": {"P3": 1}}
        post = {"T0": {"P1": 1}, "T1": {"P0": 1, "P4": 1},
                "T2": {"P3": 1, "P5": 1}, "T3": {"P2": 1}}
        m0 = (1, 0, 1, 0, 0, cap)
    else:
        places = [("P0", "P: wytwarza", 0, 3.2, "left"),
                  ("P1", "P: gotowy", 0, 0, "left"),
                  ("P2", "bufor", 4.8, 0, "below"),
                  ("P3", "K: gotowy", 9.6, 0, "right"),
                  ("P4", "K: przetwarza", 9.6, 3.2, "right")]
        trans = [("T0", "produkcja", 0, 1.6, 0, "left"),
                 ("T1", "wstawienie", 2.4, 0, 90, "below"),
                 ("T2", "pobranie", 7.2, 0, 90, "below"),
                 ("T3", "konsumpcja", 9.6, 1.6, 0, "right")]
        pre = {"T0": {"P0": 1}, "T1": {"P1": 1},
               "T2": {"P3": 1, "P2": 1}, "T3": {"P4": 1}}
        post = {"T0": {"P1": 1}, "T1": {"P0": 1, "P2": 1},
                "T2": {"P4": 1}, "T3": {"P3": 1}}
        m0 = (1, 0, 0, 1, 0)
    return Spec(key, title, places, trans, pre, post, m0)


def bounded_pc():
    return _prodcons("ograniczony", "Producent i konsument, bufor pojemności 3", True)


def unbounded_pc():
    return _prodcons("nieograniczony", "Producent i konsument, bufor nieograniczony", False)


def deadlock():
    s = 0.0125

    def P(i, d, x, y, pos):
        return (i, d, x * s, -y * s, pos)

    def T(i, x, y, rot, pos):
        return (i, "", x * s, -y * s, rot, pos)
    return Spec(
        "zakleszczenie", "Sieć z zakleszczeniem",
        [P("P0", "", 330, 30, "above"), P("P1", "", 150, 210, "left"),
         P("P2", "", 375, 285, "below"), P("P3", "", 540, 285, "below"),
         P("P4", "", 765, 195, "right"), P("P5", "", 540, 45, "above")],
        [T("T0", 225, 120, 0, "above"), T("T1", 360, 120, 0, "right"),
         T("T2", 255, 258, 0, "below"), T("T3", 540, 120, 0, "left"),
         T("T4", 705, 105, 0, "above"), T("T5", 675, 270, 0, "below")],
        {"T0": {"P0": 1}, "T1": {"P0": 1}, "T2": {"P1": 1, "P2": 1},
         "T3": {"P5": 1}, "T4": {"P5": 1}, "T5": {"P3": 1, "P4": 1}},
        {"T0": {"P1": 1}, "T1": {"P3": 1}, "T2": {"P0": 1, "P5": 1},
         "T3": {"P2": 1}, "T4": {"P4": 1}, "T5": {"P0": 1, "P5": 1}},
        (1, 0, 0, 0, 0, 1))


def _gpos():
    """Układy rysunków grafów (współrzędne w cm) dla poszczególnych sieci."""
    om = float("inf")
    light_ = {(1, 0, 0): (0, 0), (0, 1, 0): (2.6, -2.2), (0, 0, 1): (-2.6, -2.2)}
    proc = {(1, 0, 0, 0, 0): (0, 0), (0, 1, 0, 0, 0): (3.2, 0),
            (0, 0, 1, 0, 0): (6.4, 0), (0, 0, 0, 1, 0): (4.8, -2.2),
            (0, 0, 0, 0, 1): (9.6, 0)}
    irr = {(0, 1, 0, 1): (0, 0), (0, 0, 1, 2): (3.2, 0), (1, 0, 0, 2): (6.4, 0),
           (0, 1, 0, om): (9.6, 0), (0, 0, 1, om): (12.8, 1.3),
           (1, 0, 0, om): (12.8, -1.3)}
    unb = {(1, 0, 0, 1, 0): (0, 0), (0, 1, 0, 1, 0): (3.2, 0),
           (1, 0, om, 1, 0): (6.8, 0), (0, 1, om, 1, 0): (6.8, -2.2),
           (1, 0, om, 0, 1): (10.8, 0), (0, 1, om, 0, 1): (10.8, -2.2)}

    def mutex_(m):
        a = m[0:3].index(1)
        b = m[3:6].index(1)
        return (a * 3.6, -b * 2.2)

    def bounded_(m):
        # kolumna: 2*(zajęte) + stan konsumenta, wiersz: stan producenta
        return ((2 * m[4] + m[3]) * 2.3, -m[1] * 2.0)

    def dead_(m):
        l = 0 if m[1] else 2 if m[3] else 1   # P1 | P0 | P3
        r = 0 if m[2] else 2 if m[4] else 1   # P2 | P5 | P4
        return (l * 4.0, -r * 2.2)
    return {"swiatla": light_.get, "proces": proc.get, "nieodwracalna": irr.get,
            "wykluczanie": mutex_, "ograniczony": bounded_,
            "nieograniczony": unb.get, "zakleszczenie": dead_}


def all_specs():
    specs = [light(), process(), irreversible(), mutex(), bounded_pc(),
             unbounded_pc(), deadlock()]
    gp = _gpos()
    for s in specs:
        s.gpos = gp[s.key]
    # zakrzywienia wybranych krawędzi grafów: (znakowanie źródła, docelowe)
    om = float("inf")
    specs[1].gbends = {((0, 0, 0, 0, 1), (1, 0, 0, 0, 0)): "bend right=30"}
    specs[3].gbends = _mutex_bends
    specs[1].nscale = 1.1
    specs[6].nscale = 1.0
    specs[3].nscale = 0.8
    specs[4].gw = "16mm"
    return specs


def _mutex_bends(g, pos):
    """Krawędzie "zawijające" (z sekcji krytycznej do stanu lokalnego)
    rysujemy łukiem poza siatką znakowań."""
    out = {}
    for s, j, d in g.edges:
        dx = pos[d][0] - pos[s][0]
        dy = pos[d][1] - pos[s][1]
        if abs(dx) > 4 and dy == 0:
            out[(s, d)] = "bend right=45" if dx < 0 else "bend left=45"
        elif abs(dy) > 3 and dx == 0:
            out[(s, d)] = "bend left=70" if dy > 0 else "bend right=70"
    return out
