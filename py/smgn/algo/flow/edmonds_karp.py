"""A15. Едмондс–Карп (+ обмеження пропускної спроможності вершин) (лк11-12 с.10–11, сл.91–92; с.33, сл.114).
SPEC.md §A15.

Як Форд–Фалкерсон, але s-t-шлях — найкоротший за кількістю дуг: BFS з попередниками (с.10).
Порядок сусідів у BFS — за іменем [В: на сл.92 ітерація 1 бере s-a-b-t, а не рівний за довжиною s-c-d-t].
Обмеження вершин (сл.114, лаба 5: вершина «номер варіанта», 40): v → v′ (v_in) і v″ (v_out), вхідні дуги
йдуть у v′, вихідні — з v″, дуга v′→v″ з ємністю c_v (model/ops.split). Параметр vertex_caps («4:40»);
split_as_step — показати розщеплення окремим кадром (Q-23).
Кадри: [«Розщеплення вершин»], «Початкова мережа», «Ітерація k: c_min = …» (+ дрібний крок «BFS» з
шарами), «Iteration k. Residual network is not connected», «Network flow» (сл.92).
"""
import re
from ..base import AlgoMeta, Param
from ..registry import register
from ...model.ops import split
from .engine import AugmentingPaths
from ...io.grid import parse_value
from .common import flow_params, network_panel, residual_panel, arc, fmt, num, Problem

LECTURE = "лк11-12 с.10–11 (сл.91–92)"


def parse_caps(text, graph):
    """«4:40, d=10» → {id вершини: ємність}."""
    if not text:
        return {}
    by_label = {v.label: v.id for v in graph.vertices.values()}
    caps = {}
    for chunk in re.split(r"[;,\n]+", str(text)):
        chunk = chunk.strip()
        if not chunk:
            continue
        m = re.fullmatch(r"(\S+?)\s*[:=]\s*([0-9.]+)", chunk) or re.fullmatch(r"(\S+)\s+([0-9.]+)", chunk)
        if not m:
            raise Problem(f"Обмеження вершин: не розумію «{chunk}»; формат «4:40»")
        v = m.group(1) if m.group(1) in graph.vertices else by_label.get(m.group(1))
        if v is None:
            raise Problem(f"Обмеження вершин: вершини {m.group(1)} немає в графі")
        caps[v] = parse_value(m.group(2))
    return caps


@register
class EdmondsKarp(AugmentingPaths):
    meta = AlgoMeta(id="edmonds_karp", spec="A15", title="Едмондс–Карп (максимальний потік, обмеження вершин)",
                    lab=5, lecture=LECTURE, variants=[4, 9, 14, 19, 24],
                    requires={"directed": True, "weights": "nonneg", "source": True, "sink": True},
                    example="G-Flow")
    params = flow_params(True) + [
        Param("vertex_caps", "text", "Обмеження вершин c_v", default="", optional=True, question="Q-23",
              help="«вершина:ємність» через кому, напр. «4:40» (лаба 5: вершина з номером варіанта, 40). "
                   "Вершина розщеплюється на v′ → v″ (лк11-12 сл.114)."),
        Param("split_as_step", "bool", "Розщеплення — окремим кадром", default=True, question="Q-23"),
    ]
    lecture = LECTURE
    none_level = "frame"

    def prepare(self, graph, p, tr):
        s, t = p["source"], p["target"]
        caps = parse_caps(p.get("vertex_caps"), graph)
        self.pre_notes = []
        if not caps:
            return graph, s, t
        if not graph.directed:
            raise Problem("Обмеження вершин: задайте мережу як орієнтовану (розщеплення — для дуг)")
        for v in caps:
            if v in (s, t):
                raise Problem(f"Обмеження вершин: {graph.vertices[v].label} — джерело або стік; "
                              f"обмежувати можна лише проміжні вершини")
        before = graph
        g = graph
        inner, made = [], []
        for v, c in caps.items():
            g, vin, vout, _, iid = split(g, v, c)
            inner.append(iid)
            made.append((v, vin, vout, c))
        txt = "; ".join(f"{before.vertices[v].label} → {g.vertices[vin].label}, {g.vertices[vout].label}, "
                        f"дуга {g.vertices[vin].label}→{g.vertices[vout].label} з c = {fmt(c)}"
                        for v, vin, vout, c in made)
        for v, vin, vout, _ in made:
            tr.event("split_vertex", "Gf", **{"from": v, "into": [vin, vout]})
            tr.event("add_vertex", "Gf", id=vin, hint={"near": [v], "dx": -0.09})
            tr.event("add_vertex", "Gf", id=vout, hint={"near": [v], "dx": 0.09})
        if p.get("split_as_step", True):
            G0 = tr.graph("It", title="Transport network, G", directed=True, layout="main", from_graph=before,
                          edge_label=lambda e: fmt(num(e.attrs["w"])))
            G0.vertex(s).state("source", "terminal")
            G0.vertex(t).state("sink", "terminal")
            for v, *_ in made:
                G0.vertex(v).state("current")
            G1 = tr.graph("Gf", title="Розщеплені вершини", directed=True, layout="main", from_graph=g,
                          edge_label=lambda e: fmt(num(e.attrs["w"])))
            G1.vertex(s).state("source", "terminal")
            G1.vertex(t).state("sink", "terminal")
            for v, vin, vout, _ in made:
                G1.vertex(vin).state("added")
                G1.vertex(vout).state("added")
            for iid in inner:
                G1.edge(iid).state("examined")
            tr.layout(("row", ["It", "Gf"]))
            tr.explain("Вершина v з обмеженою пропускною спроможністю cap(v) розщеплюється [лк11-12 сл.114]: "
                       "v → v′ (усі вхідні дуги) і v″ (усі вихідні), додається дуга v′→v″ з c = cap(v).")
            tr.explain(txt, "formula", indent=1)
            tr.commit(f"Обмеження пропускної спроможності вершин (сл.114): {txt}. Вхідні дуги йдуть у v′, "
                      f"вихідні — з v″.", title="Розщеплення вершин", lecture="лк11-12 с.33 (сл.114)")
        else:
            self.pre_notes.append(f"Вершини розщеплено одразу: {txt} (Q-23).")
        return g, s, t

    def find_path(self, R, k, p, tr):
        path, dist, prev, queue = R.bfs(p.get("vertex_order") or "name")
        self._bfs = (dist, prev, queue)
        if path is None:
            return None, ""
        G = self._draw_bfs(R, p, tr, dist, prev, f"Iteration {k}: BFS")
        on = set(zip(path, path[1:]))
        for a in on:
            G.edge(arc(*a)).state("augmenting")
        G.vertex(R.t).state("current")
        tr.layout(("column", [("row", ["It", "Q"]), ("row", ["vars", "P"])]))
        tr.explain(f"BFS з {R.name(R.s)} у G_f (пошук у ширину з попередниками): шари " + self._layers(R, dist) + ".",
                   "formula")
        back, x = [], R.t
        while x != R.s and x in prev:
            back.append(f"prev({R.name(x)}) = {R.name(prev[x])}")
            x = prev[x]
        tr.explain(f"{R.name(R.t)} досягнуто на шарі {dist[R.t]} ⇒ найкоротший шлях має {dist[R.t]} дуг; за попередниками: "
                   + ", ".join(b for b in back if b) + f" ⇒ P = {R.path_text(path)}.", "check", indent=1)
        tr.commit(f"BFS з {R.name(R.s)} у G_f: шари " + self._layers(R, dist)
                  + f". {R.name(R.t)} досягнуто на шарі {dist[R.t]}; за попередниками P = {R.path_text(path)}.",
                  title=f"Ітерація {k}: BFS", level="detail", lecture=LECTURE)
        tr.record_choice("augmenting_path", [], path, "rule")
        return path, "Найкоротший за кількістю дуг (BFS):"

    def _draw_bfs(self, R, p, tr, dist, prev, title):
        G = residual_panel(tr, "It", title, R, bool(p.get("dash_reverse")))
        for v, d in dist.items():
            G.vertex(v).state("reached").badge(d)
        for v, u in prev.items():
            G.edge(arc(u, v)).state("tree")
        Q = tr.list("Q", title="Черга BFS (вершина: шар)", kind="sequence")
        Q.set_items([{"text": f"{R.name(v)}: {dist[v]}", "ref": {"panel": "It", "vertex": v}}
                     for v in sorted(dist, key=lambda x: (dist[x], list(dist).index(x)))])
        return G

    @staticmethod
    def _layers(R, dist):
        by = {}
        for v, d in dist.items():
            by.setdefault(d, []).append(R.name(v))
        return "; ".join(f"{d}: {{{','.join(vs)}}}" for d, vs in sorted(by.items()))

    def draw_no_path(self, R, k, p, tr):
        dist, prev, _ = self._bfs
        self._draw_bfs(R, p, tr, dist, prev, f"Iteration {k}. Residual network is not connected")
        tr.layout(("column", [("row", ["It", "Q"]), ("row", ["vars", "P"])]))
        tr.explain(f"BFS з {R.name(R.s)}: шари " + self._layers(R, dist) + f". {R.name(R.t)} у жодному шарі немає — "
                   "s і t у залишковій мережі не зв'язні.", "check", indent=1)
        tr.commit(f"BFS з {R.name(R.s)}: шари " + self._layers(R, dist) + f". {R.name(R.t)} недосяжна — "
                  f"s і t у залишковій мережі не зв'язні, кінець.",
                  title=f"Ітерація {k}: s-t-шляху немає", lecture=LECTURE)

    def explain_intro(self):
        return ("Едмондс–Карп [лк11-12 с.10]: метод Форда–Фалкерсона, у якому в п.2 береться не будь-який, а "
                "найкоротший за кількістю дуг s-t-шлях у G_f — його знаходить BFS з запам'ятовуванням попередників. "
                "Далі: c_min = мінімальна c_f на P; c_f(u,v) −= c_min, c_f(v,u) += c_min; наприкінці "
                "f(u,v) = max{0; c(u,v) − c_f(u,v)}.")

    def final(self, R, flows, total, tr):
        network_panel(tr, "F", "Network flow", R, label="f", flows=flows, zero="capacity")
        V = tr.vars("vars")
        V.items = [i for i in V.items if i["name"] != "c_min"]
        V.set(потік=total)
        tr.layout(("column", [("row", ["F"]), ("row", ["vars", "P"])]))
        tr.commit(self.flow_caption(R, flows, total) + " Дуги без потоку — блакитні, з підписом c (сл.92).",
                  title="Network flow", lecture=LECTURE)

