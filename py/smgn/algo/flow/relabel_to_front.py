"""A18. «Підняти у голову» (relabel-to-front, лк11-12 с.26–30, сл.107–111). SPEC.md §A18.

Припустима дуга: c_f(u,v) > 0 і h_u = h_v + 1; припустимий підйом: u переповнена і з неї не виходить
жодної припустимої дуги (с.27, сл.108). Розрядка u: поки u переповнена — перебрати сусідів і виконати
припустимі push; якщо за перебір не було жодного push — підняти u (с.28, сл.109).
Алгоритм (с.29, сл.110): ініціалізація як у базовому (h(s) = V, насичення дуг з s; «розрядка витоку» — це
воно, Q-28); списки сусідів фіксовані; L — усі вершини, крім s і t; it — на голову L. Поки it вказує на
вершину: розрядити її; якщо висота змінилась — перенести на початок L (разом з it); it++.
Прикладу в лекції немає (Q-29): перевіряється лише фінальний потік. Початковий порядок L і порядок
сусідів — за іменем [П] (параметри initial_order, vertex_order).
"""
from ..base import AlgoMeta, Param, Problem
from ..registry import register
from .preflow import PushRelabelBase, pr_params
from .push_relabel import parse_vertices


@register
class RelabelToFront(PushRelabelBase):
    meta = AlgoMeta(id="relabel_to_front", spec="A18", title="Push-relabel: «підняти у голову» (relabel-to-front)",
                    lab=5, lecture="лк11-12 с.26–30 (сл.107–111)", variants=[2, 7, 12, 17, 22],
                    requires={"directed": True, "weights": "nonneg", "source": True, "sink": True},
                    example="G-Flow")
    params = pr_params(False) + [
        Param("initial_order", "text", "Початковий список L", default="", optional=True, question="Q-29",
              help="Вершини через пробіл (усі, крім s і t). Порожньо — у порядку сусідів (vertex_order). "
                   "Лекція: «у довільному порядку»."),
    ]
    side_panel = "L"
    lecture = "лк11-12 с.29 (сл.110)"

    def setup(self, P, p, tr):
        mid = [v for v in P.R.order if v not in (P.s, P.t)]
        mid.sort(key=P.R.sort_key(P.mode))
        given = parse_vertices(p.get("initial_order"), P.R.g, "Початковий список L")
        if given:
            if sorted(given) != sorted(mid):
                raise Problem("Початковий список L має містити кожну вершину, крім s і t, рівно один раз: "
                              + " ".join(P.R.name(v) for v in mid))
            mid = given
        self.L, self.it = mid, 0
        self.discharges = []

    def draw_side(self, P, tr, current=None):
        L = tr.list("L", title="Список L (it — поточна)", kind="sequence")
        items = []
        for i, v in enumerate(self.L):
            it = {"text": f"{P.R.name(v)}: h={P.h[v]}, e={P.e[v]}" + ("  ← it" if i == self.it else ""),
                  "ref": {"panel": "Gf", "vertex": v}}
            if i == self.it:
                it["state"] = ["current"]
            elif i == 0:
                it["state"] = ["head"]
            items.append(it)
        L.set_items(items)

    def loop(self, P, p, tr):
        R = P.R
        k, skipped = 0, []
        while self.it < len(self.L):
            u = self.L[self.it]
            if not P.overflowing(u):
                skipped.append(R.name(u))         # розрядка непереповненої вершини нічого не змінює
                self.it += 1
                continue
            k += 1
            lead = (f"it пройшов {', '.join(skipped)} — " + ("не переповнена" if len(skipped) == 1 else "не переповнені")
                    + ", розрядка нічого не змінює."
                    if skipped else "")
            skipped = []
            tr.record_choice("rtf_vertex", [], R.name(u), "rule:list")
            self.pass_why = (f"Покажчик it у списку L = ({', '.join(R.name(x) for x in self.L)}) стоїть на {R.name(u)}; "
                             "розрядка: проходи, доки вершина переповнена.")

            def finish(h0, u=u):
                if P.h[u] != h0:
                    self.L.remove(u)
                    self.L.insert(0, u)
                    self.it = 1
                    return (f"Розрядку {R.name(u)} закінчено; висота змінилась ({h0} → {P.h[u]}) — {R.name(u)} "
                            f"переставлено на голову L, it++ → "
                            + (R.name(self.L[1]) if len(self.L) > 1 else "кінець списку") + ".")
                self.it += 1
                nxt = R.name(self.L[self.it]) if self.it < len(self.L) else "кінець списку"
                return f"Розрядку {R.name(u)} закінчено; висота не змінилась — it++ → {nxt}."
            ops = self.discharge(tr, P, u, f"{k}. Розрядка {R.name(u)}: ", finish=finish, lead=lead)
            self.discharges.append((R.name(u), [self._op_str(P, o) for o in P.ops[-len(ops):]]))
        if skipped:
            tr.explain(f"it пройшов {', '.join(skipped)} — не переповнені, і дійшов до кінця L ⇒ зупинка.", "check")
            self.frame(tr, P, f"it пройшов {', '.join(skipped)} (" + ("не переповнена" if len(skipped) == 1 else "не переповнені") + f") і дійшов до кінця L: алгоритм зупиняється.",
                       "it — кінець списку L", level="detail")

    def extra_result(self, P):
        return {"discharges": self.discharges, "L": [P.R.name(v) for v in self.L]}
