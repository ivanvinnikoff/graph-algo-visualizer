"""A6. k найкоротших шляхів: модифікована Дейкстра з чергою «купа масивів» (лк07-10 с.2–9,
сл.49–56; еталон — с.7, сл.54 «Черга як купа масивів»). SPEC.md §A6.

У черзі лежать шляхи. count[v] — скільки найкоротших шляхів до v уже знайдено; count[s]=k
одразу. Вилучаємо найкоротший шлях s→u: якщо count[u]=k — нічого; інакше count[u]++ і
шляхи s→u→v додаються для всіх дуг u→v з count[v]<k.

Черга «купа масивів» (лаба): у кожної вершини масив на k комірок, упорядкований за довжиною;
у верхній купі кожна вершина один раз з ключем = голова масиву. Повний масив приймає новий
шлях, лише якщо він строго коротший за останній (той зникає назавжди). Режим «купа
елементів» (с.7 вгорі) — звичайна черга з пріоритетами без обмеження місткості.

Кадр (frame) = одне вилучення (кадр 1 — старт з s). Перед кадром — дрібні кроки (detail):
вилучення і кожна розглянута дуга (додано / витіснено / відкинуто / пропущено).
"""
from ..base import Algorithm, AlgoMeta, Param, ChoicePoint
from ..registry import register
from ...model.ids import natural_key
from .common import Path, path_name, out_arcs, check_nonneg, check_k, fmt

TIES = {
    "fifo": "Раніше доданий шлях (FIFO)",
    "name_asc": "Менше ім'я кінцевої вершини",
}
QUEUES = {
    "arrays": "Купа масивів (лаба, сл.54 внизу)",
    "elements": "Купа елементів (сл.54 вгорі)",
}
LECTURE = {"arrays": "лк07-10 с.7 (сл.54), «Черга як купа масивів»",
           "elements": "лк07-10 с.3–4, 7 (сл.50–51, 54 «Черга як купа елементів»)"}


@register
class KShortest(Algorithm):
    meta = AlgoMeta(id="k_shortest", spec="A6", title="k найкоротших шляхів (модифікована Дейкстра)",
                    lab=2, lecture="лк07-10 с.2–9 (сл.49–56), приклад с.3–4, 7",
                    requires={"directed": None, "weights": "nonneg", "source": True, "sink": False},
                    example="G5")
    params = [
        Param("source", "vertex", "Джерело s"),
        Param("k", "int", "k (скільки шляхів до кожної вершини)", default=2),
        Param("queue", "enum", "Черга шляхів", default="arrays",
              options=[{"value": k, "label": v} for k, v in QUEUES.items()],
              help="Лаба: купа масивів. Купа елементів — для порівняння (сл.54 вгорі; Q-10)."),
        Param("target", "vertex", "Цільова вершина t", optional=True,
              help="Необов'язково: для завдання «від 1 до 8»."),
        Param("stop_at_target", "bool", "Зупинитися, коли count[t] = k", default=False,
              question="Q-08", help="Вимкнено — як у лекції: до порожньої черги."),
        Param("ties", "rule", "Нічия серед рівних довжин", default="fifo",
              options=[{"value": k, "label": v} for k, v in TIES.items()],
              lecture_default=False, question="Q-03"),
    ]
    choice_points = [ChoicePoint("heap_tie", "Вибір серед шляхів рівної довжини", list(TIES), "fifo", "Q-03")]

    def run(self, graph, params, tr):
        p = self.resolve_params(graph, params)
        check_nonneg(graph, "пошук k найкоротших шляхів")
        k = p["k"] = check_k(p["k"])
        s, t, mode, ties = p["source"], p["target"], p["queue"] or "arrays", p["ties"] or "fifo"
        stop = bool(p["stop_at_target"]) and t is not None
        order = graph.order()
        lab = {v: graph.vertices[v].label for v in order}
        name = lambda P: path_name(graph, P.verts)
        ptxt = lambda P: f"{name(P)} {fmt(P.length)}"
        lecture = LECTURE.get(mode, LECTURE["arrays"])

        count = {v: 0 for v in order}
        count[s] = k
        found = {v: [] for v in order}
        arrays = {v: [] for v in order}      # режим arrays: масиви вершин
        heap = []                            # режим elements: усі шляхи
        seq = [0]

        def nseq():
            seq[0] += 1
            return seq[0]

        # --- панелі ---
        G = tr.graph("G", title="G", directed=graph.directed, layout="main", from_graph=graph,
                     edge_label=lambda e: fmt(e.attrs["w"]))
        if mode == "arrays":
            H = tr.table("H", title=f"Черга: купа масивів (k = {k})", columns=["#"], orientation="columns")
        else:
            H = tr.list("H", title="Черга: купа елементів", kind="heap")
        C = tr.table("C", title="count[v]", columns=["v"] + [lab[v] for v in order])
        P = tr.table("P", title=f"Знайдені шляхи (k = {k})",
                     columns=["v"] + [str(i + 1) for i in range(k)])
        V = tr.vars("vars", title="Змінні")
        tr.layout(("row", ["G", ("column", ["H", "C", "P", "vars"])]))

        def key_v(v):
            hd = arrays[v][0]
            return (hd.length, hd.seq) if ties == "fifo" else (hd.length, natural_key(lab[v]), hd.seq)

        def key_p(P):
            return (P.length, P.seq) if ties == "fifo" else (P.length, natural_key(lab[P.end]), P.seq)

        def heap_order():
            return sorted([v for v in order if arrays[v]], key=key_v)

        def cell(P, new):
            st = (["changed"] if P.seq in new else []) + (["loop"] if P.has_loop() else [])
            return {"v": ptxt(P), "state": st}

        def draw_queue(new=()):
            if mode == "arrays":
                cols = heap_order()
                H.columns = ["#"] + [lab[v] for v in cols]
                H.set_rows([[str(r + 1)] + [cell(arrays[v][r], new) if r < len(arrays[v]) else None
                                            for v in cols] for r in range(k)])
            else:
                items = []
                for P in sorted(heap, key=key_p):
                    st = (["added"] if P.seq in new else []) + (["loop"] if P.has_loop() else [])
                    items.append({"text": name(P), "key": P.length, "state": st,
                                  "ref": {"panel": "G", "vertex": P.end}})
                H.set_items(items)

        def draw_counts(changed=()):
            C.set_rows([["count"] + [{"v": count[v], "state": ["changed"] if v in changed else []}
                                     for v in order]])
            P.set_rows([[lab[v]] + [({"v": ptxt(found[v][i]), "state": ["changed"]}
                                     if v in changed and i == len(found[v]) - 1 else ptxt(found[v][i]))
                                    if i < len(found[v]) else None for i in range(k)]
                        for v in order if v != s])

        def paint_graph(changed=()):
            for v in order:
                c = count[v]
                st = ["final"] if c >= k else ["partial"] if c > 0 else ["unvisited"]
                if v == s:
                    st = ["source"] + st
                G.vertex(v).set(*st).badge(str(c), changed=v in changed).attr(count=c)
            for e in graph.edges.values():
                ref = G.edge(e.id).clear("dead", "path")
                if count[e.u] >= k or count[e.v] >= k:
                    ref.state("dead")

        def show_path(P):
            for eid in P.edges:
                G.edge(eid).state("path")
            G.vertex(P.end).state("current")

        def queue_size():
            return sum(len(a) for a in arrays.values()) if mode == "arrays" else len(heap)

        # --- вставка нового шляху ---
        def offer(Q):
            """Повертає (подія, витіснений шлях | None, пояснення)."""
            v = Q.end
            if mode == "elements":
                heap.append(Q)
                return "added", None, f"додано {ptxt(Q)}"
            arr = arrays[v]
            if len(arr) < k:
                arr.append(Q)
                arr.sort(key=lambda x: (x.length, x.seq))
                return "added", None, f"додано {ptxt(Q)} у масив {lab[v]}"
            last = arr[-1]
            if Q.length < last.length:
                arr.pop()
                arr.append(Q)
                arr.sort(key=lambda x: (x.length, x.seq))
                return "evicted", last, (f"додано {ptxt(Q)}; масив {lab[v]} повний, "
                                         f"витіснено {ptxt(last)}")
            rel = "=" if Q.length == last.length else ">"
            return "rejected", None, (f"відкинуто {ptxt(Q)}: масив {lab[v]} повний, "
                                      f"{fmt(Q.length)} {rel} {fmt(last.length)} (останній — {name(last)})")

        def expand(Pu, frame_no):
            """Шляхи Pu→v для дуг u→v з count[v]<k. Пише detail-кроки, повертає підсумок."""
            u = Pu.end
            added, evicted, rejected, skipped = [], [], [], []
            new = set()
            for eid, v, w in out_arcs(graph, u):
                if count[v] >= k:
                    skipped.append(lab[v])
                    tr.explain(f"{lab[u]}→{lab[v]}: count[{lab[v]}] = {count[v]} = k — шлях до {lab[v]} не додаємо.",
                               "check", indent=1)
                    G.vertex(u).state("current")
                    G.edge(eid).state("examined")
                    tr.commit(f"{lab[u]}→{lab[v]}: count[{lab[v]}] = {count[v]} = k — шлях до {lab[v]} не додаємо.",
                              title=f"Кадр {frame_no}: дуга {lab[u]}→{lab[v]}", level="detail")
                    continue
                Q = Pu.extend(v, eid, w, nseq())
                ev, old, txt = offer(Q)
                tr.explain([f"{lab[u]}→{lab[v]}: count[{lab[v]}] = {count[v]} < k; довжина {name(Q)} = "
                            f"{fmt(Pu.length)} + {fmt(w)} = ", (fmt(Q.length), ev != "rejected"), f" — {txt}"],
                           "formula", indent=1)
                if ev == "rejected":
                    rejected.append(Q)
                else:
                    added.append(Q)
                    new.add(Q.seq)
                    if old is not None:
                        evicted.append(old)
                G.vertex(u).state("current")
                G.edge(eid).state("examined")
                draw_queue(new)
                tr.commit(f"{lab[u]}→{lab[v]}: {ptxt(Pu)} + {fmt(w)} = {fmt(Q.length)} — {txt}.",
                          title=f"Кадр {frame_no}: дуга {lab[u]}→{lab[v]}", level="detail")
            return added, evicted, rejected, skipped, new

        def summary(added, evicted, rejected, skipped):
            parts = []
            if added:
                parts.append("Додано: " + ", ".join(ptxt(x) for x in added) + ".")
            if evicted:
                parts.append("Витіснено назавжди: " + ", ".join(ptxt(x) for x in evicted) + ".")
            if rejected:
                parts.append("Відкинуто: " + ", ".join(ptxt(x) for x in rejected) + ".")
            if skipped:
                parts.append("До вершин з count = k не йдемо: " + ", ".join(skipped) + ".")
            return " ".join(parts)

        def queue_text():
            if mode == "arrays":
                return "; ".join(f"{lab[v]}:[" + ", ".join(ptxt(x) for x in arrays[v]) + "]"
                                 for v in heap_order()) or "порожньо"
            return ", ".join(ptxt(x) for x in sorted(heap, key=key_p)) or "порожньо"

        # --- кадр 1: старт з s ---
        P0 = Path((s,), (), 0, nseq())
        found[s].append(P0)
        paint_graph()
        V.set(k=k, вилучено="—")
        draw_queue()
        draw_counts()
        G.vertex(s).state("current")
        tr.explain("Модифікація Дейкстри [лк07-10 сл.49]: у черзі — шляхи, а не вершини; count[v] — кількість "
                   "знайдених найкоротших шляхів до v. Вилучаємо найкоротший шлях v₀→u: якщо count[u] = k — нічого "
                   "не робимо, інакше count[u]++ і додаємо шляхи v₀→u→v для дуг u→v з count[v] < k.")
        tr.explain(f"k = {k}, v₀ = {lab[s]}; черга — "
                   + ("купа масивів (у кожної вершини масив з ≤ k шляхів, повний масив витісняє найдовший)."
                      if mode == "arrays" else "купа елементів (усі шляхи в одній купі)."), indent=1)
        tr.explain(f"Шлях {lab[s]} довжини 0 — перший «найкоротший» до {lab[s]}; приймаємо count[{lab[s]}] = k = {k}, "
                   f"тож шляхи назад у {lab[s]} не додаються.", "formula")
        tr.commit(f"Старт з {lab[s]}: count[{lab[s]}] = k = {k} (шляхи назад у {lab[s]} не додаються). "
                  f"Додаємо шляхи з {lab[s]} до сусідів.", title="Кадр 1: старт", level="detail",
                  lecture=lecture)
        added, evicted, rejected, skipped, new = expand(P0, 1)
        paint_graph()
        G.vertex(s).state("current")
        draw_queue(new)
        draw_counts()
        tr.commit(f"Старт з {lab[s]}: count[{lab[s]}] = {k}. {summary(added, evicted, rejected, skipped)} "
                  f"Черга: {queue_text()}.", title="Кадр 1", lecture=lecture)

        frame_no = 1
        while queue_size():
            frame_no += 1
            # --- вилучення ---
            if mode == "arrays":
                hord = heap_order()
                top = hord[0]
                tied = [v for v in hord if arrays[v][0].length == arrays[top][0].length]
                Pu = arrays[top].pop(0)
                if len(tied) > 1:
                    tr.record_choice("heap_tie", [lab[v] for v in tied], lab[top], f"rule:{ties}")
            else:
                heap.sort(key=key_p)
                tied = [x for x in heap if x.length == heap[0].length]
                Pu = heap.pop(0)
                if len(tied) > 1:
                    tr.record_choice("heap_tie", [name(x) for x in tied], name(Pu), f"rule:{ties}")
            u = Pu.end
            tie_note = ""
            if len(tied) > 1:
                others = ([name(arrays[v][0]) for v in tied if v != top] if mode == "arrays"
                          else [name(x) for x in tied if x is not Pu])
                tie_note = (f" Рівна довжина з {', '.join(others)}: обрано {name(Pu)} "
                            f"за правилом «{TIES[ties]}».")
            V.set(k=k, вилучено=ptxt(Pu))
            tr.explain(f"Кадр {frame_no}. Найкоротший шлях у черзі: {ptxt(Pu)}.", "heading")
            if len(tied) > 1:
                tr.explain(tie_note.strip(), indent=1)
            paint_graph()
            show_path(Pu)
            draw_queue()

            if count[u] >= k:
                loop = " (шлях має цикл)" if Pu.has_loop() else ""
                notes = None
                if mode == "elements" and any(count[v] < k for _, v, _ in out_arcs(graph, u)):
                    notes = [{"q": "Q-10", "text": "За текстом сл.49 шлях до вершини з count = k нічого не "
                                                   "породжує. На сл.54 (купа елементів) після ad 14 є adf 23 — "
                                                   "розбіжність слайдів."}]
                tr.explain(f"count[{lab[u]}] = {count[u]} = k ⇒ шлях {name(Pu)}{loop} нічого не породжує.", "check")
                tr.explain(f"Черга: {queue_text()}.")
                tr.commit(f"Вилучено {ptxt(Pu)}{loop}: count[{lab[u]}] = k = {k} — нічого не робимо.{tie_note} "
                          f"Черга: {queue_text()}.", title=f"Кадр {frame_no}", lecture=lecture, notes=notes)
                continue

            count[u] += 1
            found[u].append(Pu)
            tr.explain([f"count[{lab[u]}] = {count[u] - 1} < k ⇒ count[{lab[u]}] = ", (str(count[u]), True),
                        f"; {name(Pu)} — {count[u]}-й найкоротший шлях до {lab[u]} (довжина {fmt(Pu.length)})."],
                       "check")
            paint_graph(changed=[u])
            show_path(Pu)
            draw_counts(changed=[u])
            tr.commit(f"Вилучено {ptxt(Pu)}: це {count[u]}-й найкоротший шлях до {lab[u]}, "
                      f"count[{lab[u]}] = {count[u]}.{tie_note}",
                      title=f"Кадр {frame_no}: вилучення", level="detail")
            added, evicted, rejected, skipped, new = expand(Pu, frame_no)
            paint_graph(changed=[u])
            show_path(Pu)
            draw_queue(new)
            draw_counts(changed=[u])
            done = stop and count[t] >= k
            if not added and not rejected:
                tr.explain(f"Нових шляхів з {lab[u]} немає.", indent=1)
            tr.explain(f"Черга: {queue_text()}.")
            if done:
                tr.explain(f"count[{lab[t]}] = k — зупинка (параметр, Q-08).", "result")
            tail = f" Зупинка: count[{lab[t]}] = k (Q-08)." if done else \
                ("" if queue_size() else " Черга порожня — кінець.")
            tr.commit(f"Вилучено {ptxt(Pu)}: count[{lab[u]}] = {count[u]}. "
                      f"{summary(added, evicted, rejected, skipped)} Черга: {queue_text()}.{tail}",
                      title=f"Кадр {frame_no}", lecture=lecture)
            if done:
                break

        # --- підсумок ---
        paint_graph()
        draw_queue()
        draw_counts()
        V.set(k=k, вилучено="—")
        res_txt = "; ".join(f"{lab[v]}: " + ", ".join(ptxt(x) for x in found[v])
                            for v in order if v != s and found[v])
        less = [lab[v] for v in order if v != s and count[v] < k]
        tr.explain(f"Черга порожня (або досягнуто умову зупинки). {k} найкоротших шляхів від {lab[s]}:", "result")
        for v in order:
            if v != s:
                tr.explain(f"{lab[v]}: " + (", ".join(ptxt(x) for x in found[v]) or "немає")
                           + (f" (лише {count[v]} < k)" if count[v] < k else ""), "result", indent=1)
        tr.commit(f"{k} найкоротших шляхів: {res_txt or 'немає'}." +
                  (f" Менше ніж {k} шляхів: {', '.join(less)}." if less else ""),
                  title=f"Результат: {k} найкоротших шляхів", lecture="лк07-10 с.4 (сл.51), «Two shortest paths»")

        return {"source": s, "k": k,
                "paths": {v: [[list(x.verts), x.length] for x in found[v]] for v in order if v != s},
                "count": dict(count)}
