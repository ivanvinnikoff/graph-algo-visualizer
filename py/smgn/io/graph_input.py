"""GraphInput — результат адаптера, і перетворення GraphInput -> Graph (ARCHITECTURE §2.2)."""
from dataclasses import dataclass, field, asdict
from ..model.graph import Graph

INF = "inf"


@dataclass
class GraphInput:
    vertices: list
    edges: list                       # [(u, v, value)], value: int | float | "inf"
    directed_hint: object = None      # True / False / None
    source_hint: object = None
    sink_hint: object = None
    variant: object = None
    origin: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)

    def to_json(self):
        d = asdict(self)
        d["edges"] = [list(e) for e in self.edges]
        return d

    @staticmethod
    def from_json(d):
        d = dict(d)
        d["edges"] = [tuple(e) for e in d["edges"]]
        return GraphInput(**d)


def to_graph(gi, directed=None, role="w"):
    """GraphInput -> Graph. directed=None бере підказку адаптера (None -> неорієнтований).

    Для неорієнтованого графа з несиметричного вводу береться перше входження пари
    і додається попередження.
    """
    if directed is None:
        directed = bool(gi.directed_hint)
    g = Graph(directed, meta={"origin": gi.origin, "source_hint": gi.source_hint,
                              "sink_hint": gi.sink_hint, "variant": gi.variant})
    for v in gi.vertices:
        g.add_vertex(v)
    warnings = list(gi.warnings)
    for u, v, val in gi.edges:
        if u == v:
            warnings.append(f"петлю {u}–{v} пропущено")
            continue
        if not directed:
            ex = g.edge_between(u, v)
            if ex is not None:
                if ex.attrs[role] != val:
                    warnings.append(f"{u}–{v}: різні значення {ex.attrs[role]} і {val}; беру {ex.attrs[role]}")
                continue
        g.add_edge(u, v, **{role: val})
    g.meta["warnings"] = warnings
    return g
