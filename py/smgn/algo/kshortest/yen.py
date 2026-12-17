"""A7. Алгоритм Йєна, k найкоротших шляхів без циклів (лк07-10 с.11–14, сл.58–61;
приклад — с.13, сл.60). SPEC.md §A7.

A¹ — Дейкстра s→t (підзапуск A1). Для Aᵏ кожна вершина i шляху Aᵏ⁻¹ від s до передостанньої —
точка розгалуження: корінь Rᵢ = префікс Aᵏ⁻¹ до i; для кожного Aʲ, що починається з Rᵢ,
тимчасово прибираємо дугу vᵢʲ→vᵢ₊₁ʲ; Дейкстра i→t дає відгалуження Sᵢ; кандидат Rᵢ∪Sᵢ іде в B.
Aᵏ = найкоротший у B. Лекційний варіант: B очищується після кожного k (Q-11), вершини кореня
не прибираються, лише дуги (Q-12).

Кадри (frame) = кадри сл.60: A¹; кожна точка розгалуження (прибрані дуги сховано, корінь
кольором Aᵏ⁻¹, відгалуження кольором Aᵏ); підсумок Aᵏ. Кроки вкладеної Дейкстри — detail
у групі (як у Джонсона, Q-06).
"""
from ..base import Algorithm, AlgoMeta, Param, ChoicePoint, Problem
from ..registry import register, get
from ..rules import RULES as DIJ_RULES
from ...trace.tracer import SLOT
from .common import path_name, check_nonneg, check_k, fmt, num, INF

COLORS = ["path", "path2", "path3"]          # A¹ зелений, A² червоний, A³ жовтий (сл.60)
SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
B_MODES = {"lecture": "Очищувати B після кожного k (як у лекції)",
           "standard": "Не очищувати B (стандартний Йєн)"}
ROOT_MODES = {"arcs_reject_loops": "Прибирати лише дуги; кандидати з циклом відкидати",
              "remove_vertices": "Прибирати також вершини кореня (стандартний Йєн)"}
B_TIES = {"first_found": "Перший знайдений (менший i)", "fewest_edges": "Менше дуг, далі перший знайдений"}


def sup(n):
    return str(n).translate(SUP)


def color(j):
    return COLORS[(j - 1) % len(COLORS)]


@register
class Yen(Algorithm):
    meta = AlgoMeta(id="yen", spec="A7", title="Алгоритм Йєна (k найкоротших шляхів)", lab=2,
                    lecture="лк07-10 с.11–14 (сл.58–61), приклад с.13 (сл.60)",
                    requires={"directed": None, "weights": "nonneg", "source": True, "sink": True},
                    uses=["A1"], example="G-Yen")
    params = [
        Param("source", "vertex", "Початок s"),
        Param("target", "vertex", "Кінець t", optional=True, help="Порожньо — остання вершина."),
        Param("k", "int", "k (скільки шляхів)", default=3),
        Param("b_mode", "enum", "Контейнер B", default="lecture",
              options=[{"value": k, "label": v} for k, v in B_MODES.items()], question="Q-11"),
        Param("root_mode", "enum", "Корінь Rᵢ", default="arcs_reject_loops",
              options=[{"value": k, "label": v} for k, v in ROOT_MODES.items()], question="Q-12"),
        Param("b_ties", "rule", "Нічия в B", default="first_found",
              options=[{"value": k, "label": v} for k, v in B_TIES.items()],
              lecture_default=False, question="Q-13"),
        Param("ties", "rule", "Дейкстра: нічия серед рівних міток", default="name_asc",
              options=[{"value": k, "label": v} for k, v in DIJ_RULES.items()],
              lecture_default=False, question="Q-03"),
    ]
    choice_points = [ChoicePoint("b_tie", "Вибір з B серед рівних довжин", list(B_TIES), "first_found", "Q-13")]

    def run(self, graph, params, tr):
        p = self.resolve_params(graph, params)
        check_nonneg(graph, "алгоритм Йєна")
        order = graph.order()
        if p["target"] is None:
            p["target"] = order[-1]
        s, t = p["source"], p["target"]
        if s == t:
            raise Problem("s і t мають бути різними вершинами")
        K = p["k"] = check_k(p["k"])
        b_mode = p["b_mode"] or "lecture"
        root_mode = p["root_mode"] or "arcs_reject_loops"
        b_ties = p["b_ties"] or "first_found"
        dties = p["ties"] or "name_asc"
        lab = {v: graph.vertices[v].label for v in order}
        pn = lambda verts: "(" + path_name(graph, verts, sep="-") + ")" if verts else "()"
        arrow = "→" if graph.directed else "–"
        dij = get("dijkstra")
        lecture = "лк07-10 с.13 (сл.60)"

        def arc_id(u, v):
            """Найлегша дуга u→v (для паралельних — мінімальна вага)."""
            best = None
            for e in graph.out(u):
                if e.other(u) == v and (not graph.directed or e.u == u):
                    if best is None or num(e.attrs["w"]) < num(best.attrs["w"]):
                        best = e
            return best.id

        def length(verts):
            return sum(num(graph.edges[arc_id(a, b)].attrs["w"]) for a, b in zip(verts, verts[1:]))

        def arcs_of(verts):
            return [arc_id(a, b) for a, b in zip(verts, verts[1:])]

        # --- панелі ---
        G = tr.graph("G", title="G", directed=graph.directed, layout="main", from_graph=graph,
                     edge_label=lambda e: fmt(e.attrs["w"]))
        A = tr.list("A", title="Знайдені шляхи A", kind="sequence")
        B = tr.list("B", title="Контейнер кандидатів B", kind="set")
        V = tr.vars("vars", title="Змінні")
        tr.layout(("row", ["G", ("column", [SLOT, "A", "B", "vars"])]))

        found = []          # [(verts, d)]
        cands = []          # [(verts, d, i, seq)]
        seq = [0]

        def base_graph():
            for v in order:
                G.vertex(v).set(*(["source"] if v == s else []))
            for e in graph.edges.values():
                G.edge(e.id).set()

        def draw_A(new=None):
            A.set_items([{"text": f"A{sup(j + 1)} = {pn(vs)}, d={fmt(d)}",
                          "state": [color(j + 1)] + (["added"] if j == new else [])}
                         for j, (vs, d) in enumerate(found)])

        def draw_B(cur_seq=None, picked_seq=None):
            items = []
            for vs, d, i, sq in sorted(cands, key=lambda c: c[3]):
                st = (["added"] if sq == cur_seq else []) + (["current"] if sq == picked_seq else [])
                items.append({"text": f"i={lab[i]}: {pn(vs)}", "key": d, "state": st,
                              "ref": {"panel": "G", "vertex": i}})
            B.set_items(items)

        def paint_found():
            for j, (vs, _) in enumerate(found):
                for eid in arcs_of(vs):
                    G.edge(eid).state(color(j + 1))

        def dijkstra(gsub, src, title, gid):
            with tr.sub(f"{gid}.", title=title, share={"G": ("G", title)}, group=gid) as sub:
                r = dij.run(gsub, {"source": src, "target": t, "ties": dties}, sub)
            return r["paths"].get(t), r["dist"].get(t)

        # --- A¹ ---
        V.set(k=1, i="—")
        base_graph()
        draw_A()
        draw_B()
        tr.explain(f"Алгоритм Йєна [лк07-10 сл.58–59]: k = {K} найкоротших шляхів без циклів з s = {lab[s]} у t = {lab[t]}. "
                   "A¹ — Дейкстрою; для Aᵏ перебираємо вузли i шляху Aᵏ⁻¹ (крім t), будуємо кореневий шлях Rᵢ, "
                   "тимчасово прибираємо дуги i→(наступна) з усіх Aʲ, що починаються з Rᵢ, і шукаємо Дейкстрою "
                   "відгалуження Sᵢ. Кандидат Aᵏᵢ = Rᵢ ∪ Sᵢ іде в B; найкоротший у B стає Aᵏ.")
        tr.commit(f"Шукаємо {K} найкоротших шляхів без циклів з {lab[s]} у {lab[t]}. "
                  f"A¹ знаходимо алгоритмом Дейкстри.", title="Старт", level="detail", lecture=lecture)
        P1, d1 = dijkstra(graph.copy(), s, f"Дейкстра {lab[s]}→{lab[t]} (A¹)", "dij1")
        base_graph()
        if P1 is None:
            tr.explain(f"Дейкстра не дійшла до {lab[t]}: шляху з {lab[s]} у {lab[t]} немає.", "result")
            tr.commit(f"Шляху з {lab[s]} у {lab[t]} немає.", title="Результат", lecture=lecture)
            return {"paths": [], "source": s, "target": t, "k": K}
        found.append((P1, d1))
        paint_found()
        draw_A(new=0)
        tr.explain(f"Дейкстра {lab[s]}→{lab[t]} (кроки — у групі перед кадром):", "heading")
        tr.explain(["A¹ = ", (pn(P1), True), f", d = " + " + ".join(
            fmt(num(graph.edges[e].attrs["w"])) for e in arcs_of(P1)) + f" = {fmt(d1)}"], "formula", indent=1)
        tr.commit(f"A¹ = {pn(P1)}, d = {fmt(d1)}.", title="A¹", lecture=lecture)

        for k in range(2, K + 1):
            prev, _ = found[-1]
            V.set(k=k, i="—")
            if b_mode == "lecture":
                cands = []
            new_here = 0
            for idx in range(len(prev) - 1):
                i = prev[idx]
                R = prev[:idx + 1]
                hidden = []
                for vs, _ in found:
                    if tuple(vs[:idx + 1]) == tuple(R) and len(vs) > idx + 1:
                        eid = arc_id(vs[idx], vs[idx + 1])
                        if eid not in hidden:
                            hidden.append(eid)
                gsub = graph.copy()
                for eid in hidden:
                    gsub.remove_edge(eid)
                removed_v = []
                if root_mode == "remove_vertices":
                    removed_v = [x for x in R[:-1]]
                    for x in removed_v:
                        gsub.remove_vertex(x)
                rtxt = f"R{sup(k - 1)}{lab[i]} = {pn(R)}"
                htxt = ", ".join(f"{lab[graph.edges[e].u]}{arrow}{lab[graph.edges[e].v]}" for e in hidden)
                # кадр-підготовка: прибрані дуги
                base_graph()
                V.set(k=k, i=lab[i])
                for eid in arcs_of(R):
                    G.edge(eid).state(color(k - 1))
                for eid in hidden:
                    G.edge(eid).state("hidden")
                for x in removed_v:
                    G.vertex(x).state("hidden")
                G.vertex(i).state("current")
                draw_B()
                tr.explain(f"k = {k}, вузол розгалуження i = {lab[i]} (вузол {idx + 1} шляху A{sup(k - 1)}).", "heading")
                tr.explain(f"Кореневий шлях {rtxt}.", indent=1)
                for j, (vs, _) in enumerate(found):
                    if tuple(vs[:idx + 1]) == tuple(R) and len(vs) > idx + 1:
                        tr.explain(f"A{sup(j + 1)} = {pn(vs)} починається з R ⇒ прибираємо дугу "
                                   f"{lab[vs[idx]]}{arrow}{lab[vs[idx + 1]]} (довжина ∞).", "check", indent=1)
                if removed_v:
                    tr.explain(f"Вершини кореня {', '.join(lab[x] for x in removed_v)} прибрано, щоб "
                               "відгалуження не повертались у корінь (параметр).", indent=1)
                tr.commit(f"k={k}, i={lab[i]}: {rtxt}; тимчасово прибираємо {htxt or '—'}"
                          + (f" і вершини {', '.join(lab[x] for x in removed_v)}" if removed_v else "")
                          + f". Дейкстра {lab[i]}→{lab[t]}.",
                          title=f"k={k}, i={lab[i]}: корінь", level="detail", lecture=lecture)

                S, dS = dijkstra(gsub, i, f"Дейкстра {lab[i]}→{lab[t]} (k={k}, i={lab[i]})", f"dij{k}.{lab[i]}")

                base_graph()
                V.set(k=k, i=lab[i])
                for eid in arcs_of(R):
                    G.edge(eid).state(color(k - 1))
                for eid in hidden:
                    G.edge(eid).state("hidden")
                for x in removed_v:
                    G.vertex(x).state("hidden")
                G.vertex(i).state("current")
                head = f"i={lab[i]}, {rtxt}, S{sup(k - 1)}{lab[i]} = "
                notes = None
                tr.explain(f"Дейкстра {lab[i]}→{lab[t]} без прибраних дуг (кроки — у групі перед кадром):", indent=1)
                if S is None:
                    tr.explain(f"S{sup(k - 1)}{lab[i]} = (): без прибраних дуг з {lab[i]} у {lab[t]} шляху немає — "
                               "кандидата немає.", "check", indent=1)
                    draw_B()
                    txt = f"{head}(), A{sup(k - 1)}{lab[i]} = () — шляху з {lab[i]} у {lab[t]} немає."
                else:
                    for eid in arcs_of(S):
                        G.edge(eid).state(color(k))
                    cand = tuple(R[:-1]) + tuple(S)
                    d = length(cand)
                    txt = f"{head}{pn(S)}, A{sup(k - 1)}{lab[i]} = {pn(cand)}, d={fmt(d)}"
                    tr.explain(f"Відгалуження S{sup(k - 1)}{lab[i]} = {pn(S)}, d(S) = {fmt(dS)}.", "formula", indent=1)
                    tr.explain([f"A{sup(k - 1)}{lab[i]} = R ∪ S = ", (pn(cand), True), ", d = "
                                + " + ".join(fmt(num(graph.edges[e].attrs["w"])) for e in arcs_of(cand))
                                + f" = {fmt(d)}"], "formula", indent=1)
                    if len(set(cand)) != len(cand):
                        draw_B()
                        txt += " — кандидат має цикл, відкидаємо (Q-12)."
                        tr.explain("Кандидат має повторну вершину (цикл) — відкидаємо (Q-12).", "check", indent=1)
                        notes = [{"q": "Q-12", "text": "Відгалуження повернулося в корінь: кандидат з циклом відкинуто."}]
                    elif any(tuple(vs) == cand for vs, _ in found) or any(tuple(c[0]) == cand for c in cands):
                        draw_B()
                        txt += " — такий шлях уже є, не додаємо."
                        tr.explain("Такий шлях уже є в A або B — не додаємо.", "check", indent=1)
                    else:
                        seq[0] += 1
                        cands.append((cand, d, i, seq[0]))
                        new_here += 1
                        draw_B(cur_seq=seq[0])
                        txt += " → у B."
                        tr.explain("Нового шляху ще немає ні в A, ні в B ⇒ додаємо в контейнер B.", "check", indent=1)
                tr.commit(txt, title=f"k={k}, i={lab[i]}", lecture=lecture, notes=notes)

            # --- вибір Aᵏ ---
            base_graph()
            V.set(k=k, i="—")
            if not cands:
                paint_found()
                draw_A()
                draw_B()
                tr.explain(f"B порожній ⇒ шляхів без циклів з {lab[s]} у {lab[t]} лише {len(found)} (< k = {K}).",
                           "result")
                tr.commit(f"B порожній: шляхів без циклів з {lab[s]} у {lab[t]} лише {len(found)} (< k = {K}).",
                          title=f"A{sup(k)}: немає", lecture=lecture)
                break
            if b_ties == "fewest_edges":
                keyf = lambda c: (c[1], len(c[0]), c[3])
            else:
                keyf = lambda c: (c[1], c[3])
            best = min(cands, key=keyf)
            tied = [c for c in cands if c[1] == best[1]]
            tie_txt = ""
            if len(tied) > 1:
                tr.record_choice("b_tie", [pn(c[0]) for c in tied], pn(best[0]), f"rule:{b_ties}")
                tie_txt = (f" Нічия d={fmt(best[1])}: " + ", ".join(pn(c[0]) for c in tied) +
                           f"; обрано {pn(best[0])} за правилом «{B_TIES[b_ties]}» (Q-13).")
            draw_B(picked_seq=best[3])
            found.append((list(best[0]), best[1]))
            cands = [c for c in cands if c is not best]
            paint_found()
            draw_A(new=len(found) - 1)
            tr.explain(f"Вибір A{sup(k)}: найкоротший у B.", "heading")
            for vs, d, i, sq in sorted(cands + [best], key=lambda c: c[3]):
                tr.explain([f"{pn(vs)}: d = ", (fmt(d), sq == best[3])], "check", indent=1)
            if len(tied) > 1:
                tr.explain(tie_txt.strip(), indent=1)
            tr.explain([f"A{sup(k)} = ", (pn(best[0]), True), f", d = {fmt(best[1])}"
                        + ("; контейнер B очищується [сл.59]." if b_mode == "lecture" else
                           "; решта кандидатів лишається в B (параметр).")], "formula")
            clr = " B очищено." if b_mode == "lecture" and k < K else ""
            tr.commit(f"A{sup(k)} = найкоротший у B: {pn(best[0])}, d={fmt(best[1])}.{tie_txt}{clr}",
                      title=f"A{sup(k)}", lecture=lecture,
                      notes=[{"q": "Q-13", "text": "Нічия в B: лекція обрала a-b-d-f."}] if len(tied) > 1 else None)
            if b_mode == "lecture":
                cands = []
                draw_B()

        base_graph()
        paint_found()
        draw_A()
        draw_B()
        V.set(k=len(found), i="—")
        for j, (vs, d) in enumerate(found):
            tr.explain(f"A{sup(j + 1)} = {pn(vs)}, d = {fmt(d)}", "result")
        if len(found) < K:
            tr.explain(f"Знайдено лише {len(found)} шляхів без циклів (< k = {K}).", "result")
        tr.commit("Результат: " + ", ".join(f"A{sup(j + 1)} = {pn(vs)} {fmt(d)}" for j, (vs, d) in enumerate(found))
                  + ".", title="Результат", lecture=lecture)
        return {"source": s, "target": t, "k": K,
                "paths": [[list(vs), d] for vs, d in found]}
