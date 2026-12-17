"""A9. Корзинний варіант Дейкстри (лк07-10 с.22–24, приклад с.23 / сл.70). SPEC.md §A9.

1. p=1; розбити ребра на s(p) корзин за вагами.  2. Вага ребра := номер корзини.  3. p++.
4. A8 (контейнерна черга) на номерах корзин → cap_i; k_min = min cap.
5. Видалити ребра корзин 1..k_min−1.  6. Корзину cap_i з більш ніж одним ребром розбити
на s(p) корзин; сусідні порожні корзини об'єднати.  7. Немає розбиттів — кінець, інакше п.2.

Розбиття (Q-15) — параметри: розклад s(p), спосіб (рівні інтервали / медіанне), межі діапазону.
Типово (відтворює сл.70): s = 3, 3, 2; рівні інтервали з цілими межами lo + ⌈k·(hi−lo)/s⌉;
корзина, у якій різних ваг не більше за s, ділиться на окремі значення; lo = 0, hi — max ваги,
округлений угору до десятків (53 → 60).
"""
import math
from ..base import AlgoMeta, Param, Problem, Algorithm
from ..registry import register, get
from ...trace.tracer import SLOT
from .common import fmt, num, source_label_param, check_weights, edge_name

NCOL = 5


def bstate(n):
    return f"bucket{(n - 1) % NCOL + 1}"


class Bucket:
    """Корзина: діапазон (lo; hi] або окреме значення value."""
    __slots__ = ("lo", "hi", "value")

    def __init__(self, lo=None, hi=None, value=None):
        self.lo, self.hi, self.value = lo, hi, value

    def has(self, w):
        return w == self.value if self.value is not None else self.lo < w <= self.hi

    def text(self, top_open=False):
        if self.value is not None:
            return fmt(self.value)
        return f"({fmt(self.lo)};{fmt(self.hi)}{')' if top_open else ']'}"


def plural(n, one, few, many):
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} {one}"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} {few}"
    return f"{n} {many}"


def parse_schedule(text):
    try:
        vals = [int(x) for x in str(text or "").replace(";", ",").replace(" ", ",").split(",") if x.strip()]
    except ValueError:
        raise Problem(f"розклад s(p): очікую цілі числа через кому, отримано «{text}»")
    if not vals or any(v < 2 for v in vals):
        raise Problem("розклад s(p): потрібні цілі числа ≥ 2, наприклад «3, 3, 2»")
    return vals


def split_bucket(b, weights, s, mode, integer):
    """Розбиття корзини b на s частин; weights — ваги ребер у ній (з повтором)."""
    distinct = sorted(set(weights))
    if len(distinct) <= s:
        return [Bucket(value=w) for w in distinct]
    if mode == "median":
        ws = sorted(weights)
        n = len(ws)
        bounds = []
        for k in range(1, s):
            x = ws[math.ceil(k * n / s) - 1]
            if x >= distinct[-1]:            # межа не може відрізати найбільшу вагу від корзини
                x = distinct[-2]
            if x not in bounds:
                bounds.append(x)
        bounds = sorted(bounds) + [b.hi]
    else:
        bounds = []
        for k in range(1, s + 1):
            x = b.lo + k * (b.hi - b.lo) / s
            x = math.ceil(x) if integer else x
            x = min(x, b.hi)
            if (not bounds or x > bounds[-1]) and x > b.lo:
                bounds.append(x)
    out, lo = [], b.lo
    for x in bounds:
        out.append(Bucket(lo, x))
        lo = x
    return out


@register
class WidestBuckets(Algorithm):
    meta = AlgoMeta(id="widest_buckets", spec="A9", title="Найширші шляхи: корзинний варіант Дейкстри",
                    lab=3, lecture="лк07-10 с.22–24, приклад с.23 (сл.70)",
                    requires={"directed": None, "weights": "positive", "source": True, "sink": False},
                    uses=["widest_container"], example="G-W")
    params = [
        Param("source", "vertex", "Джерело s"),
        Param("s_schedule", "text", "Розклад s(p) через кому", default="3, 3, 2", lecture_default=False,
              question="Q-15", help="s(1), s(2), …; далі повторюється останнє. На сл.70 підписано s(2)=2, "
                                    "але (20;40] поділено на три частини — тому типово 3, 3, 2"),
        Param("split", "enum", "Спосіб розбиття", default="equal", question="Q-15",
              options=[{"value": "equal", "label": "рівні інтервали (цілі межі вгору)"},
                       {"value": "median", "label": "медіанне (рівна кількість ребер)"}]),
        Param("lo", "text", "Нижня межа діапазону", default="0", question="Q-15"),
        Param("hi", "text", "Верхня межа діапазону", default="", question="Q-15",
              help="Порожньо — max ваги, округлений угору до десятків (53 → 60, як на сл.70)"),
        source_label_param(),
    ]

    def run(self, graph, params, tr):
        p = self.resolve_params(graph, params)
        check_weights(graph)
        s = p["source"]
        sched = parse_schedule(p["s_schedule"])
        mode = p["split"] or "equal"
        order = graph.order()
        lab = {v: graph.vertices[v].label for v in order}
        ws_all = [num(e.attrs["w"]) for e in graph.edges.values()]
        integer = all(float(w).is_integer() for w in ws_all)

        def number(x, name, default):
            if x in (None, ""):
                return default
            try:
                v = float(str(x).replace(",", "."))
            except ValueError:
                raise Problem(f"{name}: «{x}» — не число")
            return int(v) if v.is_integer() else v
        wmax = max(ws_all) if ws_all else 1
        lo = number(p["lo"], "нижня межа", 0)
        hi = number(p["hi"], "верхня межа", int(math.ceil(wmax / 10) * 10) if wmax >= 10 else math.ceil(wmax) + 1)
        if not (lo < min(ws_all, default=lo + 1)) or hi < wmax:
            raise Problem(f"діапазон ({fmt(lo)};{fmt(hi)}] має містити всі ваги ({fmt(min(ws_all))}…{fmt(wmax)})")

        def S(pp):
            return sched[min(pp, len(sched)) - 1]

        cur = graph.copy()
        a8 = get("widest_container")
        lecture = self.meta.lecture
        V = tr.vars("vars", title="Змінні")

        max_w = max(ws_all)

        def btext(bs, i, b):
            return b.text(top_open=(i == len(bs) - 1 and b.value is None and b.hi > max_w))

        def bucket_of(w, bs):
            return next(i for i, b in enumerate(bs, 1) if b.has(w))

        def draw_G(bs, title):
            G = tr.graph("G", title=title, directed=cur.directed, layout="main", from_graph=cur)
            for e in cur.edges.values():
                n = bucket_of(num(e.attrs["w"]), bs)
                G.edge(e.id).set(bstate(n)).label(str(n)).attr(w=e.attrs["w"], bucket=n)
            for v in order:
                G.vertex(v).set("unvisited")
            G.vertex(s).set("source", "settled")
            return G

        def table_B(bs):
            top = max_w
            kind = "value" if any(b.value is not None for b in bs) else "range"
            B = tr.table("B", title="Корзини", columns=["bucket"] + [str(i) for i in range(1, len(bs) + 1)])
            B.set_rows([[kind] + [b.text(top_open=(i == len(bs) - 1 and b.value is None and b.hi > top))
                                  for i, b in enumerate(bs)]])

        # Initial graph
        G0 = tr.graph("G", title="Initial graph", directed=cur.directed, layout="main", from_graph=cur,
                      edge_label=lambda e: fmt(e.attrs["w"]))
        for v in order:
            G0.vertex(v).set("unvisited")
        G0.vertex(s).set("source", "settled")
        tr.layout(("row", ["G", ("column", ["vars"])]))
        V.set(p=1, **{"s(p)": S(1)}, діапазон=f"({fmt(lo)};{fmt(hi)}]")
        tr.explain("Корзинний варіант Дейкстри [лк07-10 сл.69]: 1) p = 1, розбиваємо ребра на s(p) корзин за вагою; "
                   "2) вага ребра := номер корзини; 3) p++; 4) Дейкстра з контейнерною чергою дає cap — номер корзини "
                   "найширшого шляху до кожної вершини, k_min = min cap; 5) видаляємо ребра корзин 1…k_min − 1; "
                   "6) корзини cap з кількома ребрами розбиваємо на s(p), сусідні порожні об'єднуємо; "
                   "7) якщо розбиттів не було — кінець, інакше п.2.")
        tr.explain(f"Ваги ребер: {fmt(min(ws_all))}…{fmt(wmax)}; діапазон корзин ({fmt(lo)};{fmt(hi)}]; "
                   f"розклад s(p) = {', '.join(str(x) for x in sched)}; розбиття — "
                   f"{'рівні інтервали' if mode == 'equal' else mode}.", "formula")
        tr.commit(f"Початковий граф. Ваги ребер — від {fmt(min(ws_all))} до {fmt(wmax)}; діапазон корзин "
                  f"({fmt(lo)};{fmt(hi)}].", title="Initial graph", lecture=lecture)

        pp = 1
        # п.1: перше розбиття — завжди на інтервали (окремі значення — лише якщо різних ваг ≤ s)
        buckets = split_bucket(Bucket(lo, hi), ws_all, S(1), mode, integer)
        it = 0
        caps = {}
        while True:
            it += 1
            # п.2: вага := номер корзини
            G = draw_G(buckets, f"p={pp}, s({pp})={S(pp)}")
            table_B(buckets)
            tr.layout(("row", ["G", ("column", ["B", "vars", SLOT])]))
            V.set(p=pp, **{"s(p)": S(pp)}, k_min="—")
            sizes = {i: sum(1 for e in cur.edges.values() if b.has(num(e.attrs["w"])))
                     for i, b in enumerate(buckets, 1)}
            tr.explain(f"п.1–2: p = {pp}, s({pp}) = {S(pp)}; ребру присвоюємо номер корзини, що містить його вагу.",
                       "heading")
            for i, b in enumerate(buckets, 1):
                es = [e for e in cur.edges.values() if b.has(num(e.attrs["w"]))]
                tr.explain(f"Корзина {i}: {btext(buckets, i - 1, b)} — " +
                           (", ".join(f"{edge_name(cur, e)} {fmt(e.attrs['w'])}" for e in es) or "порожня")
                           + (f" → вага {i}" if es else ""), "formula", indent=1)
            tr.commit(f"p={pp}, s({pp})={S(pp)}: {plural(len(buckets), 'корзина', 'корзини', 'корзин')}: " +
                      ", ".join(f"{i}:{btext(buckets, i - 1, b)} ({plural(sizes[i], 'ребро', 'ребра', 'ребер')})"
                                for i, b in enumerate(buckets, 1)) +
                      ". Кожному ребру присвоєно номер його корзини.", title=f"p={pp}, s({pp})={S(pp)}",
                      lecture=lecture)
            # п.3–4: p++, A8 на номерах корзин
            pp += 1
            gsub = cur.copy()
            for e in gsub.edges.values():
                e.attrs["w"] = bucket_of(num(e.attrs["w"]), buckets)
            title = f"Дейкстра з контейнерною чергою на номерах корзин (ітерація {it})"
            with tr.sub(f"it{it}.", title=title, share={"G": ("G", title)}, group=f"it{it}") as sub:
                r = a8.run(gsub, {"source": s, "source_label": p.get("source_label")}, sub)
            caps = {v: c for v, c in r["width"].items() if c is not None}
            if not caps:
                tr.explain(f"З {lab[s]} не досяжна жодна вершина.", "result")
                tr.commit(f"З {lab[s]} не досяжна жодна вершина.", title="Результат", lecture=lecture)
                return {"width": {v: None for v in order}, "source": s, "iterations": it}
            kmin = min(caps.values())
            # After Dijkstra
            D = tr.graph("D", title="After Dijkstra", directed=cur.directed, layout="main", from_graph=cur)
            for e in cur.edges.values():
                n = bucket_of(num(e.attrs["w"]), buckets)
                D.edge(e.id).set(bstate(n)).label(str(n))
            for v in order:
                D.vertex(v).set("unvisited")
                if v in caps:
                    D.vertex(v).badge(str(caps[v])).attr(cap=caps[v])
            D.vertex(s).set("source", "settled")
            # п.5: тонкі ребра
            doomed = [e for e in cur.edges.values() if bucket_of(num(e.attrs["w"]), buckets) < kmin]
            for e in doomed:
                G.edge(e.id).state("removed")
            # п.6: розбиття
            to_split, plan = [], []
            for v in order:
                c = caps.get(v)
                if c is None or c in to_split:
                    continue
                ws = [num(e.attrs["w"]) for e in cur.edges.values() if buckets[c - 1].has(num(e.attrs["w"]))]
                if len(ws) > 1 and len(set(ws)) > 1:
                    to_split.append(c)
            new = []
            for i, b in enumerate(buckets, 1):
                if i < kmin:
                    continue
                if i in to_split:
                    ws = [num(e.attrs["w"]) for e in cur.edges.values() if b.has(num(e.attrs["w"]))]
                    parts = split_bucket(b, ws, S(pp), mode, integer)
                    plan.append(f"{i}:{b.text()} → " + ", ".join(x.text() for x in parts))
                    new.extend(parts)
                else:
                    new.append(b)
            # сусідні порожні корзини об'єднати
            merged = []
            for b in new:
                empty = not any(b.has(num(e.attrs["w"])) for e in cur.edges.values() if e not in doomed)
                prev_empty = merged and merged[-1][1]
                if empty and prev_empty and b.value is None and merged[-1][0].value is None:
                    merged[-1][0].hi = b.hi
                else:
                    merged.append([Bucket(b.lo, b.hi, b.value), empty])
            new = [b for b, _ in merged]
            tr.layout(("row", ["G", "D", ("column", ["B", "vars"])]))
            V.set(p=pp, **{"s(p)": S(pp)}, k_min=kmin)
            capt = ", ".join(f"{lab[v]} {caps[v]}" for v in order if v in caps)
            tr.explain(f"п.4: Дейкстра з контейнерною чергою на номерах корзин (кроки — у групі перед кадром): "
                       f"cap = {capt}.", "formula")
            tr.explain([f"k_min = min(cap) = min({', '.join(str(caps[v]) for v in order if v in caps and v != s)}) = ",
                        (str(kmin), True)], "formula")
            if kmin > 1:
                tr.explain(f"п.5: видаляємо ребра " + ("корзини 1" if kmin == 2 else f"корзин 1…{kmin - 1}") + ": " +
                           (", ".join(f"{edge_name(cur, e)} ({fmt(e.attrs['w'])})" for e in doomed) or "немає") + ".",
                           "check")
            else:
                tr.explain("п.5: k_min = 1 — видаляти нічого.", "check")
            for c in sorted({caps[v] for v in order if v in caps and v != s}):
                ws_c = sorted({num(e.attrs["w"]) for e in cur.edges.values() if buckets[c - 1].has(num(e.attrs["w"]))})
                tr.explain(f"п.6: корзина {c} ({btext(buckets, c - 1, buckets[c - 1])}) має ваги "
                           f"{', '.join(fmt(w) for w in ws_c) or '—'} — "
                           + ("розбиваємо на s(" + str(pp) + ") = " + str(S(pp)) if c in to_split
                              else "одна вага, не розбиваємо"), "check", indent=1)
            if plan:
                tr.explain("Нові корзини: " + "; ".join(plan) + ". Розбиття було ⇒ п.2.")
            else:
                tr.explain("п.7: жодного розбиття не відбулось ⇒ задачу розв'язано.", "result")
            rng = "корзини 1" if kmin == 2 else f"корзин 1…{kmin - 1}"
            del_txt = (f"видаляємо ребра {rng}: " + (", ".join(edge_name(cur, e) for e in doomed) or "корзина порожня")
                       if kmin > 1 else "видаляти нічого (k_min = 1)")
            sp_txt = ("Розбиття з s(" + str(pp) + ")=" + str(S(pp)) + ": " + "; ".join(plan) + "."
                      if plan else "Корзини cap містять по одному ребру (або одній вазі) — розбиттів немає.")
            tr.commit(f"Після Дейкстри: cap = {capt}; k_min = {kmin}, {del_txt}. {sp_txt}",
                      title=f"After Dijkstra ({it})", lecture=lecture)
            for e in doomed:
                cur.remove_edge(e.id)
            if not plan:
                break
            buckets = new

        # результат: корзина cap_v містить одне ребро (або одну вагу) — це і є ширина
        width = {}
        for v in order:
            c = caps.get(v)
            if c is None or v == s:
                width[v] = None
                continue
            b = buckets[c - 1]
            ws = sorted({num(e.attrs["w"]) for e in cur.edges.values() if b.has(num(e.attrs["w"]))})
            width[v] = b.value if b.value is not None else ws[0]
        R = tr.table("R", title="Результат", columns=["vertex"] + [lab[v] for v in order if v != s])
        R.set_rows([["widest path"] + [width[v] for v in order if v != s]])
        tr.layout(("row", ["G", "D", ("column", ["B", "vars", "R"])]))
        tr.explain("Корзина cap кожної вершини містить одну вагу — вона і є ширина найширшого шляху:", "result")
        for v in order:
            if width[v] is not None:
                tr.explain(f"{lab[v]}: корзина {caps[v]} ⇒ ширина {fmt(width[v])}", "result", indent=1)
        tr.commit("Розбиттів не було — задачу розв'язано. Ширини найширших шляхів: " +
                  ", ".join(f"{lab[v]} {fmt(width[v])}" for v in order if width[v] is not None) +
                  ". (Як і на слайді: розбиття на корзини неоптимальне — ітерацій більше, ніж треба.)",
                  title="Результат", lecture=lecture)
        return {"width": width, "source": s, "iterations": it, "caps": caps}
