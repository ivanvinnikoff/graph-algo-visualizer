"""Еталон A17 (SPEC.md §A17): G-Flow, лк11-12 с.22 (сл.103) і с.23 (сл.104).

Кадри сл.103 до «…», які узгоджуються з правилами: вершини задано сценарієм (Q-26).
Для кожного кадру: (заголовок, висоти h, надлишки e, зміни залишкових ємностей c_f відносно
попереднього кадру; None — дуга зникла з G_f).
Розбіжності (Q-27): кадр 4 на слайді підписано «Relabel d», а піднято b; у кадрі 9 «Relabel a» дає за
правилами h=3 (на слайді h=2) — інше на цьому кадрі збігається. Кадр 10 (Relabel c; Push ca) за правилами
неможливий: при h_a = 3 і h_c = 3 push ca не допускається, тож далі слайд не відтворюється.
"""
EXAMPLE = "G-Flow"
SCRIPT = "a c b d d b c a"
PARAMS = {"source": "s", "target": "t", "pr_rule": "script", "script": SCRIPT}

V = 6
CF0 = {"s>a": 16, "s>c": 13, "a>b": 12, "a>c": 10, "c>a": 4, "b>c": 9, "c>d": 14, "d>b": 7, "b>t": 20, "d>t": 4}

# (заголовок кадру, h, e, зміни c_f)
FRAMES = [
    ("Initial saturating preflow from s",
     {"s": 6, "a": 0, "b": 0, "c": 0, "d": 0, "t": 0}, {"a": 16, "b": 0, "c": 13, "d": 0},
     {"s>a": None, "s>c": None, "a>s": 16, "c>s": 13}),
    ("1. Relabel a; Push ab, Push ac",
     {"a": 1}, {"a": 0, "b": 12, "c": 17},
     {"a>b": None, "b>a": 12, "a>c": 6, "c>a": 8}),
    ("2. Relabel c; Push cd",
     {"c": 1}, {"c": 3, "d": 14},
     {"c>d": None, "d>c": 14}),
    ("3. Relabel b; Push bt",                       # на слайді «Relabel d» (Q-27)
     {"b": 1}, {"b": 0},
     {"b>t": 8, "t>b": 12}),
    ("4. Relabel d; Push dt",
     {"d": 1}, {"d": 10},
     {"d>t": None, "t>d": 4}),
    ("5. Relabel d; Push db, Push dc",
     {"d": 2}, {"b": 7, "c": 6, "d": 0},
     {"d>b": None, "b>d": 7, "d>c": 11, "c>d": 3}),
    ("6. Push bt",
     {}, {"b": 0},
     {"b>t": 1, "t>b": 19}),
    ("7. Relabel c; Push ca",
     {"c": 2}, {"c": 0, "a": 6},
     {"c>a": 2, "a>c": 12}),
    ("8. Relabel a; Push ac",
     {"a": 3}, {"a": 0, "c": 6},                    # на слайді h_a = 2 (Q-27)
     {"a>c": 6, "c>a": 8}),
]
SLIDE_H_A_FRAME9 = 2

# фінал (сл.104): потік і дуги з потоком
MAX_FLOW = 23
FLOWS = {"s>a": 16, "s>c": 7, "a>b": 12, "a>c": 4, "c>d": 11, "d>b": 7, "b>t": 19, "d>t": 4}
# «36 ітерацій: 6 насичувальних, 15 дезактивуючих, 16 підйомів» (сл.104; 6+15+16 = 37, Q-27)
LECTURE_COUNTS = {"saturating": 6, "nonsaturating": 15, "relabels": 16}


def states():
    """Повні (h, e, c_f) після кожного кадру."""
    h, e, cf = {}, {}, dict(CF0)
    out = []
    for title, dh, de, dcf in FRAMES:
        h.update(dh)
        e.update(de)
        for k, v in dcf.items():
            if v is None:
                cf.pop(k, None)
            else:
                cf[k] = v
        out.append((title, dict(h), dict(e), dict(cf)))
    return out
