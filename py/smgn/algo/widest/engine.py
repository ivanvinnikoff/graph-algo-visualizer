"""Каркас A8/A10: Дейкстра з {max, min} замість {min, +} [лк07-10 с.18].

Підклас задає чергу (контейнерна / двійкова купа) через гачки q_*; каркас робить
вилучення, перегляд ребер, кадри й підписи. Кадр (frame) = кадр слайда с.19:
вилучено вершину, мітки сусідів оновлено. Дрібні кроки (detail) — кожне ребро.
"""
from ..base import Algorithm
from .common import fmt, INF, SOURCE_LABELS, check_weights, width_dict


class WidestDijkstra(Algorithm):
    QUEUE_TITLE = "Черга (мітки)"

    # --- гачки черги ---
    def q_setup(self, tr, graph, p):
        raise NotImplementedError

    def q_push_source(self, s):
        raise NotImplementedError

    def q_update(self, v, old, new):
        """Мітка v зросла з old (None — вершини ще не було в черзі) до new; повертає опис для підпису."""
        raise NotImplementedError

    def q_extract(self):
        """Вершина з найбільшою міткою (або None, якщо черга порожня); повертає (v, опис)."""
        raise NotImplementedError

    def q_render(self, mark_next=True):
        raise NotImplementedError

    # --- каркас ---
    def run(self, graph, params, tr):
        p = self.resolve_params(graph, params)
        check_weights(graph)
        self.graph, self.p = graph, p
        s = p["source"]
        order = graph.order()
        lab = {v: graph.vertices[v].label for v in order}
        self.lab, self.order = lab, order
        sep = "→" if graph.directed else "–"
        cap = {v: None for v in order}
        cap[s] = INF
        prev = {v: None for v in order}
        final = set()
        self.cap, self.final, self.s = cap, final, s
        src_txt = SOURCE_LABELS[p.get("source_label") or "zero"]

        G = tr.graph("G", title="G", directed=graph.directed, layout="main", from_graph=graph,
                     edge_label=lambda e: fmt(e.attrs["w"]))
        self.G = G
        self.Q = tr.list("Q", title=self.QUEUE_TITLE, kind="set")
        intro = self.q_setup(tr, graph, p)
        lecture = self.meta.lecture

        def badge(v):
            return src_txt if v == s else (None if cap[v] is None else fmt(cap[v]))

        def queue_items():
            vs = [v for v in order if v not in final and cap[v] is not None]
            vs.sort(key=lambda v: (-cap[v], order.index(v)))
            return [{"text": src_txt if v == s else fmt(cap[v]), "key": lab[v],
                     "ref": {"panel": "G", "vertex": v}} for v in vs]

        def qtxt():
            return "{" + ",".join(it["text"] for it in queue_items()) + "}"

        for v in order:
            G.vertex(v).set("unvisited")
        G.vertex(s).set("source", "frontier", "queued").badge(src_txt)
        self.q_push_source(s)
        self.Q.set_items(queue_items())
        self.q_render()
        tr.explain("Дейкстра з {max, min} замість {min, +} [лк07-10 с.18]: ширина шляху — мінімум ваг його ребер, "
                   "шукаємо максимум ширини. Вилучаємо вершину u з найбільшою міткою; для сусідів v "
                   "L(v) = max(L(v); min(L(u); w(u,v))).")
        tr.explain([f"L({lab[s]}) = ∞ (на слайді підписано «{src_txt}», Q-14); решта міток відсутні."], "formula")
        if intro:
            tr.explain(intro, indent=1)
        tr.commit(f"Джерело {lab[s]}: мітка ∞ (на слайді підписано «{src_txt}»), решта вершин міток не мають. "
                  f"{intro}", title="Крок 0", lecture=lecture)

        k = 0
        while True:
            u, how = self.q_extract()
            if u is None:
                break
            k += 1
            final.add(u)
            tr.explain(f"Крок {k}. Вилучено {lab[u]} з найбільшою міткою L({lab[u]}) = "
                       f"{'∞' if u == s else badge(u)}{how}; мітка стає постійною.", "heading")
            G.vertex(u).clear("frontier", "queued", "unvisited").state("final", "settled", "current")
            self.Q.set_items(queue_items())
            self.q_render(mark_next=False)
            tr.commit(f"Вилучено {lab[u]} з найбільшою міткою {badge(u)}{how}; мітка стає постійною.",
                      title=f"Крок {k}: вилучення", level="detail")
            updates = []
            for e in graph.out(u):
                if graph.directed and e.u != u:
                    continue
                v = e.other(u)
                G.edge(e.id).state("relaxed", "examined")
                G.vertex(u).state("current")
                if v in final:
                    continue
                w = e.attrs["w"]
                cand = min(cap[u], w)
                old = cap[v]
                mm = f"min({badge(u) if u != s else '∞'}, {fmt(w)}) = {fmt(cand)}"
                lu = "∞" if u == s else badge(u)
                if old is None or cand > old:
                    tr.explain([f"{lab[u]}{sep}{lab[v]}: L({lab[v]}) = max({'—' if old is None else fmt(old)}; "
                                f"min({lu}; {fmt(w)})) = ", (fmt(cand), True), f"; prev({lab[v]}) = {lab[u]}"],
                               "formula", indent=1)
                    cap[v], prev[v] = cand, u
                    G.vertex(v).clear("unvisited").state("frontier", "queued").badge(fmt(cand), changed=True)
                    qd = self.q_update(v, old, cand)
                    if qd and qd.strip():
                        tr.explain(qd.strip(), indent=2)
                    updates.append(v)
                    oldt = "мітки немає" if old is None else f"> {fmt(old)}"
                    txt = f"{lab[u]}{sep}{lab[v]}: {mm}, {oldt} → мітка {lab[v]} = {fmt(cand)}. {qd}"
                else:
                    txt = f"{lab[u]}{sep}{lab[v]}: {mm} ≤ {fmt(old)} — без змін."
                    tr.explain(f"{lab[u]}{sep}{lab[v]}: L({lab[v]}) = max({fmt(old)}; min({lu}; {fmt(w)})) = "
                               f"max({fmt(old)}; {fmt(cand)}) = {fmt(old)} — без змін", "formula", indent=1)
                self.Q.set_items(queue_items())
                self.q_render(mark_next=False)
                tr.commit(txt.strip(), title=f"Крок {k}: ребро {lab[u]}{sep}{lab[v]}", level="detail")

            G.vertex(u).state("current")
            for v in updates:
                G.vertex(v).badge(fmt(cap[v]), changed=True)
            self.Q.set_items(queue_items())
            nxt = self.q_render()
            upd = ", ".join(f"{lab[v]}={fmt(cap[v])}" for v in updates) or "немає"
            tr.explain(f"Оновлено: {upd}. Черга: {qtxt()}." + (f" {nxt}" if nxt and queue_items() else ""))
            tail = f" {nxt}" if queue_items() else " Черга порожня: усі досяжні мітки постійні."
            tr.commit(f"Вилучено {lab[u]} ({badge(u)}). Оновлено: {upd}. Черга: {qtxt()}.{tail}",
                      title=f"Крок {k}", lecture=lecture)

        # результат: дерево найширших шляхів
        for e in graph.edges.values():
            G.edge(e.id).clear("relaxed")
        for v in order:
            if prev[v] is not None:
                G.edge(graph.edge_between(prev[v], v).id).state("tree")
        widths = width_dict(order, cap, s)
        reach = [v for v in order if v != s and widths[v] is not None]
        tr.explain("Черга порожня — усі досяжні мітки постійні. Ширини найширших шляхів з " + lab[s] + ":", "result")
        for v in reach:
            pth, x = [], v
            while x is not None:
                pth.append(lab[x])
                x = prev[x]
            tr.explain(f"{lab[v]}: {fmt(widths[v])} (шлях {sep.join(pth[::-1])})", "result", indent=1)
        if not reach:
            tr.explain("досяжних вершин немає", "result", indent=1)
        tr.commit("Результат: ширини найширших шляхів з " + lab[s] + ": " +
                  (", ".join(f"{lab[v]} {fmt(widths[v])}" for v in reach) or "досяжних вершин немає") +
                  ". Ребра до prev — дерево найширших шляхів.", title="Результат", lecture=lecture)
        paths = {}
        for v in order:
            if v == s or cap[v] is None:
                continue
            path, x = [], v
            while x is not None:
                path.append(x)
                x = prev[x]
            paths[v] = path[::-1]
        return {"width": widths, "prev": prev, "paths": paths, "source": s}
