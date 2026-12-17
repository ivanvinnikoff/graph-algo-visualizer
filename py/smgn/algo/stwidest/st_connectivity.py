"""A13. Перевірка графа на s-t-зв'язність (лк07-10 с.33–34, сл.80–81). SPEC.md §A13.

accessible={s}, last={s}, neighbors=∅. Поки last≠∅: neighbors = сусіди вершин з last;
якщо t∈neighbors → TRUE; last = neighbors \\ accessible; accessible ∪= last. Інакше FALSE.

neighbors збирається повністю (з усіх вершин last), і лише потім перевіряється t (Q-20).
Порядок у множинах — порядок появи: вершини last по черзі, дуги кожної — у порядку вводу.
Ребра з атрибутом hidden (тонкі ребра, які A11/A12 пробують видалити) пропускаються і
малюються пунктиром; атрибут show_states додає до них стани батьківського алгоритму.
"""
from ..base import AlgoMeta, Algorithm
from ..registry import register
from .common import HIDDEN, SHOW, st_params, resolve_st, vname, ename, set_text, num, fmt

LECTURE = "лк07-10 с.33–34 (сл.80–81)"


def item(graph, v, *states):
    it = {"text": vname(graph, v), "ref": {"panel": "G", "vertex": v}}
    if states:
        it["state"] = list(states)
    return it


@register
class StConnectivity(Algorithm):
    meta = AlgoMeta(id="st_connectivity", spec="A13", title="Перевірка графа на s-t-зв'язність",
                    lab=4, lecture=LECTURE,
                    requires={"directed": None, "weights": "any", "source": True, "sink": True},
                    example="G-Conn")
    params = st_params()

    def run(self, graph, params, tr):
        p = resolve_st(self, graph, params)
        s, t = p["source"], p["target"]
        g = graph
        ws = [e.attrs.get("w") for e in g.edges.values()]
        show_w = any(w not in (None, 1) for w in ws)
        G = tr.graph("G", title="G", directed=g.directed, layout="main", from_graph=g,
                     edge_label=(lambda e: fmt(num(e.attrs["w"]))) if show_w else None)
        for e in g.edges.values():
            if e.attrs.get(HIDDEN):
                G.edge(e.id).state(*(e.attrs.get(SHOW) or []), "hidden")
        G.vertex(s).state("source")
        G.vertex(t).state("sink")
        A = tr.list("acc", title="accessible", kind="set")
        L = tr.list("last", title="last", kind="set")
        N = tr.list("nb", title="neighbors", kind="set")
        V = tr.vars("vars", title="s-t-зв'язність")
        tr.layout(("row", ["G", ("column", ["acc", "last", "nb", "vars"])]))

        acc, last = [s], [s]
        G.vertex(s).state("reached", "frontier")
        A.set_items([item(g, s)])
        L.set_items([item(g, s)])
        N.set_items([])
        V.set(s=vname(g, s), t=vname(g, t), ітерація=0)
        tr.explain("Перевірка s-t-зв'язності [лк07-10 сл.80]: accessible — вершини, досяжні з s; last — додані на "
                   "останній ітерації; neighbors — сусіди вершин з last. Поки last ≠ ∅: формуємо neighbors; якщо "
                   "t ∈ neighbors — return TRUE; інакше last = neighbors \\ accessible, accessible = accessible ∪ last.")
        hidden = [e for e in g.edges.values() if e.attrs.get(HIDDEN)]
        if hidden:
            tr.explain("Приховані (тонкі) дуги не використовуються: " + ", ".join(ename(g, e) for e in hidden) + ".",
                       indent=1)
        tr.explain(f"accessible = {{{vname(g, s)}}}, last = {{{vname(g, s)}}}, neighbors = ∅; s = {vname(g, s)}, "
                   f"t = {vname(g, t)}.", "formula")
        tr.commit(f"Ініціалізація: accessible={set_text(g, acc)}, last={set_text(g, last)}, neighbors=∅.",
                  title="Ініціалізація", lecture=LECTURE)
        k = 0
        while last:
            k += 1
            nb = []
            tr.explain(f"Ітерація {k}: last = {set_text(g, last)}.", "heading")
            for u in last:
                outs = [e for e in g.out(u) if not e.attrs.get(HIDDEN) and (not g.directed or e.u == u)]
                tr.explain(f"сусіди {vname(g, u)}: " + (", ".join(vname(g, e.v if g.directed else e.other(u))
                                                                  for e in outs) or "немає"), indent=1)
                for e in g.out(u):
                    if e.attrs.get(HIDDEN):
                        continue
                    w = e.v if g.directed else e.other(u)
                    G.edge(e.id).state("examined")
                    if w not in nb:
                        nb.append(w)
            for u in last:
                G.vertex(u).clear("frontier")
            found = t in nb
            N.set_items([item(g, w, "current") if w == t and found else
                         item(g, w, "muted") if w in acc else item(g, w) for w in nb])
            V.set(ітерація=k)
            tr.explain(f"neighbors = {set_text(g, nb)}.", "formula", indent=1)
            if found:
                tr.explain([f"t = {vname(g, t)} ∈ neighbors ⇒ граф s-t-зв'язний, ", ("return TRUE", True)], "result")
                G.vertex(t).state("reached", "current")
                L.set_items([])
                V.set(результат="TRUE")
                tr.commit(f"{k}. neighbors={set_text(g, nb)}: t = {vname(g, t)} ∈ neighbors → return TRUE.",
                          title=f"Ітерація {k}", lecture=LECTURE,
                          notes=[{"q": "Q-20", "text": "neighbors зібрано з усіх вершин last; на сл.81 у кроці 4 "
                                                      "немає b (дуга e→b), яка вже в accessible."}]
                          if any(w in acc for w in nb) else None)
                return {"connected": True, "accessible": acc, "neighbors": nb, "iterations": k,
                        "source": s, "target": t}
            tr.explain(f"t = {vname(g, t)} ∉ neighbors.", "check", indent=1)
            last = [w for w in nb if w not in acc]
            tr.explain(["last = neighbors \\ accessible = ", (set_text(g, last), True)], "formula", indent=1)
            acc = acc + last
            tr.explain(["accessible = accessible ∪ last = ", (set_text(g, acc), bool(last))], "formula", indent=1)
            for w in last:
                G.vertex(w).state("reached", "frontier")
            A.set_items([item(g, v, "added") if v in last else item(g, v) for v in acc])
            L.set_items([item(g, v) for v in last])
            tr.commit(f"{k}. neighbors={set_text(g, nb)}, last={set_text(g, last)}, "
                      f"accessible={set_text(g, acc)}." + ("" if last else " last = ∅."),
                      title=f"Ітерація {k}", lecture=LECTURE)
        V.set(результат="FALSE")
        tr.explain([f"last = ∅, t = {vname(g, t)} не досягнуто ⇒ граф не s-t-зв'язний, ", ("return FALSE", True)],
                   "result")
        tr.commit(f"last = ∅, t = {vname(g, t)} не досягнуто → return FALSE.", title="Результат", lecture=LECTURE)
        return {"connected": False, "accessible": acc, "neighbors": [], "iterations": k, "source": s, "target": t}
