"""A12. Модифікований Кайбель–Пейнхардт для орієнтованих графів (лк07-10 с.30–32, приклад с.32 / сл.79).
SPEC.md §A12.

L — мінімальна, H — максимальна вага, U — дуги з вагами від L до H (спочатку U = E). Поки L ≠ H:
M — медіана ваг U; T — тонкі (вага < M), F — товсті; приховати T; s-t-зв'язний (A13) →
T видалено назавжди, L, U = F; інакше відновити T, H, U = T. Товсті дуги не стягуються.

Параметри (Q-18, Q-19):
- median: для парної кількості — середнє двох середніх (сл.79: 4.5, 7.5; типово), нижня або верхня;
- lh_rule: weights — L = мінімальна вага F, H = максимальна вага T (так на сл.79: L=5, H=7; типово);
  median — L = M, H = M (так у тексті сл.78; тоді цикл закінчується, коли в U лишилась одна вага).
Якщо T порожня (повтори ваг: медіана дорівнює мінімуму U), тонкими беруться дуги з вагою ≤ M (Q-17),
інакше ітерація нічого не змінила б і цикл не закінчився б.
Неорієнтований граф теж приймається: ребро працює в обидва боки (мережа_1 для непарних варіантів).
"""
from ..base import AlgoMeta, Param, Algorithm
from ..registry import register, get
from ...trace.tracer import SLOT
from .common import (HIDDEN, SHOW, st_params, resolve_st, vname, ename, eitem, reachable, median,
                     num, fmt, check_weights)

LECTURE = "лк07-10 с.30–32 (сл.77–79)"


@register
class KPDirected(Algorithm):
    meta = AlgoMeta(id="kp_directed", spec="A12", title="Кайбель–Пейнхардт, модифікований (орієнтований граф)",
                    lab=4, lecture=LECTURE, variants=["непарні"],
                    requires={"directed": None, "weights": "positive", "source": True, "sink": True},
                    uses=["st_connectivity"], example="G-KPd")
    params = st_params() + [
        Param("median", "enum", "Медіана парної кількості ваг", default="mean", question="Q-18",
              options=[{"value": "mean", "label": "середнє двох середніх (сл.79: 4.5, 7.5)"},
                       {"value": "lower", "label": "нижня з двох"},
                       {"value": "upper", "label": "верхня з двох"}]),
        Param("lh_rule", "enum", "Нові L і H", default="weights", question="Q-19",
              options=[{"value": "weights", "label": "фактичні ваги: L = min F, H = max T (як на сл.79)"},
                       {"value": "median", "label": "L = M, H = M (як у тексті сл.78)"}]),
    ]

    def run(self, graph, params, tr):
        p = resolve_st(self, graph, params)
        check_weights(graph)
        s, t = p["source"], p["target"]
        mmode = p["median"] or "mean"
        lh = p["lh_rule"] or "weights"
        cur = graph.copy()
        a13 = get("st_connectivity")
        V = tr.vars("vars", title="Змінні")
        W = lambda e: num(e.attrs["w"])          # noqa: E731

        def draw(title, thin=(), trial=False):
            G = tr.graph("G", title=title, directed=cur.directed, layout="main", from_graph=cur,
                         edge_label=lambda e: fmt(W(e)))
            for e in cur.edges.values():
                G.edge(e.id).attr(w=e.attrs["w"])
            G.vertex(s).state("source")
            G.vertex(t).state("sink")
            for eid in thin:
                G.edge(eid).state("thin", *(("trial",) if trial else ()))
            return G

        def table(U, thin, mids):
            T = tr.table("U", title="U (за вагою)", columns=["#", "дуга", "вага", "T/F"])
            rows = []
            for i, e in enumerate(U):
                cells = [i + 1, {"v": ename(cur, e), "ref": {"panel": "G", "edge": e.id}}, e.attrs["w"],
                         "T" if e.id in thin else "F"]
                if i in mids:
                    cells = [dict(c, state=["current"]) if isinstance(c, dict) else {"v": c, "state": ["current"]}
                             for c in cells]
                rows.append(cells)
            T.set_rows(rows)

        U = sorted(cur.edges.values(), key=W)
        L, H = W(U[0]), W(U[-1])
        draw("G")
        tr.layout(("row", ["G", ("column", ["vars"])]))
        V.set(s=vname(cur, s), t=vname(cur, t), L=L, H=H, **{"|U|": len(U)})
        tr.explain("Модифікований Кайбель–Пейнхардт для орієнтованого графа [лк07-10 сл.78]: L — мінімальна, H — "
                   "максимальна вага дуг, U — дуги з вагами від L до H (спочатку U = E). Поки L ≠ H: M — медіана ваг U, "
                   "T — тонкі дуги U (вага < M), F — товсті; ховаємо T і перевіряємо s-t-зв'язність. Так — L = M, U = F; "
                   "ні — відновлюємо T, H = M, U = T.")
        tr.explain([f"L = min w = ", (fmt(L), True), ", H = max w = ", (fmt(H), True), f", |U| = |E| = {len(U)}."],
                   "formula")
        if lh == "weights":
            tr.explain("L і H беремо фактичними вагами дуг, як на сл.79 (Q-19).", indent=1)
        if not reachable(cur, s, t):
            tr.explain(f"{vname(cur, s)} і {vname(cur, t)} не з'єднані — найширшого s-t-шляху немає.", "result")
            tr.commit(f"{vname(cur, s)} і {vname(cur, t)} не з'єднані жодним шляхом — найширшого s-t-шляху немає.",
                      title="Початковий граф", lecture=LECTURE)
            return {"width": None, "source": s, "target": t, "iterations": 0}
        tr.commit(f"L = {fmt(L)}, H = {fmt(H)}; U = E ({len(U)} дуг).", title="Початковий граф", lecture=LECTURE)

        k = 0
        while L != H:
            if lh == "median" and len({W(e) for e in U}) <= 1:
                break
            k += 1
            ws = [W(e) for e in U]
            n = len(ws)
            M = median(ws, mmode)
            mids = [n // 2] if n % 2 else ([n // 2 - 1, n // 2] if mmode == "mean" else
                                          [n // 2 - 1] if mmode == "lower" else [n // 2])
            T = [e for e in U if W(e) < M]
            note = None
            if not T:
                T = [e for e in U if W(e) <= M]
                note = {"q": "Q-17", "text": f"Дуг з вагою < M = {fmt(M)} немає (повтори ваг) — тонкими взято дуги "
                                             f"з вагою ≤ M, інакше ітерація нічого не змінила б."}
            F = [e for e in U if e not in T]
            tids = [e.id for e in T]
            if n % 2:
                mtext = f"M = {fmt(M)} ({n // 2 + 1}-ша з {n} ваг U)"
            elif mmode == "mean":
                mtext = f"M = {fmt(M)} (середнє {n // 2}-ї і {n // 2 + 1}-ї ваг: {fmt(ws[n // 2 - 1])} і {fmt(ws[n // 2])})"
            else:
                mtext = f"M = {fmt(M)} ({mids[0] + 1}-ша з {n} ваг U)"
            t_txt = ", ".join(eitem(cur, e) for e in T)
            tr.explain(f"Ітерація {k}: L = {fmt(L)} ≠ H = {fmt(H)}. U за вагою: "
                       + ", ".join(eitem(cur, e) for e in U) + ".", "heading")
            tr.explain(["M = ", (fmt(M), True), " — " + mtext.split("(", 1)[1].rstrip(")") if "(" in mtext else ""],
                       "formula", indent=1)
            tr.explain(f"T (вага < M): {t_txt}; F: " + (", ".join(eitem(cur, e) for e in F) or "∅") + ".", indent=1)
            # а) медіана, T і F
            draw(f"Ітерація {k}", tids)
            table(U, tids, mids)
            tr.layout(("row", ["G", ("column", ["U", "vars", SLOT])]))
            V.items = [i for i in V.items if i["name"] != "s-t-зв'язний"]
            V.set(ітерація=k, M=M, **{"|U|": n, "|T|": len(T), "|F|": len(F)})
            tr.commit(f"{mtext}. T (вага < M): {t_txt}. Ховаємо тонкі дуги й перевіряємо s-t-зв'язність.",
                      title=f"Ітерація {k}: M = {fmt(M)}", level="detail", lecture=LECTURE,
                      notes=[note] if note else None)
            # б) A13 без тонких дуг
            gsub = cur.copy()
            for eid in tids:
                gsub.edges[eid].attrs[HIDDEN] = True
                gsub.edges[eid].attrs[SHOW] = ["thin", "trial"]
            title = f"Перевірка s-t-зв'язності без тонких (ітерація {k})"
            with tr.sub(f"it{k}.conn.", title=title, share={"G": ("G", title)}, group=f"it{k}.conn") as sub:
                ok = a13.run(gsub, {"source": s, "target": t}, sub)["connected"]
            # в) рішення
            if ok:
                L = (min(W(e) for e in F) if F else M) if lh == "weights" else M
                newU = F
            else:
                H = max(W(e) for e in T) if lh == "weights" else M
                newU = T
            tr.explain(f"Перевірка s-t-зв'язності без T (кроки — у групі перед кадром): "
                       + ("TRUE" if ok else "FALSE") + ".", "check")
            if ok:
                tr.explain(["Зв'язний ⇒ ширина ≥ M; тонкі видаляємо назавжди; L = "
                            + (f"min w(F) = min({', '.join(fmt(W(e)) for e in F)}) = " if lh == "weights" and F else "M = "),
                            (fmt(L), True), ", U = F."], "formula", indent=1)
            else:
                tr.explain(["Не зв'язний ⇒ ширина < M; тонкі відновлюємо; H = "
                            + (f"max w(T) = max({', '.join(fmt(W(e)) for e in T)}) = " if lh == "weights" else "M = "),
                            (fmt(H), True), ", U = T."], "formula", indent=1)
            tr.explain(f"Тепер L = {fmt(L)}, H = {fmt(H)}, |U| = {len(newU)}.")
            draw(f"Ітерація {k}: M = {fmt(M)}. Hide “thin”", tids, trial=True)
            V.set(L=L, H=H, **{"s-t-зв'язний": "TRUE" if ok else "FALSE"})
            if ok:
                verdict = (f"граф зв'язний → тонкі видалено назавжди; L = {fmt(L)}"
                           + (f" (мінімальна вага F)" if lh == "weights" else " (= M)") + f", H = {fmt(H)}, U = F.")
            else:
                verdict = (f"граф не зв'язний → тонкі відновлено; L = {fmt(L)}, H = {fmt(H)}"
                           + (" (максимальна вага T)" if lh == "weights" else " (= M)") + ", U = T.")
            notes = [{"q": "Q-19", "text": "L і H — фактичні ваги дуг, як на сл.79 (у тексті сл.78 — L = M, H = M)."}] \
                if lh == "weights" and ((ok and L != M) or (not ok and H != M)) else None
            tr.commit(f"M = {fmt(M)}, без тонких дуг ({t_txt}) {verdict}",
                      title=f"Ітерація {k}: M = {fmt(M)}", lecture=LECTURE, notes=notes)
            if ok:
                for eid in tids:
                    cur.remove_edge(eid)
            U = sorted(newU, key=W)
            V.set(**{"|U|": len(U)})

        width = L if L == H else min(W(e) for e in U)
        draw("Final graph")
        tr.layout(("row", ["G", ("column", ["vars"])]))
        V.items = [i for i in V.items if i["name"] not in ("M", "|T|", "|F|", "s-t-зв'язний")]
        V.set(L=L, H=H, ширина=width)
        if L == H:
            tr.explain(f"L = H = {fmt(L)} — цикл завершено.", "result")
        else:
            tr.explain(f"У U лишилась одна вага — ширина = min w(U) = {fmt(width)}.", "result")
        tr.explain([f"Ширина найширшого {vname(cur, s)}–{vname(cur, t)}-шляху = ", (fmt(width), True)], "result")
        tr.commit(f"L = {fmt(L)}, H = {fmt(H)} → ширина найширшого {vname(cur, s)}–{vname(cur, t)}-шляху = "
                  f"{fmt(width)}. Лишилось дуг: {len(cur.edges)}.", title="Final graph", lecture=LECTURE)
        return {"width": width, "source": s, "target": t, "iterations": k, "L": L, "H": H,
                "final_edges": list(cur.edges)}
