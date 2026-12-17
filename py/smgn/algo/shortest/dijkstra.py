"""A1. Дейкстра (лк01-06 с.27–30, приклад с.28). SPEC.md §A1.

Кадр (level=frame) = кадр слайда: вилучена вершина стала постійною, мітки сусідів
оновлено. Перед кадром ідуть дрібні кроки (level=detail): кожне розглянуте ребро.
"""
from ..base import Algorithm, AlgoMeta, Param, ChoicePoint, Problem
from ..registry import register
from ..rules import RULES, pick
from ...model.ids import natural_key

INF = float("inf")


def fmt(x):
    return "∞" if x == INF else (str(int(x)) if float(x).is_integer() else str(x))


@register
class Dijkstra(Algorithm):
    meta = AlgoMeta(id="dijkstra", spec="A1", title="Алгоритм Дейкстри", lab=1,
                    lecture="лк01-06 с.27–30, приклад с.28",
                    requires={"directed": None, "weights": "nonneg", "source": True, "sink": False},
                    example="G5")
    params = [
        Param("source", "vertex", "Джерело s"),
        Param("target", "vertex", "Стоп, коли постійна мітка в", optional=True,
              help="Необов'язково: зупинка, коли ця вершина отримала постійну мітку [лк01-06 с.30]"),
        Param("ties", "rule", "Нічия серед рівних міток", default="name_asc",
              options=[{"value": k, "label": v} for k, v in RULES.items()],
              lecture_default=False, question="Q-03"),
    ]
    choice_points = [ChoicePoint("extract_tie", "Вибір серед рівних міток",
                                 list(RULES), "name_asc", "Q-03")]

    def validate(self, graph, params):
        bad = [e for e in graph.edges.values()
               if isinstance(e.attrs.get("w"), (int, float)) and e.attrs["w"] < 0]
        return [f"від'ємна вага {e.u}–{e.v} = {e.attrs['w']}: Дейкстра потребує невід'ємних ваг"
                for e in bad]

    def run(self, graph, params, tr):
        p = self.resolve_params(graph, params)
        problems = self.validate(graph, p)
        if problems:
            raise Problem("; ".join(problems))
        s, target, ties = p["source"], p["target"], p["ties"]
        order = graph.order()
        sep = "→" if graph.directed else "–"

        L = {v: INF for v in order}
        prev = {v: None for v in order}
        final = set()
        L[s] = 0

        G = tr.graph("G", title="G", directed=graph.directed, layout="main", from_graph=graph,
                     edge_label=lambda e: fmt(e.attrs["w"]))
        Q = tr.list("Q", title="Черга (тимчасові мітки < ∞)", kind="set")
        T = tr.table("T", title="Мітки", columns=[""] + [graph.vertices[v].label for v in order])
        tr.layout(("row", ["G", ("column", ["Q", "T"])]))

        def table_rows(changed=()):
            rowL = ["L"] + [{"v": "inf" if L[v] == INF else L[v],
                             "state": ["changed"] if v in changed else []} for v in order]
            rowP = ["prev"] + [prev[v] for v in order]
            return [rowL, rowP]

        def queue_items(current=None):
            temp = [v for v in order if v not in final and L[v] != INF]
            return [{"text": graph.vertices[v].label, "key": L[v],
                     "ref": {"panel": "G", "vertex": v},
                     **({"state": ["current"]} if v == current else {})}
                    for v in sorted(temp, key=lambda v: (L[v], order.index(v)))]

        for v in order:
            G.vertex(v).set("unvisited").badge(fmt(L[v]))
        G.vertex(s).set("source", "frontier").badge("0")
        Q.set_items(queue_items())
        T.set_rows(table_rows())
        tr.explain(f"Початкові мітки: L({s}) = 0; L(v) = ∞ для всіх v ≠ {s}.", "formula")
        tr.explain("Усі мітки тимчасові. На кожному кроці вилучаємо вершину з найменшою "
                   "тимчасовою міткою — її мітка стає постійною, — і для кожного її сусіда v "
                   "з тимчасовою міткою перевіряємо L(v) = min(L(v); L(u) + d(u,v)) [лк01-06 с.27].")
        tr.commit(f"Ініціалізація: L({s}) = 0, решта міток ∞. Усі мітки тимчасові.",
                  title="Крок 0", lecture="лк01-06 с.27–30; приклад на G5 — с.28")

        k = 0
        while True:
            temp = [v for v in order if v not in final and L[v] != INF]
            if not temp:
                break
            k += 1
            m = min(L[v] for v in temp)
            cands = [v for v in temp if L[v] == m]
            u = pick(ties, cands, order)
            if len(cands) > 1:
                tr.record_choice("extract_tie", cands, u, f"rule:{ties}")
            final.add(u)
            G.vertex(u).clear("frontier", "unvisited").state("final", "current")
            Q.set_items(queue_items())
            tr.explain(f"Крок {k}. Тимчасові мітки: "
                       + ", ".join(f"L({v}) = {fmt(L[v])}" for v in sorted(temp, key=lambda v: (L[v], order.index(v))))
                       + ".", "heading")
            tr.explain([f"min = {fmt(m)} ⇒ вилучаємо ", (u, True), f"; L({u}) = {fmt(m)} — постійна"
                        + (f", prev({u}) = {prev[u]}" if prev[u] is not None else "") + "."], "check")
            if len(cands) > 1:
                tr.explain(f"Рівні мітки в {', '.join(sorted(cands, key=natural_key))} — "
                           f"обрано {u} за правилом «{RULES[ties]}» (Q-03).", indent=1)
            tie_note = (f" Нічия між {', '.join(sorted(cands, key=natural_key))}: обрано {u} "
                        f"за правилом «{RULES[ties]}».") if len(cands) > 1 else ""
            tr.commit(f"Вилучено {u} з найменшою тимчасовою міткою L={fmt(m)}; мітка стає постійною.{tie_note}",
                      title=f"Крок {k}: вилучення", level="detail")

            updates, examined = [], []
            for e in graph.out(u):
                v = e.other(u)
                if graph.directed and e.u != u:
                    continue
                if v in final:
                    continue
                w = e.attrs["w"]
                alt = L[u] + w
                G.vertex(u).state("current")
                G.edge(e.id).state("examined")
                examined.append(e.id)
                if alt < L[v]:
                    old = L[v]
                    if prev[v] is not None:
                        G.edge(graph.edge_between(prev[v], v).id).clear("tree")
                    L[v], prev[v] = alt, u
                    G.edge(e.id).state("tree")
                    G.vertex(v).clear("unvisited").state("frontier").badge(fmt(alt), changed=True)
                    updates.append(v)
                    txt = f"{u}{sep}{v}: {fmt(L[u])} + {fmt(w)} = {fmt(alt)} < {fmt(old)} → L({v}) = {fmt(alt)}"
                    tr.explain([f"L({v}) = min(L({v}); L({u}) + d({u},{v})) = min({fmt(old)}; {fmt(L[u])} + {fmt(w)}) = ",
                                (fmt(alt), True), f"; prev({v}) = {u}"], "formula", indent=1)
                    Q.set_items(queue_items())
                    T.set_rows(table_rows(changed=[v]))
                else:
                    txt = f"{u}{sep}{v}: {fmt(L[u])} + {fmt(w)} = {fmt(alt)} ≥ {fmt(L[v])} — без змін"
                    tr.explain(f"L({v}) = min(L({v}); L({u}) + d({u},{v})) = min({fmt(L[v])}; {fmt(L[u])} + {fmt(w)}) = "
                               f"{fmt(L[v])} — без змін", "formula", indent=1)
                tr.commit(txt, title=f"Крок {k}: ребро {u}{sep}{v}", level="detail")

            # кадр слайда: u постійна, оновлені мітки виділено
            G.vertex(u).state("current")
            for v in updates:
                G.vertex(v).badge(fmt(L[v]), changed=True)
            for eid in examined:
                G.edge(eid).state("examined")
            Q.set_items(queue_items())
            T.set_rows(table_rows(changed=updates))
            upd = ", ".join(f"{v}={fmt(L[v])}" for v in updates) or "немає"
            stop = target is not None and u == target
            left = [v for v in order if v not in final and L[v] != INF]
            skipped = [e.other(u) for e in graph.out(u)
                       if not (graph.directed and e.u != u) and e.other(u) in final and e.other(u) != u]
            if skipped:
                tr.explain(f"Сусіди з постійною міткою не перевіряються: {', '.join(skipped)}.", indent=1)
            if not examined:
                tr.explain(f"У {u} немає сусідів з тимчасовою міткою — мітки не змінюються.", indent=1)
            tr.explain(f"Оновлено: {upd}. Черга: {{{', '.join(it['text'] for it in queue_items())}}}.")
            if stop or not left:
                why = (f"{target} отримала постійну мітку — зупинка [лк01-06 с.30]." if stop
                       else "Черга порожня — усі досяжні мітки постійні.")
                tr.explain(why, "result")
                tr.explain("Відстані: " + ", ".join(f"L({v}) = {fmt(L[v])}" for v in order), "result")
            tail = (f" Зупинка: {target} отримала постійну мітку." if stop else
                    "" if left else " Черга порожня, усі досяжні мітки постійні.")
            tr.commit(f"Вилучено {u} (L={fmt(L[u])}), мітка постійна. Оновлено: {upd}. "
                      f"Черга: {{{','.join(it['text'] for it in queue_items())}}}.{tail}",
                      title=f"Крок {k}")
            if stop:
                break

        dist = {v: ("inf" if L[v] == INF else L[v]) for v in order}
        paths = {}
        for v in order:
            if L[v] == INF:
                continue
            path, x = [], v
            while x is not None:
                path.append(x)
                x = prev[x]
            paths[v] = path[::-1]
        return {"dist": dist, "prev": prev, "paths": paths, "source": s}
