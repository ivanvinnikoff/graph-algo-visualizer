"""A19. Push-relabel з розрядкою найвищої вершини (лк11-12 с.31, сл.112). SPEC.md §A19.

Замість списку L — масив векторів переповнених вершин, індексований висотою (0 … 2V−1); на розрядку
завжди йде найвища переповнена вершина. Розрядка — як у «підняти у голову» (с.28, сл.109) [П].
Серед вершин однакової висоти — хто раніше потрапив у вектор (fifo) або за іменем (Q-30).
Прикладу в лекції немає (Q-29): перевіряється лише фінальний потік.
"""
from ..base import AlgoMeta, Param
from ..registry import register
from .preflow import PushRelabelBase, pr_params


@register
class HighestLabel(PushRelabelBase):
    meta = AlgoMeta(id="highest_label", spec="A19", title="Push-relabel з розрядкою найвищої вершини",
                    lab=5, lecture="лк11-12 с.31 (сл.112)", variants=[1, 6, 11, 16, 21],
                    requires={"directed": True, "weights": "nonneg", "source": True, "sink": True},
                    example="G-Flow")
    params = pr_params(False) + [
        Param("hl_tie", "enum", "Нічия серед вершин однакової висоти", default="fifo", question="Q-30",
              options=[{"value": "fifo", "label": "хто раніше потрапив у вектор висоти"},
                       {"value": "name", "label": "за порядком вершин (vertex_order)"}]),
    ]
    side_panel = "B"
    lecture = "лк11-12 с.31 (сл.112)"

    def setup(self, P, p, tr):
        self.buckets = {}
        self.tie = p.get("hl_tie") or "fifo"
        self.discharges = []

    def add(self, P, v):
        b = self.buckets.setdefault(P.h[v], [])
        if v not in b:
            b.append(v)

    def draw_side(self, P, tr, current=None):
        T = tr.table("B", title="Вектори переповнених вершин за висотою", columns=["h", "вершини"])
        rows = []
        hs = set(h for h, b in self.buckets.items() if b)
        if current is not None:
            hs.add(P.h[current])
        for h in sorted(hs, reverse=True):
            names = [P.R.name(v) for v in self.buckets.get(h, [])]
            if current is not None and P.h[current] == h:
                rows.append([{"v": h, "state": ["current"]},
                             {"v": ", ".join([f"{P.R.name(current)} (розрядка)"] + names), "state": ["current"]}])
            else:
                rows.append([h, ", ".join(names)])
        if not rows:
            rows.append(["—", "порожньо"])
        T.set_rows(rows)

    def pick(self, P):
        h = max(h for h, b in self.buckets.items() if b)
        b = self.buckets[h]
        u = b[0] if self.tie == "fifo" else min(b, key=P.R.sort_key(P.mode))
        b.remove(u)
        return u, h

    def loop(self, P, p, tr):
        R = P.R
        for v in P.nbrs[P.s]:
            if P.overflowing(v):
                self.add(P, v)
        k = 0
        while any(self.buckets.values()):
            u, h = self.pick(P)
            k += 1
            tr.record_choice("hl_vertex", [], R.name(u), f"rule:{self.tie}")
            self.pass_why = (f"Найвища переповнена вершина (h = {h}) у векторі висот [сл.112]"
                             + ("; нічия — хто раніше потрапив у вектор (Q-30)." if self.tie == "fifo"
                                else "; нічия — за порядком вершин (Q-30)."))

            def finish(h0, u=u):
                hh = f"h: {h0} → {P.h[u]}" if P.h[u] != h0 else "висота не змінилась"
                return (f"Розрядку {R.name(u)} закінчено ({hh}). Далі — найвища переповнена вершина"
                        + (f" (h={max(x for x, b in self.buckets.items() if b)})." if any(self.buckets.values())
                           else ": таких немає."))
            ops = self.discharge(tr, P, u, f"{k}. Розрядка {R.name(u)} (h={h}): ",
                                 on_push=lambda v: self.add(P, v), finish=finish)
            self.discharges.append((R.name(u), [self._op_str(P, o) for o in P.ops[-len(ops):]]))

    def extra_result(self, P):
        return {"discharges": self.discharges}
