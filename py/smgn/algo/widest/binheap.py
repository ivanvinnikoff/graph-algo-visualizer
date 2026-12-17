"""A10. Найширші шляхи: Дейкстра з двійковою чергою (лк07-10 с.18). SPEC.md §A10.

Черга — двійкова max-купа за міткою. Оновлення ключа (Q-16): increase-key з просіюванням
угору (типово) або лінива вставка дубліката з пропуском застарілих записів при вилученні.
Купа показана і як масив (list kind=heap), і як дерево (graph з розкладкою «heap»).
"""
import math
from ..base import AlgoMeta, Param
from ..registry import register
from .common import fmt, INF, source_label_param, SOURCE_LABELS
from .engine import WidestDijkstra


def hid(i):
    return f"h:{i}"


@register
class WidestBinHeap(WidestDijkstra):
    meta = AlgoMeta(id="widest_binheap", spec="A10", title="Найширші шляхи: Дейкстра з двійковою чергою",
                    lab=3, lecture="лк07-10 с.18–19 (сл.65–66)",
                    requires={"directed": None, "weights": "positive", "source": True, "sink": False},
                    example="G-W")
    params = [
        Param("source", "vertex", "Джерело s"),
        Param("update", "enum", "Оновлення ключа", default="increase_key",
              options=[{"value": "increase_key", "label": "increase-key з просіюванням угору"},
                       {"value": "lazy", "label": "лінива вставка дубліката"}],
              lecture_default=False, question="Q-16"),
        source_label_param(),
    ]
    QUEUE_TITLE = "Черга (мітки)"

    def q_setup(self, tr, graph, p):
        self.heap = []          # [(ключ, вершина)], корінь — heap[0]
        self.lazy = p["update"] == "lazy"
        self.src_txt = SOURCE_LABELS[p.get("source_label") or "zero"]
        self.H = tr.list("H", title="Двійкова купа (масив)", kind="heap")
        self.T = tr.graph("HT", title="Двійкова купа (дерево)", directed=False, layout="heap")
        self.tr = tr
        nmax = len(graph.edges) + 1 if self.lazy else len(graph.vertices)
        self.depth = max(1, int(math.log2(max(nmax, 1))))
        self.placed = set()
        tr.layout(("row", ["G", ("column", ["Q", "H", "HT"])]))
        how = "лінива вставка дубліката (застарілі записи пропускаються)" if self.lazy else \
            "increase-key з просіюванням угору"
        return f"Черга — двійкова max-купа за міткою; оновлення ключа: {how}."

    # --- купа ---
    def _key_txt(self, k):
        return "∞" if k == INF else fmt(k)

    def _up(self, i, log):
        h = self.heap
        while i > 0:
            par = (i - 1) // 2
            if h[par][0] < h[i][0]:
                log.append(f"обмін {self.lab[h[i][1]]}↔{self.lab[h[par][1]]}")
                h[par], h[i] = h[i], h[par]
                i = par
            else:
                break

    def _down(self, i, log):
        h, n = self.heap, len(self.heap)
        while True:
            l, r, big = 2 * i + 1, 2 * i + 2, i
            if l < n and h[l][0] > h[big][0]:
                big = l
            if r < n and h[r][0] > h[big][0]:
                big = r
            if big == i:
                break
            log.append(f"обмін {self.lab[h[i][1]]}↔{self.lab[h[big][1]]}")
            h[i], h[big] = h[big], h[i]
            i = big

    def q_push_source(self, s):
        self.heap.append((INF, s))

    def q_update(self, v, old, new):
        log = []
        if old is not None and not self.lazy:
            i = next(j for j, (_, x) in enumerate(self.heap) if x == v)
            self.heap[i] = (new, v)
            self._up(i, log)
            what = f"increase-key {self.lab[v]}: {fmt(old)} → {fmt(new)}"
        else:
            self.heap.append((new, v))
            self._up(len(self.heap) - 1, log)
            what = f"вставка ({self.lab[v]}, {fmt(new)})" + (" — дублікат, старий запис лишається" if old is not None else "")
        return f"Купа: {what}" + (f"; просіювання: {', '.join(log)}." if log else ".")

    def q_extract(self):
        skipped = []
        while self.heap:
            key, v = self.heap[0]
            last = self.heap.pop()
            log = []
            if self.heap:
                self.heap[0] = last
                self._down(0, log)
            if v in self.final or (key != self.cap[v] and not (v == self.s and key == INF)):
                skipped.append(f"{self.lab[v]} {self._key_txt(key)}")
                continue
            sk = f"; пропущено застарілі записи: {', '.join(skipped)}" if skipped else ""
            sift = f"; останній елемент — у корінь, просіювання вниз: {', '.join(log)}" if log else ""
            return v, f" (корінь купи{sk}{sift})"
        return None, ""

    def q_render(self, mark_next=True):
        h = self.heap
        items = []
        for i, (k, v) in enumerate(h):
            stale = v in self.final or (k != self.cap[v] and not (v == self.s and k == INF))
            it = {"text": self.lab[v], "key": self.src_txt if (v == self.s and k == INF) else self._key_txt(k),
                  "ref": {"panel": "G", "vertex": v}}
            if stale:
                it["state"] = ["muted"]
            elif i == 0 and mark_next:
                it["state"] = ["head"]
            items.append(it)
        self.H.set_items(items)
        # дерево: вершини h:1…h:n (позиції масиву), підпис — вершина графа, мітка — ключ
        T = self.T
        for vid in list(T.vertices):
            if int(vid[2:]) > len(h):
                T._drop(T.vertices[vid])
        for eid in list(T.edges):
            if int(eid.split("-")[1][2:]) > len(h):
                T._drop(T.edges[eid])
        for i, (k, v) in enumerate(h, start=1):
            ref = T.vertices.get(hid(i)) or T.add_vertex(hid(i))
            stale = items[i - 1].get("state") == ["muted"]
            sts = ("dim",) if stale else ("frontier", "queued", "current") if (i == 1 and mark_next) else ("frontier", "queued")
            ref.set(*sts)
            ref.label(self.lab[v]).badge(items[i - 1]["key"])
            if i > 1 and f"{hid(i // 2)}-{hid(i)}" not in T.edges:
                T.add_edge(f"{hid(i // 2)}-{hid(i)}", hid(i // 2), hid(i))
            if i not in self.placed:
                self.placed.add(i)
                d = int(math.log2(i))
                x = (i - 2 ** d + 0.5) / 2 ** d
                dy = min(0.34, 1.0 / self.depth)
                hint = {"near": [] if i == 1 else [hid(1)], "dx": 0 if i == 1 else round(x - 0.5, 4),
                        "dy": -0.5 if i == 1 else round(d * dy, 4)}
                self.tr.event("add_vertex", "HT", id=hid(i), hint=hint)
        if h and mark_next:
            return f"Корінь купи — {self.lab[h[0][1]]} ({items[0]['key']})."
        return ""
