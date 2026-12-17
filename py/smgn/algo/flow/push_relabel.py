"""A17. Базовий алгоритм проштовхування передпотоку (лк11-12 с.18–25, сл.99–106). SPEC.md §A17.

Поки можна виконати push або relabel — виконати одну з цих операцій (сл.100):
- push(u,v): u переповнена, (u,v) ∈ G_f, h_u > h_v (сл.101);
- relabel(u): u переповнена і жоден нащадок у G_f не нижчий за u (сл.102).
Лекція не фіксує, яку вершину й операцію брати (Q-26). Тут крок — «прохід» вершини, як кадр сл.103:
якщо в u немає нижчого нащадка — Relabel u; далі Push по всіх нижчих нащадках у порядку сусідів,
поки u переповнена. Вершину для проходу задає правило pr_rule:
- fifo (типово) — черга переповнених вершин: нові переповнені стають у кінець, вершина, що лишилась
  переповненою після проходу, — теж у кінець;
- script — сценарій вершин («a c b d d b c a» — перші 8 кадрів сл.103); коли він вичерпано — далі fifo.
Розбіжності зі слайдом (Q-27): кадр «Relabel d» перед «Push bt» піднімає b; «Relabel a» за правилами
дає h=3 (на слайді 2), тож далі слайд правилам не відповідає.
"""
import re
from ..base import AlgoMeta, Param, Problem
from ..registry import register
from .preflow import PushRelabelBase, pr_params

SLIDE_SCRIPT = "a c b d d b c a"       # кадри 2–9 сл.103, які узгоджуються з правилами (Q-26, Q-27)


def parse_vertices(text, graph, what="Сценарій вершин"):
    if not text:
        return []
    by_label = {v.label: v.id for v in graph.vertices.values()}
    out = []
    for x in [x for x in re.split(r"[\s,;→>]+", str(text).strip()) if x]:
        vid = x if x in graph.vertices else by_label.get(x)
        if vid is None:
            raise Problem(f"{what}: вершини {x} немає в графі")
        out.append(vid)
    return out


@register
class PushRelabel(PushRelabelBase):
    meta = AlgoMeta(id="push_relabel", spec="A17", title="Push-relabel: базовий (максимальний потік)", lab=5,
                    lecture="лк11-12 с.18–25 (сл.99–106)", variants=[3, 8, 13, 18, 23],
                    requires={"directed": True, "weights": "nonneg", "source": True, "sink": True},
                    example="G-Flow")
    params = pr_params(False) + [
        Param("pr_rule", "enum", "Яку вершину обробляти", default="fifo", question="Q-26",
              options=[{"value": "fifo", "label": "черга переповнених вершин (FIFO)"},
                       {"value": "script", "label": "сценарій вершин (поле нижче)"}],
              help="Лекція порядку не фіксує (Q-26). Прохід вершини = [Relabel] + усі можливі Push, як кадр сл.103."),
        Param("script", "text", "Сценарій вершин", default="", optional=True, question="Q-26",
              help=f"Вершини через пробіл, по одній на прохід. Перші кадри сл.103: «{SLIDE_SCRIPT}». "
                   "Коли сценарій закінчиться — далі FIFO."),
    ]
    side_panel = "Q"
    cond_lower = True

    def setup(self, P, p, tr):
        self.queue = []
        self.rule = p.get("pr_rule") or "fifo"
        self.script = parse_vertices(p.get("script"), P.R.g) if self.rule == "script" else []
        self.passes = []

    def draw_side(self, P, tr, current=None):
        L = tr.list("Q", title="Черга переповнених вершин", kind="queue")
        items = []
        if current is not None:
            items.append({"text": f"{P.R.name(current)} (обробляється)", "state": ["current"],
                          "ref": {"panel": "Gf", "vertex": current}})
        for v in self.queue:
            items.append({"text": f"{P.R.name(v)}: e={P.e[v]}", "ref": {"panel": "Gf", "vertex": v}})
        L.set_items(items)

    def enqueue(self, P, v):
        if P.overflowing(v) and v not in self.queue:
            self.queue.append(v)

    def pass_decider(self, P, u):
        state = {"first": True, "i": 0}

        def decide():
            if not P.overflowing(u):
                return None
            if state["first"]:
                state["first"] = False
                if not any(P.h[u] > P.h[v] for v in P.children(u)):
                    return lambda: P.relabel(u)
            nb = P.nbrs[u]
            while state["i"] < len(nb):
                v = nb[state["i"]]
                state["i"] += 1
                if P.cf(u, v) > 0 and P.h[u] > P.h[v]:
                    def act(v=v):
                        op = P.push(u, v)
                        self.enqueue(P, v)
                        return op
                    return act
            return None
        return decide

    def loop(self, P, p, tr):
        for v in P.active():
            self.enqueue(P, v)
        # порядок активації після насичення дуг з s — порядок сусідів s
        self.queue = [v for v in P.nbrs[P.s] if v in self.queue] + [v for v in self.queue if v not in P.nbrs[P.s]]
        k = 0
        warned = False
        while True:
            if not self.queue:
                break
            k += 1
            if k - 1 < len(self.script):
                u = self.script[k - 1]
                by = "script"
                if not P.overflowing(u):
                    raise Problem(f"Сценарій вершин, прохід {k}: вершина {P.R.name(u)} не переповнена "
                                  f"(переповнені: {', '.join(P.R.name(v) for v in self.queue)})")
            else:
                if self.rule == "script" and not warned and self.script:
                    tr.warnings.append(f"сценарій вершин вичерпано після {len(self.script)} проходів — далі FIFO")
                    warned = True
                u = self.queue[0]
                by = "rule:fifo"
            self.pass_why = ("За сценарієм вершин (Q-26)." if by == "script" else
                             "Перша в черзі переповнених вершин (FIFO, Q-26): "
                             + ", ".join(P.R.name(v) for v in self.queue) + ".")
            self.queue.remove(u)
            tr.record_choice("pr_next_vertex", [], P.R.name(u), by)
            ops = self.run_pass(tr, P, u, self.pass_decider(P, u), f"{k}. ",
                                tail=lambda u=u: self._tail(P, u))
            if not ops:
                raise Problem(f"Прохід {k}: з вершини {P.R.name(u)} не можна виконати жодної операції")
            self.passes.append((P.R.name(u), [self._op_str(P, o_) for o_ in P.ops[-len(ops):]]))
            self.enqueue(P, u)

    def _tail(self, P, u):
        R = P.R
        self.enqueue(P, u)
        s = f"{R.name(u)} " + (f"лишається переповненою (e={P.e[u]}) — у кінець черги." if P.overflowing(u)
                               else "більше не переповнена.")
        return s

    def extra_result(self, P):
        return {"passes": self.passes}
