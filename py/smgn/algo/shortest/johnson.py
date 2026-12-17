"""A5. Джонсон (лк01-06 с.45–47). SPEC.md §A5, ARCHITECTURE §9.3.

1. Нова вершина s (у прикладі — 5) і дуги s→v вагою 0.
2. Беллман–Форд від s (підзапуск A2) -> h(v); від'ємний цикл -> зупинка.
3. w′(u,v) = w(u,v) + h(u) − h(v).
4. Видалити s; Дейкстра (підзапуск A1) з кожної вершини на вагах w′ -> рядки D′.
5. D(u,v) = D′(u,v) − h(u) + h(v).
Кадри (frame) — кроки 1–5 і рядок D′/D після кожної Дейкстри; кроки підзапусків — detail
(«згорнуто», Q-06). Малюнок «1 ⇄ 234» на с.47 вважаємо ілюстрацією (Q-07) і не показуємо.
"""
from ..base import Algorithm, AlgoMeta, Param
from ..registry import register, get
from ..rules import RULES
from ...model.graph import Graph
from .common import INF, fmt, val, arcs
from ...trace.tracer import SLOT


def new_vertex_name(order):
    if all(v.isdigit() for v in order):
        return str(max(int(v) for v in order) + 1)
    for name in ("s", "s0", "s′"):
        if name not in order:
            return name
    k = 1
    while f"s{k}" in order:
        k += 1
    return f"s{k}"


def par(x):
    return f"({fmt(x)})" if x < 0 else fmt(x)


def clean(x):
    if isinstance(x, float):
        if abs(x - round(x)) < 1e-9:
            return int(round(x))
    return x


@register
class Johnson(Algorithm):
    meta = AlgoMeta(id="johnson", spec="A5", title="Алгоритм Джонсона", lab=1,
                    lecture="лк01-06 с.45–47, приклад с.47",
                    requires={"directed": True, "weights": "any", "source": False, "sink": False},
                    uses=["A2", "A1"], example="G4")
    params = [
        Param("bf_edge_order", "order", "Беллман–Форд: порядок дуг у проході", default="",
              lecture_default=False, question="Q-04",
              help="Порожньо — порядок вводу, а нові дуги s→v ідуть останніми."),
        Param("ties", "rule", "Дейкстра: нічия серед рівних міток", default="name_asc",
              options=[{"value": k, "label": v} for k, v in RULES.items()],
              lecture_default=False, question="Q-03"),
    ]

    def run(self, graph, params, tr):
        p = self.resolve_params(graph, params)
        notes = []
        if not graph.directed:
            notes.append("Граф неорієнтований: кожне ребро розглядаємо як дві протилежні дуги.")
        order = graph.order()
        n = len(order)
        lab = {v: graph.vertices[v].label for v in order}
        labs = [lab[v] for v in order]

        # орієнтована копія G (ребро неорієнтованого графа -> дві дуги)
        D0 = Graph(True, graph.meta)
        for v in order:
            D0.add_vertex(v, graph.vertices[v].label)
        for _, u, v, w in arcs(graph):
            D0.add_edge(u, v, w=w)

        s = new_vertex_name(order)
        G = tr.graph("G", title="G", directed=True, layout="main", from_graph=D0,
                     edge_label=lambda e: fmt(e.attrs["w"]))
        H = tr.table("h", title="h(v)", columns=["v"] + labs)
        H.set_rows([["h"] + [None] * n])
        Dp = tr.matrix("Dp", title="D′", rows=labs, cols=labs)
        Dm = tr.matrix("D", title="D", rows=labs, cols=labs)
        tr.layout(("row", ["G", ("column", [SLOT, "h", "Dp", "D"])]))
        negs = [e for e in D0.edges.values() if e.attrs["w"] < 0]
        tr.explain("Первісний граф G(V, E) з вагами ω(u,v), які можуть бути від'ємними. Щоб застосувати Дейкстру, "
                   "ваги перетворюють на ω′(u,v) ≥ 0 так, що найкоротші шляхи зберігаються [лк01-06 с.45].")
        tr.explain("Від'ємні дуги: " + (", ".join(f"ω({lab[e.u]},{lab[e.v]}) = {fmt(e.attrs['w'])}" for e in negs)
                                        if negs else "немає") + ".", indent=1)
        if notes:
            tr.explain(notes[0], indent=1)
        tr.commit("Задано первісний граф G з вагами ω(u,v) (можуть бути від'ємними)." +
                  (" " + notes[0] if notes else ""), title="Первісний граф", lecture="лк01-06 с.47, угорі ліворуч")

        # 1. нова вершина
        G5 = D0.copy()
        G5.add_vertex(s)
        for v in order:
            G5.add_edge(s, v, w=0)
        G.add_vertex(s).state("source", "added")
        tr.event("add_vertex", "G", id=s, hint={"near": list(order), "dx": 0, "dy": 0.55})
        for v in order:
            eid = f"{s}>{v}"
            G.add_edge(eid, s, v).label("0").attr(w=0).state("added")
            tr.event("add_edge", "G", id=eid)
        G.title = f"G′ = G + {{{s}}}"
        tr.explain(f"V′ = V ∪ {{{s}}}, E′ = E ∪ {{({s}, v): ∀v ∈ V}}, ω({s}, v) = 0 [лк01-06 с.46].", "formula")
        tr.explain(f"Додано {n} дуг: " + ", ".join(f"{s}→{lab[v]}" for v in order) + " — кожна вагою 0.", indent=1)
        tr.commit(f"Додаємо нову вершину {s} і дуги {s}→v вагою 0 до всіх {n} вершин.",
                  title=f"Крок 1: нова вершина {s}", lecture="лк01-06 с.46–47")

        # 2. Беллман–Форд від s
        bf = get("bellman_ford")
        with tr.sub("bf.", title=f"Беллман–Форд від {s}", share={"G": ("G", f"G′ = G + {{{s}}}")},
                    group="bf") as sub:
            r = bf.run(G5, {"source": s, "edge_order": p["bf_edge_order"]}, sub)
        if r["negative_cycle"]:
            cyc = r.get("cycle")
            if cyc:
                for a, b in zip(cyc, cyc[1:]):
                    G.edge(f"{a}>{b}").state("path2")
            tr.explain("Беллман–Форд від нової вершини знайшов цикл від'ємної ваги" +
                       (": " + "→".join(lab.get(x, x) for x in cyc) if cyc else "") +
                       " ⇒ найкоротших шляхів не існує, алгоритм Джонсона зупиняється [лк01-06 с.46].", "result")
            tr.commit("Беллман–Форд знайшов цикл від'ємної ваги" +
                      (": " + "→".join(lab.get(x, x) for x in cyc) if cyc else "") +
                      ". Алгоритм Джонсона зупиняється.", title="Від'ємний цикл", lecture="лк01-06 с.46")
            return {"negative_cycle": True, "cycle": cyc, "h": None, "matrix": None}

        h = {v: r["dist"][v] for v in order}
        bprev = r["prev"]
        H.set_rows([["h"] + [{"v": h[v], "state": ["changed"]} for v in order]])
        for v in order:
            pv = bprev[v]
            if pv is not None:
                G.edge(f"{pv}>{v}").state("tree")
        T = tr.graph("tree", title=f"Дерево найкоротших шляхів від {s}", directed=True, layout="johnson.tree")
        T.add_vertex(s).state("source")
        for v in order:
            T.add_vertex(v).badge(f"h({lab[v]})={fmt(h[v])}", changed=h[v] != 0).attr(h=h[v])
        for v in order:
            pv = bprev[v]
            if pv is not None:
                T.add_edge(f"{pv}>{v}", pv, v).state("tree")
        tr.layout(("row", ["G", ("column", ["tree", "h", "Dp", "D"])]))
        tr.explain(f"Беллман–Форд від {s} (кроки — у згорнутій групі перед цим кадром): циклів від'ємної ваги немає.")
        tr.explain(f"h(v) = d({s}, v) — довжина найкоротшого шляху з {s}:", "heading")
        for v in order:
            pth = []
            x = v
            while x is not None and len(pth) <= n + 1:
                pth.append(x)
                x = bprev.get(x)
            tr.explain([f"h({lab[v]}) = ", (fmt(h[v]), h[v] != 0),
                        "  (шлях " + "→".join(lab.get(y, y) for y in pth[::-1]) + ")"], "formula", indent=1)
        tr.commit(f"Беллман–Форд від {s}: циклів від'ємної ваги немає. h(v) = d({s}, v): " +
                  ", ".join(f"h({lab[v]})={fmt(h[v])}" for v in order) + ".",
                  title=f"Крок 2: h(v) = d({s}, v)", lecture="лк01-06 с.47, угорі праворуч")

        # 3. перерахунок ваг
        w2 = {}
        for e in D0.edges.values():
            w2[e.id] = clean(e.attrs["w"] + h[e.u] - h[e.v])
            G.edge(e.id).label(fmt(w2[e.id]), changed=True).attr(w=val(e.attrs["w"]), w2=val(w2[e.id]))
        G.title = "G′ з вагами ω′"
        tr.explain("ω′(u,v) = ω(u,v) + h(u) − h(v) [лк01-06 с.46]:", "heading")
        for e in D0.edges.values():
            tr.explain([f"ω′({lab[e.u]},{lab[e.v]}) = {fmt(e.attrs['w'])} + {par(h[e.u])} − {par(h[e.v])} = ",
                        (fmt(w2[e.id]), True)], "formula", indent=1)
        tr.explain("Усі ω′ ≥ 0, бо h(v) ≤ h(u) + ω(u,v) (нерівність трикутника для найкоротших відстаней). "
                   "Довжина будь-якого шляху u⇝v змінюється на ту саму сталу h(u) − h(v), тож найкоротші шляхи "
                   "ті самі.", "check")
        tr.commit("Модифікуємо ваги: ω′(u,v) = ω(u,v) + h(u) − h(v). Усі ω′ ≥ 0: " +
                  ", ".join(f"{lab[e.u]}→{lab[e.v]}: {fmt(e.attrs['w'])} + {par(h[e.u])} − {par(h[e.v])} = "
                            f"{fmt(w2[e.id])}" for e in D0.edges.values()) + ".",
                  title="Крок 3: ваги ω′", lecture="лк01-06 с.47, посередині ліворуч")

        # 4. видаляємо s
        G.vertex(s).remove(ghost=True)
        for v in order:
            G.edge(f"{s}>{v}").remove(ghost=True)
        tr.event("remove_vertex", "G", id=s)
        G.title = "G з вагами ω′"
        tr.explain(f"Вершина {s} і дуги {s}→v більше не потрібні — видаляємо їх. Далі в циклі по витоках u ∈ V "
                   "запускаємо Дейкстру на вагах ω′ і коригуємо D(u,v) = D′(u,v) − h(u) + h(v).")
        tr.commit(f"Видаляємо вершину {s} разом з її дугами. Далі — Дейкстра з кожної вершини на вагах ω′.",
                  title=f"Крок 4: видаляємо {s}", lecture="лк01-06 с.46")
        tr.layout(("row", ["G", ("column", [SLOT, "tree", "h", "Dp", "D"])]))

        # 5. Дейкстра з кожної вершини
        Gw = Graph(True, graph.meta)
        for v in order:
            Gw.add_vertex(v, graph.vertices[v].label)
        for e in D0.edges.values():
            Gw.add_edge(e.u, e.v, eid=e.id, w=w2[e.id])
        dij = get("dijkstra")
        Dprime = [[None] * n for _ in range(n)]
        Dfin = [[None] * n for _ in range(n)]
        for i, u in enumerate(order):
            with tr.sub(f"dij{u}.", title=f"Дейкстра від {lab[u]} (ваги ω′)",
                        share={"G": ("G", f"G з вагами ω′ — Дейкстра від {lab[u]}")}, group=f"dij.{u}") as sub:
                rd = dij.run(Gw.copy(), {"source": u, "ties": p["ties"]}, sub)
            for j, v in enumerate(order):
                d = rd["dist"][v]
                Dprime[i][j] = d
                Dfin[i][j] = "inf" if d == "inf" else clean(d - h[u] + h[v])
            Dp.set_cells([[val(x) if x is not None else None for x in r] for r in Dprime],
                         changed=[(i, j) for j in range(n)])
            Dm.set_cells([[x for x in r] for r in Dfin], changed=[(i, j) for j in range(n)])
            G.vertex(u).state("current")
            tr.explain(f"Дейкстра від {lab[u]} на вагах ω′ (кроки — у групі перед кадром): D′({lab[u]}, ·) знайдено.")
            tr.explain(f"Коригування D({lab[u]}, v) = D′({lab[u]}, v) − h({lab[u]}) + h(v):", "heading")
            for j, v in enumerate(order):
                if Dprime[i][j] == "inf":
                    tr.explain(f"D({lab[u]},{lab[v]}) = ∞ (недосяжна)", "formula", indent=1)
                else:
                    tr.explain([f"D({lab[u]},{lab[v]}) = {fmt(Dprime[i][j])} − {par(h[u])} + {par(h[v])} = ",
                                (fmt(Dfin[i][j]), True)], "formula", indent=1)
            row1 = ", ".join(fmt(INF if x == "inf" else x) for x in Dprime[i])
            row2 = ", ".join(fmt(INF if x == "inf" else x) for x in Dfin[i])
            tr.commit(f"Дейкстра від {lab[u]} на вагах ω′: D′({lab[u]}, ·) = ({row1}). "
                      f"Коригуємо: D({lab[u]}, v) = D′({lab[u]}, v) − h({lab[u]}) + h(v) = ({row2}).",
                      title=f"Крок 5: рядок {lab[u]}", lecture="лк01-06 с.47, D′ і D")

        Dm.set_cells(Dfin)
        Dp.set_cells([[val(x) for x in r] for r in Dprime])
        tr.explain("D′ — відстані у графі з вагами ω′; D(u,v) = D′(u,v) − h(u) + h(v) — довжини найкоротших "
                   "шляхів у первісному графі.", "result")
        for i, u in enumerate(order):
            tr.explain(f"D({lab[u]}, ·) = (" + ", ".join(fmt(INF if x == "inf" else x) for x in Dfin[i]) + ")",
                       "result", indent=1)
        tr.commit("Готово: D′ — відстані у графі з вагами ω′, D(u,v) = D′(u,v) − h(u) + h(v) — "
                  "довжини найкоротших шляхів у первісному графі.", title="Результат",
                  lecture="лк01-06 с.47, внизу")
        return {"negative_cycle": False, "h": h, "new_vertex": s,
                "w2": {eid: val(x) for eid, x in w2.items()},
                "tree": {v: bprev[v] for v in order},
                "matrix_prime": {"rows": labs, "cols": labs, "cells": [[val(x) for x in r] for r in Dprime]},
                "matrix": {"rows": labs, "cols": labs, "cells": Dfin}}
