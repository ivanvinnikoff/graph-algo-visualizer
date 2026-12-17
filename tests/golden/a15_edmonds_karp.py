"""Еталон A15 (SPEC.md §A15): G-Flow без обмежень вершин, лк11-12 с.11 (сл.92).

Ітерація: (шлях, c_min, шари BFS {вершина: шар}, залишкова мережа після кроку {дуга: c_f},
штучні зворотні дуги (пунктир на сл.92)).
"""
EXAMPLE = "G-Flow"
PARAMS = {"source": "s", "target": "t"}

FRAME_TITLES = ["Початкова мережа", "Ітерація 1: c_min = 12", "Ітерація 2: c_min = 4", "Ітерація 3: c_min = 7",
                "Ітерація 4: s-t-шляху немає", "Network flow"]

_BASE = {"s>a": 16, "s>c": 13, "a>b": 12, "a>c": 10, "c>a": 4, "b>c": 9, "c>d": 14, "d>b": 7, "b>t": 20, "d>t": 4}
_R1 = {**{k: v for k, v in _BASE.items() if k != "a>b"}, "s>a": 4, "a>s": 12, "b>a": 12, "b>t": 8, "t>b": 12}
_R2 = {**{k: v for k, v in _R1.items() if k != "d>t"}, "s>c": 9, "c>s": 4, "c>d": 10, "d>c": 4, "t>d": 4}
_R3 = {**{k: v for k, v in _R2.items() if k != "d>b"}, "s>c": 2, "c>s": 11, "c>d": 3, "d>c": 11, "b>d": 7,
       "b>t": 1, "t>b": 19}

ITERATIONS = [
    (["s", "a", "b", "t"], 12, {"s": 0, "a": 1, "c": 1, "b": 2, "d": 2, "t": 3}, _R1, {"a>s", "b>a", "t>b"}),
    (["s", "c", "d", "t"], 4, {"s": 0, "a": 1, "c": 1, "d": 2, "b": 3, "t": 3}, _R2,
     {"a>s", "b>a", "t>b", "c>s", "d>c", "t>d"}),
    (["s", "c", "d", "b", "t"], 7, {"s": 0, "a": 1, "c": 1, "d": 2, "b": 3, "t": 4}, _R3,
     {"a>s", "b>a", "t>b", "c>s", "d>c", "t>d", "b>d"}),
]
LAST_BFS = {"s": 0, "a": 1, "c": 1, "d": 2}       # «Iteration 4. Residual network is not connected»

FLOW = {"s>a": 12, "s>c": 11, "a>b": 12, "c>d": 11, "d>b": 7, "b>t": 19, "d>t": 4}
ZERO_FLOW = {"a>c": "10", "c>a": "4", "b>c": "9"}  # блакитні з підписом c на «Network flow»
MAX_FLOW = 23
