"""A2. Беллман–Форд (лк01-06 с.31–32). SPEC.md §A2.

Кадр (frame) = стан після ініціалізації / після кожного проходу / перевірка на від'ємний цикл
(як шість малюнків слайда с.32). Дрібні кроки (detail) — кожна дуга проходу.
"""
from ..base import Algorithm, AlgoMeta, Param, Problem
from ..registry import register
from .common import INF, fmt, val, arcs, order_arcs


def negative_cycle(prev, v, n):
    """Цикл через prev, що містить v-досяжну вершину (стандартна реконструкція)."""
    x = v
    for _ in range(n):
        x = prev[x]
        if x is None:
            return None
    cyc, y = [x], prev[x]
    while y is not None and y != x and len(cyc) <= n:
        cyc.append(y)
        y = prev[y]
    return [x] + cyc[::-1] if y == x else None


def pw(w):
    """Вага в формулі: від'ємну беремо в дужки — «0 + (−2)»."""
    return f"({fmt(w)})" if w < 0 else fmt(w)


@register
class BellmanFord(Algorithm):
    meta = AlgoMeta(id="bellman_ford", spec="A2", title="Алгоритм Беллмана–Форда", lab=1,
                    lecture="лк01-06 с.31–32",
                    requires={"directed": None, "weights": "any", "source": True, "sink": False},
                    example="G-BF")
    params = [
        Param("source", "vertex", "Джерело s"),
        Param("edge_order", "order", "Порядок дуг у проході", default="", lecture_default=False,
              question="Q-04",
              help="Порожньо — порядок вводу (матриця: рядок за рядком). Або список дуг «u v» через кому; "
                   "дуги поза списком ідуть після, у порядку вводу. Приклад G-BF задає порядок зі слайда."),
        Param("early_stop", "bool", "Зупинитись, якщо за прохід нічого не змінилось", default=False,
              help="За лекцією — рівно V−1 проходів."),
    ]

    def run(self, graph, params, tr):
        p = self.resolve_params(graph, params)
        s = p["source"]
        order = graph.order()
        n = len(order)
        sep = "→"
        A = order_arcs(graph, arcs(graph), p.get("edge_order"))
        lab = {v: graph.vertices[v].label for v in order}

        L = {v: INF for v in order}
        prev = {v: None for v in order}
        prevE = {v: None for v in order}
        L[s] = 0

        G = tr.graph("G", title="G", directed=graph.directed, layout="main", from_graph=graph,
                     edge_label=lambda e: fmt(e.attrs.get("w")))
        T = tr.table("T", title="Мітки L після проходів", columns=[""] + [lab[v] for v in order])
        V = tr.vars("vars", title="Змінні")
        tr.layout(("row", ["G", ("column", ["T", "vars"])]))

        rows = []

        def row(name, changed=()):
            return [name] + [{"v": val(L[v]), "state": ["changed"]} if v in changed else val(L[v])
                             for v in order]

        def badges(changed=()):
            for v in order:
                G.vertex(v).badge(fmt(L[v]), changed=v in changed)

        for v in order:
            G.vertex(v).set("unvisited")
        G.vertex(s).set("source", "frontier")
        badges()
        rows.append(row("init"))
        T.set_rows(rows)
        V.set(**{"прохід": 0, "дуга": "—", "V−1": n - 1})
        tr.explain(f"Крок 1 [лк01-06 с.31]: L({lab[s]}) = 0, L(v) = +∞ для v ≠ {lab[s]}.", "formula")
        tr.explain(f"Кроки 2–3: V − 1 = {n} − 1 = {n - 1} проходів; у кожному перебираємо всі {len(A)} дуг "
                   "і уточнюємо L(v) = min(L(v); L(u) + d(u,v)).")
        tr.explain("Порядок дуг: " + ", ".join(f"{lab[u]}{sep}{lab[v]}" for _, u, v, _ in A)
                   + (" (заданий параметром, Q-04)." if p.get("edge_order") else " (порядок вводу, Q-04)."), indent=1)
        tr.commit(f"Ініціалізація: L({lab[s]}) = 0, решта міток +∞. Кількість проходів V−1 = {n - 1}; у кожному — "
                  f"{len(A)} дуг у порядку: " + ", ".join(f"{lab[u]}{sep}{lab[v]}" for _, u, v, _ in A) + ".",
                  title="Ініціалізація", lecture="лк01-06 с.31; приклад — с.32, малюнок 1")

        def set_tree(v, eid):
            old = prevE[v]
            prevE[v] = eid
            if old is not None and old not in prevE.values():
                G.edge(old).clear("tree")
            G.edge(eid).state("tree")

        passes = 0
        for k in range(1, n):
            passes = k
            changed = []
            before = dict(L)
            tr.explain(f"Прохід {k} з {n - 1}.", "heading")
            for eid, u, v, w in A:
                V.set(**{"прохід": k, "дуга": f"{lab[u]}{sep}{lab[v]}"})
                G.edge(eid).state("examined")
                G.vertex(u).state("current")
                if L[u] == INF:
                    txt = f"{lab[u]}{sep}{lab[v]}: L({lab[u]}) = ∞ — без змін"
                    tr.explain(f"{lab[u]}{sep}{lab[v]}: L({lab[u]}) = ∞ ⇒ L({lab[u]}) + d = ∞, L({lab[v]}) = "
                               f"{fmt(L[v])} — без змін", "formula", indent=1)
                elif L[u] + w < L[v]:
                    old = L[v]
                    L[v], prev[v] = L[u] + w, u
                    set_tree(v, eid)
                    G.vertex(v).clear("unvisited").state("frontier")
                    if v not in changed:
                        changed.append(v)
                    txt = (f"{lab[u]}{sep}{lab[v]}: {fmt(L[u])} + ({fmt(w)}) = {fmt(L[v])} < {fmt(old)} "
                           f"→ L({lab[v]}) = {fmt(L[v])}")
                    tr.explain([f"{lab[u]}{sep}{lab[v]}: L({lab[v]}) = min(L({lab[v]}); L({lab[u]}) + d({lab[u]},{lab[v]})) "
                                f"= min({fmt(old)}; {fmt(L[u])} + {pw(w)}) = ", (fmt(L[v]), True),
                                f"; prev({lab[v]}) = {lab[u]}"], "formula", indent=1)
                else:
                    txt = f"{lab[u]}{sep}{lab[v]}: {fmt(L[u])} + ({fmt(w)}) = {fmt(L[u] + w)} ≥ {fmt(L[v])} — без змін"
                    tr.explain(f"{lab[u]}{sep}{lab[v]}: L({lab[v]}) = min({fmt(L[v])}; {fmt(L[u])} + {pw(w)}) = "
                               f"min({fmt(L[v])}; {fmt(L[u] + w)}) = {fmt(L[v])} — без змін", "formula", indent=1)
                badges(changed=[v] if v in changed and L[v] == L[u] + w else ())
                T.set_rows(rows + [row(f"прохід {k}…", changed)])
                tr.commit(txt, title=f"Прохід {k}: дуга {lab[u]}{sep}{lab[v]}", level="detail")
            rows.append(row(f"прохід {k}", changed))
            T.set_rows(rows)
            badges(changed)
            V.set(**{"прохід": k, "дуга": "—"})
            upd = ", ".join(f"{lab[v]}={fmt(L[v])}" for v in changed) or "немає"
            stop = p.get("early_stop") and not changed
            if changed:
                tr.explain("Підсумок проходу: " + ", ".join(
                    f"L({lab[v]}): {fmt(before[v])} → {fmt(L[v])}" for v in changed) + ".")
            else:
                tr.explain("За прохід жодна мітка не змінилась."
                           + (" Параметр «зупинитись» увімкнено — дострокова зупинка." if stop else
                              " За лекцією проходи тривають до V − 1."))
            tr.commit(f"Після проходу {k}: мітки " + " ".join(f"{lab[v]}={fmt(L[v])}" for v in order) +
                      f". Оновлено: {upd}." + (" Нічого не змінилось — дострокова зупинка." if stop else ""),
                      title=f"Прохід {k}", lecture=f"лк01-06 с.32, малюнок {k + 1}" if k <= 4 else None)
            if stop:
                break

        # перевірка на від'ємні цикли (рядки 4–6 псевдокоду)
        bad = None
        for eid, u, v, w in A:
            if L[u] != INF and L[u] + w < L[v]:
                bad = (eid, u, v, w)
                break
        V.set(**{"прохід": "перевірка", "дуга": "—"})
        cycle = None
        if bad:
            eid, u, v, w = bad
            prev2 = dict(prev)
            prev2[v] = u
            cycle = negative_cycle(prev2, v, n)
            G.edge(eid).state("path2")
            if cycle:
                for a, b in zip(cycle, cycle[1:]):
                    e = graph.edge_between(a, b)
                    if e is not None:
                        G.edge(e.id).state("path2")
            tr.explain("Кроки 4–5 [лк01-06 с.31]: для кожної дуги перевіряємо, чи L(v) > L(u) + d(u,v).", "heading")
            tr.explain([f"{lab[u]}{sep}{lab[v]}: L({lab[v]}) = {fmt(L[v])} > L({lab[u]}) + d({lab[u]},{lab[v]}) = "
                        f"{fmt(L[u])} + {pw(w)} = ", (fmt(L[u] + w), True)], "check", indent=1)
            tr.explain("Мітку ще можна зменшити після V − 1 проходів ⇒ є цикл від'ємної ваги, return False."
                       + ((" Цикл: " + sep.join(lab[x] for x in cycle) + ".") if cycle else ""), "result")
            ctext = (" Цикл: " + sep.join(lab[x] for x in cycle) + ".") if cycle else ""
            tr.commit(f"Перевірка: {lab[u]}{sep}{lab[v]}: L({lab[v]}) = {fmt(L[v])} > {fmt(L[u])} + ({fmt(w)}) = "
                      f"{fmt(L[u] + w)} — є цикл від'ємної ваги, return False.{ctext}",
                      title="Перевірка на від'ємний цикл")
        else:
            for v in order:
                if L[v] != INF:
                    G.vertex(v).clear("frontier").state("final")
            tr.explain("Кроки 4–6 [лк01-06 с.31]: для кожної дуги перевіряємо, чи L(v) > L(u) + d(u,v).", "heading")
            for eid, u, v, w in A:
                if L[u] == INF:
                    tr.explain(f"{lab[u]}{sep}{lab[v]}: L({lab[u]}) = ∞ — пропускаємо", "check", indent=1)
                else:
                    tr.explain(f"{lab[u]}{sep}{lab[v]}: {fmt(L[v])} ≤ {fmt(L[u])} + {pw(w)} = {fmt(L[u] + w)}",
                               "check", indent=1)
            tr.explain("Жодну мітку не можна зменшити ⇒ циклів від'ємної ваги немає, return True.", "result")
            tr.explain("Відстані від " + lab[s] + ": " + ", ".join(f"L({lab[v]}) = {fmt(L[v])}" for v in order),
                       "result")
            tr.commit("Перевірка: для всіх дуг L(v) ≤ L(u) + d(u,v) — циклів від'ємної ваги немає, return True.",
                      title="Перевірка на від'ємний цикл", lecture="лк01-06 с.31, рядки 4–6")

        dist = {v: val(L[v]) for v in order}
        paths = {}
        if not bad:
            for v in order:
                if L[v] == INF:
                    continue
                path, x = [], v
                while x is not None and len(path) <= n:
                    path.append(x)
                    x = prev[x]
                paths[v] = path[::-1]
        return {"dist": dist, "prev": prev, "paths": paths, "source": s, "passes": passes,
                "negative_cycle": bool(bad), "cycle": cycle, "ok": not bad}
