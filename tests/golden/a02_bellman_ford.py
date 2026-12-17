"""Еталон A2 (SPEC.md §A2): G-BF, s=a, лк01-06 с.32 — мітки після кожного проходу.

Порядок дуг — зі слайда (дуги джерела останні), Q-04: задається параметром edge_order.
"""
from smgn.examples import BF_SLIDE_ORDER

INF = "inf"
EXAMPLE = "G-BF"
PARAMS = {"source": "a", "edge_order": BF_SLIDE_ORDER}

FRAMES = [
    ("Ініціалізація", {"a": 0, "b": INF, "c": INF, "d": INF, "e": INF}),
    ("Прохід 1", {"a": 0, "b": 6, "c": INF, "d": 7, "e": INF}),
    ("Прохід 2", {"a": 0, "b": 6, "c": 4, "d": 7, "e": 2}),
    ("Прохід 3", {"a": 0, "b": 2, "c": 4, "d": 7, "e": 2}),
    ("Прохід 4", {"a": 0, "b": 2, "c": 4, "d": 7, "e": -2}),
    ("Перевірка на від'ємний цикл", {"a": 0, "b": 2, "c": 4, "d": 7, "e": -2}),
]

# порядок «рядок за рядком» (a→b, a→d, b→c, …) — SPEC: після проходу 1 вже b6 c4 d7 e2
ROW_ORDER = "a b, a d, b c, b d, b e, c b, d c, d e, e a, e c"
ROW_ORDER_PASS1 = {"a": 0, "b": 6, "c": 4, "d": 7, "e": 2}
