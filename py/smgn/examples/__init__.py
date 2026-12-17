"""Еталонні графи лекцій: текст вводу + позиції «як на слайді» (0..1).

params — параметри за алгоритмами (id плагіна); layouts — позиції для інших груп розкладки
(наприклад, дерево в Джонсоні); позиції вершин, яких немає у вводі (нова вершина 5 у
Джонсоні), лежать у positions разом з рештою.
"""

BF_SLIDE_ORDER = "b c, b d, b e, c b, d c, d e, e c, e a, a b, a d"
# шляхи Форда–Фалкерсона зі сл.87–88 (Q-22: жодне просте правило їх не дає)
FF_SLIDE_PATHS = "s a b c d t; s a c d b t; s c b t; s a b t; s c a b t"
# вершини перших кадрів push-relabel на сл.103, що узгоджуються з правилами (Q-26, Q-27); далі — FIFO
PR_SLIDE_SCRIPT = "a c b d d b c a"

EXAMPLES = {
    "G5": {
        "title": "G5 — Дейкстра і k-шляхи (лк01-06 с.28; лк07-10 с.3, 7)",
        "format": "edges", "directed": False,
        "text": "a b 1\na c 9\na d 14\nb c 10\nb e 15\nc d 2\nc e 11\nd f 9\ne f 6\n",
        "params": {"dijkstra": {"source": "a"}, "bellman_ford": {"source": "a"},
                   "floyd_warshall": {}, "matrix_mult": {}, "johnson": {},
                   "k_shortest": {"source": "a", "k": 2}, "yen": {"source": "a", "target": "f", "k": 3},
                   "kp_undirected": {"source": "a", "target": "f"},
                   "kp_directed": {"source": "a", "target": "f"}},
        # координати з кадру 0 слайда с.28 (вершини a,b,c,d,e,f)
        "positions": {"a": [0.50, 0.00], "b": [0.00, 0.32], "c": [0.50, 0.62],
                      "d": [1.00, 0.36], "e": [0.12, 1.00], "f": [0.75, 1.00]},
    },
    "G-BF": {
        "title": "G-BF — приклад Беллмана–Форда (лк01-06 с.32)",
        "format": "edges", "directed": True,
        # рядки впорядковано так, щоб вершини йшли a,b,c,d,e; порядок проходу задає edge_order
        "text": "a b 6\nb c 5\nc b -2\na d 7\nb d 8\nd c -3\nb e -4\nd e 9\ne a 2\ne c 7\n",
        "params": {"bellman_ford": {"source": "a", "edge_order": BF_SLIDE_ORDER},
                   "floyd_warshall": {}, "matrix_mult": {}, "johnson": {}},
        "positions": {"a": [0.00, 0.50], "b": [0.42, 0.06], "c": [0.95, 0.06],
                      "d": [0.42, 0.94], "e": [0.95, 0.94]},
    },
    "G-CLRS-5": {
        "title": "G-CLRS-5 — множення матриць (лк01-06 с.35, 37)",
        "format": "matrix", "directed": True,
        # матриця суміжності з с.35 (0 — немає дуги), вершини 1..5 як на с.37
        "text": "0 3 8 0 -4\n0 0 0 1 7\n0 4 0 0 0\n2 0 -5 0 0\n0 0 0 6 0\n",
        "params": {"matrix_mult": {"variant": "plain"}, "floyd_warshall": {}, "johnson": {},
                   "bellman_ford": {"source": "1"}},
        "positions": {"1": [0.05, 0.32], "2": [0.50, 0.00], "3": [0.95, 0.32],
                      "4": [0.78, 1.00], "5": [0.22, 1.00]},
    },
    "G4": {
        "title": "G4 — Флойд–Уоршелл і Джонсон (лк01-06 с.41, 47)",
        "format": "matrix", "directed": True,
        "text": "0 3 8 0\n0 0 0 1\n0 4 0 0\n2 0 -5 0\n",
        "params": {"floyd_warshall": {}, "johnson": {}, "matrix_mult": {},
                   "bellman_ford": {"source": "1"}},
        "positions": {"1": [0.00, 0.40], "2": [0.50, 0.00], "3": [1.00, 0.40],
                      "4": [0.50, 0.80], "5": [0.50, 1.08]},
        "layouts": {"johnson.tree": {"5": [0.35, 1.00], "1": [0.05, 0.55], "4": [0.60, 0.78],
                                     "3": [0.82, 0.35], "2": [0.48, 0.05]}},
    },
    "G-Yen": {
        "title": "G-Yen — алгоритм Йєна (лк07-10 с.13, сл.60)",
        "format": "edges", "directed": True,
        "text": "a b 3\na c 2\nb d 4\nc b 1\nc d 2\nc e 3\nd e 2\nd f 1\ne f 2\n",
        "params": {"yen": {"source": "a", "target": "f", "k": 3},
                   "k_shortest": {"source": "a", "k": 3}, "dijkstra": {"source": "a"}},
        "positions": {"a": [0.00, 0.53], "b": [0.35, 0.00], "c": [0.35, 1.00],
                      "d": [0.70, 0.00], "e": [0.70, 1.00], "f": [1.00, 0.50]},
    },
    "G-W": {
        "title": "G-W — найширші шляхи (лк07-10 с.19, 23; сл.66, 70)",
        "format": "edges", "directed": False,
        "text": "a b 11\na c 8\na d 35\nb c 3\nb e 46\nc d 29\nc f 31\nd f 17\ne f 40\ne g 15\nf g 53\n",
        "params": {"widest_container": {"source": "a"}, "widest_buckets": {"source": "a"},
                   "widest_binheap": {"source": "a"}, "dijkstra": {"source": "a"},
                   "kp_undirected": {"source": "a", "target": "g"}, "kp_directed": {"source": "a", "target": "g"}},
        # координати з малюнка сл.66 (кадр 1)
        "positions": {"a": [0.50, 0.00], "b": [0.00, 0.22], "c": [0.40, 0.48],
                      "d": [0.88, 0.22], "e": [0.10, 0.70], "f": [0.82, 0.68], "g": [0.46, 1.00]},
        "layouts": {"heap": {"h:1": [0.50, 0.00], "h:2": [0.25, 0.34], "h:3": [0.75, 0.34],
                             "h:4": [0.125, 0.68], "h:5": [0.375, 0.68], "h:6": [0.625, 0.68],
                             "h:7": [0.875, 0.68]}},
    },
    "G-KPd": {
        "title": "G-KPd — Кайбель–Пейнхардт, орієнтований (лк07-10 с.32, сл.79)",
        "format": "edges", "directed": True,
        # напрямки дуг звірено з малюнком сл.79 у збільшенні (Q-24)
        "text": ("a b 7\na d 6\na e 7\nb c 3\nb d 9\nb f 8\nc f 4\nd e 5\nd g 1\nd h 8\n"
                 "e b 1\ne c 2\ne f 8\ne h 2\ne i 9\nf h 1\nf i 7\ng e 2\ng h 4\nh i 3\n"),
        "params": {"kp_directed": {"source": "a", "target": "i"},
                   "widest_container": {"source": "a"}},
        # сітка 3×3 з малюнка сл.79
        "positions": {"g": [0.00, 0.00], "h": [0.50, 0.00], "i": [1.00, 0.00],
                      "d": [0.00, 0.50], "e": [0.50, 0.50], "f": [1.00, 0.50],
                      "a": [0.00, 1.00], "b": [0.50, 1.00], "c": [1.00, 1.00]},
    },
    "G-Conn": {
        "title": "G-Conn — перевірка s-t-зв'язності (лк07-10 с.34, сл.81)",
        "format": "edges", "directed": True,
        "text": "a b\na d\nb f\nc f\nd g\ne b\ne c\ne f\ne i\nf h\ng b\ng e\nh i\n",
        "params": {"st_connectivity": {"source": "a", "target": "i"}},
        "positions": {"g": [0.00, 0.00], "h": [0.50, 0.00], "i": [1.00, 0.00],
                      "d": [0.00, 0.50], "e": [0.50, 0.50], "f": [1.00, 0.50],
                      "a": [0.00, 1.00], "b": [0.50, 1.00], "c": [1.00, 1.00]},
    },
    "G-Flow": {
        "title": "G-Flow — максимальний потік (лк11-12 с.6, 11, 13; сл.87, 92, 94)",
        "format": "edges", "directed": True,
        "text": "s a 16\ns c 13\na b 12\na c 10\nc a 4\nb c 9\nc d 14\nd b 7\nb t 20\nd t 4\n",
        "params": {"ford_fulkerson": {"source": "s", "target": "t", "path_rule": "script",
                                      "script": FF_SLIDE_PATHS},
                   "edmonds_karp": {"source": "s", "target": "t"},
                   "dinic": {"source": "s", "target": "t"},
                   "push_relabel": {"source": "s", "target": "t", "pr_rule": "script",
                                    "script": PR_SLIDE_SCRIPT},
                   "relabel_to_front": {"source": "s", "target": "t"},
                   "highest_label": {"source": "s", "target": "t"}},
        # координати з малюнків сл.87, 92, 94, 103
        "positions": {"s": [0.00, 0.50], "a": [0.33, 0.00], "b": [0.67, 0.00],
                      "c": [0.33, 1.00], "d": [0.67, 1.00], "t": [1.00, 0.50]},
    },
    "M5-1": {
        "title": "Мережа_1 лаби 5, варіант 1 (Lab5_1.xlsx; блок, скопійований з Excel)",
        "format": "labeled", "directed": True,
        "text": ("Вар. 1\ta\tb\tc\td\te\tf\tg\tt\n"
                 "s\t32\t\t27\t\t\t56\t\t\n"
                 "a\t\t12\t15\t7\t8\t5\t5\t\n"
                 "b\t\t\t10\t9\t13\t8\t7\t40\n"
                 "c\t12\t10\t\t16\t14\t17\t17\t\n"
                 "d\t13\t17\t\t\t24\t16\t20\t\n"
                 "e\t20\t11\t9\t\t\t9\t20\t19\n"
                 "f\t12\t14\t18\t7\t19\t\t49\t\n"
                 "g\t13\t11\t13\t8\t16\t17\t\t36\n"),
        "params": {"ford_fulkerson": {"source": "s", "target": "t", "path_rule": "dfs"},
                   "edmonds_karp": {"source": "s", "target": "t"},
                   "dinic": {"source": "s", "target": "t"},
                   "push_relabel": {"source": "s", "target": "t"},
                   "relabel_to_front": {"source": "s", "target": "t"},
                   "highest_label": {"source": "s", "target": "t"}},
        "positions": {"s": [0.00, 0.50], "a": [0.25, 0.05], "b": [0.50, 0.00], "c": [0.75, 0.05],
                      "d": [0.30, 0.50], "e": [0.70, 0.50], "f": [0.35, 0.95], "g": [0.65, 0.95],
                      "t": [1.00, 0.50]},
    },
    "M1": {
        "title": "Мережа_1, варіант 1 (методичка, табл. 1.2)",
        "format": "matrix", "directed": None,
        "text": "00500700\n00213008\n52004603\n01009030\n03490005\n70600000\n00030002\n08305020\n",
        "params": {"dijkstra": {"source": "1"}, "bellman_ford": {"source": "1"},
                   "floyd_warshall": {}, "matrix_mult": {}, "johnson": {},
                   "k_shortest": {"source": "1", "k": 2, "target": "8"},
                   "yen": {"source": "1", "target": "8", "k": 3},
                   "widest_container": {"source": "1"}, "widest_buckets": {"source": "1"},
                   "widest_binheap": {"source": "1"},
                   "kp_undirected": {"source": "1", "target": "8"},
                   "kp_directed": {"source": "1", "target": "8"}},
        "positions": None,
    },
}
