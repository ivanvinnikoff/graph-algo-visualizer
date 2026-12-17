"""Спільне для A6/A7: шлях як послідовність вершин і дуг, підписи шляхів, дуги вершини."""
from ..shortest.common import INF, num, fmt  # noqa: F401
from ..base import Problem


class Path:
    """Шлях s→…→u: вершини, id ребер, довжина, порядковий номер вставки (для FIFO-ties)."""
    __slots__ = ("verts", "edges", "length", "seq")

    def __init__(self, verts, edges, length, seq=0):
        self.verts, self.edges, self.length, self.seq = tuple(verts), tuple(edges), length, seq

    @property
    def end(self):
        return self.verts[-1]

    def extend(self, v, eid, w, seq):
        return Path(self.verts + (v,), self.edges + (eid,), self.length + w, seq)

    def has_loop(self):
        return len(set(self.verts)) != len(self.verts)

    def __repr__(self):
        return f"Path({'-'.join(self.verts)}, {self.length})"


def path_name(graph, verts, sep=None):
    """«abcd» для однолітерних імен (як на сл.50–54), інакше «1-3-5»; sep задає роздільник явно."""
    labs = [graph.vertices[v].label for v in verts]
    if sep is None:
        sep = "" if all(len(x) == 1 for x in labs) else "-"
    return sep.join(labs)


def out_arcs(graph, u):
    """Дуги u→v у порядку вводу: (id ребра, v, w). Ребра з вагою ∞ пропускаються."""
    res = []
    for e in graph.out(u):
        if graph.directed and e.u != u:
            continue
        w = num(e.attrs.get("w"))
        if w == INF:
            continue
        res.append((e.id, e.other(u), w))
    return res


def check_nonneg(graph, what):
    bad = [e for e in graph.edges.values()
           if isinstance(e.attrs.get("w"), (int, float)) and e.attrs["w"] < 0]
    if bad:
        e = bad[0]
        raise Problem(f"від'ємна вага {e.u}–{e.v} = {e.attrs['w']}: {what} потребує невід'ємних ваг")


def check_k(k):
    try:
        k = int(k)
    except (TypeError, ValueError):
        raise Problem("k має бути цілим числом ≥ 1")
    if k < 1:
        raise Problem("k має бути цілим числом ≥ 1")
    if k > 50:
        raise Problem("k ≤ 50 (обмеження візуалізації)")
    return k
