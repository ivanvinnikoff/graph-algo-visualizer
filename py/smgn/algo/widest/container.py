"""A8. Найширші шляхи: Дейкстра з контейнерною чергою (лк07-10 с.18–21, приклад с.19). SPEC.md §A8.

Контейнерна черга: впорядкований масив з m комірок (m — кількість різних ваг ребер);
комірка i — список (стек або вектор) вершин з міткою, що дорівнює i-й вазі. Максимум —
перша непорожня комірка, якщо йти від індексу, де пошук зупинився минулого разу, вниз.
"""
from ..base import AlgoMeta, Param
from ..registry import register
from .common import fmt, source_label_param, edge_name, counting_sort, num
from .engine import WidestDijkstra


@register
class WidestContainer(WidestDijkstra):
    meta = AlgoMeta(id="widest_container", spec="A8", title="Найширші шляхи: Дейкстра з контейнерною чергою",
                    lab=3, lecture="лк07-10 с.18–21, приклад с.19 (сл.66)",
                    requires={"directed": None, "weights": "positive", "source": True, "sink": False},
                    example="G-W")
    params = [
        Param("source", "vertex", "Джерело s"),
        Param("cell", "enum", "Список у комірці", default="stack",
              options=[{"value": "stack", "label": "стек: береться верхній (як на слайді)"},
                       {"value": "vector", "label": "вектор: береться перший доданий"}],
              help="Лекція: «списки можуть бути реалізовані як вектори, або як стеки» [с.20]"),
        source_label_param(),
    ]

    def q_setup(self, tr, graph, p):
        edges, how = counting_sort(graph)
        self.weights = []
        names = {}
        for e in edges:
            w = num(e.attrs["w"])
            if not self.weights or self.weights[-1] != w:
                self.weights.append(w)
            names.setdefault(w, []).append(edge_name(graph, e))
        self.idx = {w: i + 1 for i, w in enumerate(self.weights)}
        self.names = names
        for e in edges:
            self.G.edge(e.id).attr(index=self.idx[num(e.attrs["w"])])
        self.m = len(self.weights)
        self.cells = {i: [] for i in range(1, self.m + 1)}
        self.ptr = self.m
        self.pending = None
        self.stack = p["cell"] == "stack"
        self.C = tr.table("C", title="Контейнерна черга", columns=["index"] + [str(i) for i in range(1, self.m + 1)])
        self.V = tr.vars("vars", title="Пошук максимуму")
        tr.layout(("row", ["G", ("column", ["Q", "C", "vars"])]))
        order_txt = " ".join(f"{i}:{','.join(names[w])} {fmt(w)}" for w, i in self.idx.items())
        sort_txt = "цифровим сортуванням (підрахунком)" if how == "counting" else "стійким сортуванням (ваги дійсні)"
        return (f"Ребра впорядковано {sort_txt}: {order_txt}; m = {self.m} комірок. "
                f"Пошук максимуму починається з комірки {self.m}.")

    def q_push_source(self, s):
        self.pending = s

    def q_update(self, v, old, new):
        lab = self.lab
        if old is not None:
            self.cells[self.idx[old]].remove(v)
        self.cells[self.idx[new]].append(v)
        where = "стека" if self.stack else "вектора"
        move = f"переносимо з комірки {self.idx[old]} " if old is not None else ""
        return f"{lab[v]}: {move}у комірку {self.idx[new]} (вага {fmt(new)}), на вершину {where}." if self.stack else \
            f"{lab[v]}: {move}у комірку {self.idx[new]} (вага {fmt(new)}), у кінець вектора."

    def _next(self):
        i = self.ptr
        while i >= 1 and not self.cells[i]:
            i -= 1
        return i

    def q_extract(self):
        if self.pending is not None:
            s, self.pending = self.pending, None
            return s, " (джерело йде першим)"
        i = self._next()
        if i < 1:
            self.ptr = 0
            return None, ""
        start, self.ptr = self.ptr, i
        cell = self.cells[i]
        v = cell.pop() if self.stack else cell.pop(0)
        scan = f"пошук з комірки {start} до першої непорожньої — {i}" if start != i else f"комірка {i} непорожня"
        take = "верх стека" if self.stack else "перший у векторі"
        return v, f" ({scan}; {take})"

    def q_render(self, mark_next=True):
        lab = self.lab
        depth = max([1] + [len(c) for c in self.cells.values()])
        nxt = self._next() if mark_next and self.pending is None else None
        rows = [["edge"] + [",".join(self.names[w]) for w in self.weights],
                ["weight"] + [w for w in self.weights]]
        for r in range(depth):
            row = ["stack" if r == 0 else ""]
            for i in range(1, self.m + 1):
                c = self.cells[i]
                item = (c[len(c) - 1 - r] if self.stack else c[r]) if r < len(c) else None
                val = lab[item] if item is not None else None
                row.append({"v": val, "state": ["current"]} if (nxt == i and r == 0) else val)
            rows.append(row)
        if not self.stack:
            rows[2][0] = "vector"
        self.C.set_rows(rows)
        if nxt is not None and nxt >= 1:
            self.V.set(**{"пошук з": self.ptr, "наступна комірка": nxt})
            v = self.cells[nxt][-1] if self.stack else self.cells[nxt][0]
            return f"Наступний максимум — комірка {nxt} (вага {fmt(self.weights[nxt - 1])}): {lab[v]}."
        self.V.set(**{"пошук з": self.ptr if self.pending is None else self.m, "наступна комірка": "—"})
        return ""
