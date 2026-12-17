"""A11. Кайбель–Пейнхардт для неорієнтованих графів (лк07-10 с.27–29, приклад с.28 / сл.75). SPEC.md §A11.

Цикл, поки лишилось більше одного ребра:
1. M — медіана ваг усіх ребер поточного графа.  2. Спробувати видалити тонкі ребра (вага < M).
3. Перевірити s-t-зв'язність (A13, підзапуск).  4. Так — тонкі лишаються видаленими
(0-вершини можна видалити — параметр).  5. Ні — відновити тонкі, стягнути всі товсті.
Вага останнього ребра — ширина найширшого s-t-шляху.

Тонкі (Q-17, Q-18): типово «за рангом» — ребра сортуються за (вага, порядок у вводі), тонкі —
нижня половина ⌊m/2⌋, M — вага наступного (медіанного) ребра. Так на сл.75 з двох ребер ваги 9
тонке лише ac (раніше у вводі), а df — медіана. Варіант «за значенням»: M — медіана
(середнє двох середніх для парної кількості), тонкі — вага < M; якщо таких немає (повтори ваг) —
для цієї ітерації береться правило рангу, щоб алгоритм не зациклився.
Стягування — у порядку (вага, порядок у вводі); ім'я злитої вершини — склейка імен (ARCHITECTURE §2.1).
"""
from ..base import AlgoMeta, Param, Problem, Algorithm
from ..registry import register, get
from ...trace.tracer import SLOT
from ...model.ops import merge
from .common import (HIDDEN, SHOW, st_params, resolve_st, vname, ename, eitem, reachable, median,
                     num, fmt, check_weights)

LECTURE = "лк07-10 с.27–28 (сл.74–75)"


@register
class KPUndirected(Algorithm):
    meta = AlgoMeta(id="kp_undirected", spec="A11", title="Кайбель–Пейнхардт (неорієнтований граф)",
                    lab=4, lecture=LECTURE, variants=["парні"],
                    requires={"directed": False, "weights": "positive", "source": True, "sink": True},
                    uses=["st_connectivity"], example="G5")
    params = st_params() + [
        Param("thin_rule", "enum", "Тонкі ребра", default="rank", question="Q-18",
              options=[{"value": "rank", "label": "за рангом: нижня половина за (вага, порядок) — як на сл.75"},
                       {"value": "value", "label": "за значенням: вага < M (M — медіана ваг)"}],
              help="На сл.75 з двох ребер ваги 9 тонким стало лише ac 9"),
        Param("drop_isolated", "bool", "Видаляти 0-вершини", default=False,
              help="Лекція: «можна видалити 0-вершини, а можна й не видаляти»; на сл.75 не видаляли"),
    ]

    def run(self, graph, params, tr):
        if graph.directed:
            raise Problem("A11 працює з неорієнтованим графом (стягування ребер); для орієнтованого — A12")
        p = resolve_st(self, graph, params)
        check_weights(graph)
        s, t = p["source"], p["target"]
        rule = p["thin_rule"] or "rank"
        cur = graph.copy()
        order0 = graph.order()
        labels0 = {v: graph.vertices[v].label for v in order0}
        for i, e in enumerate(cur.edges.values()):
            e.attrs["ord"] = i
        orig_items = {e.id: eitem(graph, e) for e in graph.edges.values()}
        rep = {v: v for v in order0}         # вихідна вершина → поточна (після злиттів)
        a13 = get("st_connectivity")
        V = tr.vars("vars", title="Змінні")

        def rs():
            return rep[s]

        def rt():
            return rep[t]

        def draw(title, mark=None):
            G = tr.graph("G", title=title, directed=False, layout="main", from_graph=cur,
                         edge_label=lambda e: fmt(num(e.attrs["w"])))
            for v in cur.vertices.values():
                if v.attrs.get("members"):
                    G.vertex(v.id).state("merged").members(v.attrs["members"])
            for e in cur.edges.values():
                if e.attrs.get("members"):
                    G.edge(e.id).members(e.attrs["members"])
                G.edge(e.id).attr(w=e.attrs["w"])
            G.vertex(rs()).state("source")
            G.vertex(rt()).state("sink")
            for eid in mark or []:
                G.edge(eid).state("thin")
            return G

        def ranked():
            return sorted(cur.edges.values(), key=lambda e: (num(e.attrs["w"]), e.attrs["ord"]))

        def table(es, thin, mid):
            W = tr.table("W", title="Ваги за рангом", columns=["ранг", "ребро", "вага", "тонке"])
            rows = []
            for i, e in enumerate(es, 1):
                cells = [i, {"v": ename(cur, e), "ref": {"panel": "G", "edge": e.id}}, e.attrs["w"],
                         "так" if e.id in thin else ""]
                if i - 1 == mid:
                    cells = [{"v": c["v"] if isinstance(c, dict) else c, "state": ["current"],
                              **({"ref": c["ref"]} if isinstance(c, dict) else {})} for c in cells]
                rows.append(cells)
            W.set_rows(rows)

        # --- Крок 0 ---
        draw("G")
        tr.layout(("row", ["G", ("column", ["vars"])]))
        V.set(s=labels0[s], t=labels0[t], ребер=len(cur.edges))
        tr.explain("Кайбель–Пейнхардт для неорієнтованого графа [лк07-10 сл.74]: у циклі знаходимо медіану M ваг "
                   "ребер; пробуємо видалити «тонкі» ребра (вага < M) і перевіряємо s-t-зв'язність. Якщо зв'язний — "
                   "тонкі лишаються видаленими; інакше тонкі відновлюємо, а «товсті» стягуємо. Останнє ребро — "
                   "вузьке місце найширшого s-t-шляху.")
        tr.explain(f"s = {labels0[s]}, t = {labels0[t]}; |V| = {len(cur.vertices)}, |E| = {len(cur.edges)}; правило тонких: "
                   + ("перша половина за рангом (вага, порядок вводу)" if rule == "rank" else "вага < M (значення медіани)")
                   + ".", indent=1)
        if not reachable(cur, s, t):
            tr.explain(f"{labels0[s]} і {labels0[t]} не з'єднані — найширшого s-t-шляху немає.", "result")
            tr.commit(f"{labels0[s]} і {labels0[t]} не з'єднані жодним шляхом — найширшого s-t-шляху немає.",
                      title="Початковий граф", lecture=LECTURE)
            return {"width": None, "source": s, "target": t, "iterations": 0}
        tr.commit(f"Початковий граф: {len(cur.vertices)} вершин, {len(cur.edges)} ребер; s = {labels0[s]}, "
                  f"t = {labels0[t]}.", title="Початковий граф", lecture=LECTURE)

        k = 0
        while len(cur.edges) > 1:
            k += 1
            es = ranked()
            m = len(es)
            ws = [num(e.attrs["w"]) for e in es]
            mid = m // 2
            note = None
            if rule == "value":
                M = median(ws, "mean")
                thin = [e for e in es if num(e.attrs["w"]) < M]
                if not thin:
                    thin = es[:mid]
                    note = {"q": "Q-17", "text": f"Ваг, менших за M = {fmt(M)}, немає (повтори ваг) — тонкі взято "
                                                 f"за рангом, щоб ітерація зменшила граф."}
                mtext = f"M = {fmt(M)} (медіана {m} ваг)"
            else:
                M = ws[mid]
                thin = es[:mid]
                mtext = f"M = {fmt(M)} ({mid + 1}-ше з {m} ребер за рангом)"
            thick = [e for e in es if e not in thin]
            tr.explain(f"Ітерація {k}. Ваги за рангом ({m} ребер): "
                       + ", ".join(eitem(cur, e) for e in es) + ".", "heading")
            if rule == "value":
                tr.explain([f"M = медіана = ", (fmt(M), True)] + ([f" (середнє {fmt(ws[mid - 1])} і {fmt(ws[mid])})"]
                                                                  if m % 2 == 0 else []), "formula", indent=1)
            else:
                tr.explain([f"M = вага {mid + 1}-го ребра з {m} за рангом = ", (fmt(M), True)], "formula", indent=1)
            tr.explain(f"Тонкі ({len(thin)}): {', '.join(eitem(cur, e) for e in thin)}; товсті ({len(thick)}): "
                       + ", ".join(eitem(cur, e) for e in thick) + ".", indent=1)
            thin_ids = [e.id for e in thin]
            thin_txt = ", ".join(eitem(cur, e) for e in thin)
            # а) медіана і тонкі
            draw(f"Ітерація {k}", thin_ids)
            table(es, thin_ids, mid if rule == "rank" or note else None)
            tr.layout(("row", ["G", ("column", ["W", "vars", SLOT])]))
            V.set(ітерація=k, ребер=m, M=M)
            V.items = [i for i in V.items if i["name"] not in ("s-t-зв'язний", "ширина")]
            tr.commit(f"{mtext}. Тонкі: {thin_txt}. Пробуємо їх видалити й перевіряємо s-t-зв'язність.",
                      title=f"Ітерація {k}: M = {fmt(M)}", level="detail", lecture=LECTURE,
                      notes=[note] if note else [{"q": "Q-18", "text": "Тонкі — нижня половина за (вага, порядок у "
                                                                     "вводі), як ac 9 на сл.75."}]
                      if rule == "rank" and len(set(ws)) < len(ws) else None)
            # б) вкладена перевірка s-t-зв'язності без тонких ребер
            gsub = cur.copy()
            for eid in thin_ids:
                gsub.edges[eid].attrs[HIDDEN] = True
                gsub.edges[eid].attrs[SHOW] = ["thin"]
            title = f"Перевірка s-t-зв'язності без тонких (ітерація {k})"
            with tr.sub(f"it{k}.conn.", title=title, share={"G": ("G", title)}, group=f"it{k}.conn") as sub:
                ok = a13.run(gsub, {"source": rs(), "target": rt()}, sub)["connected"]
            V.set(**{"s-t-зв'язний": "TRUE" if ok else "FALSE"})
            tr.explain(f"Перевірка s-t-зв'язності без тонких ребер (кроки — у групі перед кадром): "
                       f"{vname(cur, rs())} → {vname(cur, rt())} — " + ("TRUE" if ok else "FALSE") + ".", "check")
            if ok:
                tr.explain("Граф лишився s-t-зв'язним ⇒ тонкі ребра видаляємо (вузьке місце серед товстих).")
                # в) граф зв'язний: тонкі лишаються видаленими
                draw(f"Ітерація {k}: M = {fmt(M)}", thin_ids)
                tr.commit(f"M = {fmt(M)}: без тонких ребер ({thin_txt}) граф лишився s-t-зв'язним → тонкі "
                          f"видалено.", title=f"Ітерація {k}: M = {fmt(M)}", lecture=LECTURE)
                G = draw(f"Ітерація {k}: тонкі видалено")
                for eid in thin_ids:
                    G.edge(eid).state("thin").remove(ghost=True)
                    cur.remove_edge(eid)
                zero = [v for v in cur.vertices if v not in (rs(), rt()) and not cur.incident(v)]
                dropped = []
                if p["drop_isolated"]:
                    for v in zero:
                        G.vertex(v).remove(ghost=True)
                        tr.event("remove_vertex", "G", id=v, reason="0-вершина")
                        cur.remove_vertex(v)
                        dropped.append(v)
                V.set(ребер=len(cur.edges))
                tail = (f" 0-вершини {', '.join(G.vertex(v).label_text or v for v in dropped)} видалено." if dropped
                        else f" 0-вершини ({', '.join(cur.vertices[v].label for v in zero)}) лишаються." if zero
                        else "")
                tr.explain(f"Видалено: {thin_txt}; лишилось ребер: {len(cur.edges)}." + tail)
                tr.commit(f"Тонкі ребра видалено, лишилось {len(cur.edges)}." + tail,
                          title=f"Ітерація {k}: тонкі видалено", level="detail", lecture=LECTURE)
                continue
            # г) не зв'язний: відновити тонкі, стягнути товсті
            thick_txt = ", ".join(eitem(cur, e) for e in thick)
            tr.explain(f"{vname(cur, rs())} і {vname(cur, rt())} без тонких не зв'язні ⇒ вузьке місце серед тонких: "
                       f"тонкі ({thin_txt}) відновлюємо, товсті ({thick_txt}) стягуємо.")
            draw(f"Ітерація {k}: M = {fmt(M)}", thin_ids)
            tr.commit(f"M = {fmt(M)}: без тонких ребер ({thin_txt}) {vname(cur, rs())} і {vname(cur, rt())} не "
                      f"зв'язні → тонкі відновлюємо, товсті ({thick_txt}) стягуємо.",
                      title=f"Ітерація {k}: M = {fmt(M)}", lecture=LECTURE)
            def orig(x):
                return (cur.vertices[x].attrs.get("members") or [x])[0]
            pairs = [(orig(e.u), orig(e.v), e.id, eitem(cur, e)) for e in thick]
            thick_orig = {m for e in thick for m in (e.attrs.get("members") or [e.id])}
            loops_txt, new_vs = [], []
            for u0, v0, _, _ in pairs:
                u, v = rep[u0], rep[v0]        # кінці могли вже злитися (ланцюжок стягувань)
                if u == v:
                    continue
                before = {eid: x.attrs.get("members") or [eid] for eid, x in cur.edges.items()}
                wb = {eid: num(x.attrs["w"]) for eid, x in cur.edges.items()}
                nu, nv = cur.vertices[u].label, cur.vertices[v].label
                nid, loops, created = merge(cur, u, v, order0, labels0)
                tr.event("merge_vertices", "G", **{"from": [u, v], "into": nid})
                for eid in loops:
                    mem = before[eid]
                    contracted = any(m in thick_orig for m in mem)
                    tr.event("remove_edge", "G", id=eid, reason="стягнуто" if contracted else "петля після стягування")
                    loops_txt.extend(orig_items[m] for m in mem if m not in thick_orig)
                tr.explain(f"Стягуємо ребро ({nu},{nv}): {nu} і {nv} → {cur.vertices[nid].label}.", "formula", indent=1)
                for c, olds in created:
                    if len(olds) > 1:
                        ce = cur.edges[c]
                        ww = cur.vertices[ce.other(nid)].label
                        tr.explain([f"паралельні ребра до {ww}: w({cur.vertices[nid].label},{ww}) = max("
                                    + ", ".join(fmt(wb[o]) for o in olds) + ") = ", (fmt(num(ce.attrs["w"])), True)],
                                   "formula", indent=2)
                        tr.event("add_edge", "G", id=c, **{"from": olds},
                                 reason="паралельні ребра після стягування: лишається max ваги")
                for x in (u, v):
                    if x in new_vs:
                        new_vs.remove(x)
                new_vs.append(nid)
                for o in order0:
                    if rep[o] in (u, v):
                        rep[o] = nid
            G = draw(f"Ітерація {k}: стягування")
            for nid in new_vs:
                G.vertex(nid).state("added")
            V.set(ребер=len(cur.edges))
            names = ", ".join(cur.vertices[x].label for x in new_vs)
            if loops_txt:
                tr.explain("Петлі після стягування зникають: " + ", ".join(loops_txt) + ".", indent=1)
            tr.explain(f"Лишилось ребер: {len(cur.edges)}.")
            tr.commit(f"Стягнуто товсті ребра ({', '.join(x[3] for x in pairs)}) → "
                      f"{'вершина' if len(new_vs) == 1 else 'вершини'} {names}."
                      + ((f" Петля ({loops_txt[0]}) зникла." if len(loops_txt) == 1 else
                         f" Петлі ({', '.join(loops_txt)}) зникли.") if loops_txt else "")
                      + f" Лишилось ребер: {len(cur.edges)}.",
                      title=f"Ітерація {k}: стягування", lecture=LECTURE)

        e = next(iter(cur.edges.values()))
        width = num(e.attrs["w"])
        G = draw("Результат")
        G.edge(e.id).state("path")
        tr.layout(("row", ["G", ("column", ["vars"])]))
        V.items = [i for i in V.items if i["name"] not in ("M", "s-t-зв'язний")]
        V.set(ребер=1, ширина=width)
        tr.explain(f"Лишилось одне ребро {eitem(cur, e)} — «вузьке місце» найширшого шляху.", "result")
        tr.explain([f"Ширина найширшого {labels0[s]}–{labels0[t]}-шляху = ", (fmt(width), True)], "result")
        tr.commit(f"Лишилось одне ребро {eitem(cur, e)} — «вузьке місце». Ширина найширшого "
                  f"{labels0[s]}–{labels0[t]}-шляху = {fmt(width)}.", title="Результат", lecture=LECTURE)
        return {"width": width, "source": s, "target": t, "iterations": k, "edge": e.id,
                "members": e.attrs.get("members") or [e.id]}
