"""Graph, Vertex, Edge (ARCHITECTURE §2.1). Без сторонніх бібліотек."""
from .ids import edge_id


class Vertex:
    __slots__ = ("id", "label", "attrs")

    def __init__(self, vid, label=None, **attrs):
        self.id = str(vid)
        self.label = str(label) if label is not None else self.id
        self.attrs = dict(attrs)

    def __repr__(self):
        return f"Vertex({self.id!r})"


class Edge:
    __slots__ = ("id", "u", "v", "attrs")

    def __init__(self, eid, u, v, **attrs):
        self.id, self.u, self.v = eid, str(u), str(v)
        self.attrs = dict(attrs)

    def other(self, x):
        return self.v if x == self.u else self.u

    def __repr__(self):
        return f"Edge({self.id!r}, {self.attrs})"


class Graph:
    def __init__(self, directed=False, meta=None):
        self.directed = bool(directed)
        self.vertices = {}          # порядок вставки = порядок вершин за замовчуванням
        self.edges = {}
        self.meta = dict(meta or {})
        self._out, self._in = {}, {}

    # --- вершини ---
    def add_vertex(self, vid, label=None, **attrs):
        vid = str(vid)
        if vid in self.vertices:
            raise ValueError(f"вершина {vid} уже є")
        self.vertices[vid] = Vertex(vid, label, **attrs)
        self._out[vid], self._in[vid] = [], []
        return self.vertices[vid]

    def remove_vertex(self, vid):
        for eid in list(self._out[vid]) + list(self._in[vid]):
            if eid in self.edges:
                self.remove_edge(eid)
        del self.vertices[vid], self._out[vid], self._in[vid]

    def order(self):
        return list(self.vertices)

    # --- ребра ---
    def add_edge(self, u, v, eid=None, **attrs):
        u, v = str(u), str(v)
        for x in (u, v):
            if x not in self.vertices:
                self.add_vertex(x)
        base = eid or edge_id(u, v, self.directed, self.order())
        eid, k = base, 1
        while eid in self.edges:
            k += 1
            eid = f"{base}#{k}"
        e = Edge(eid, u, v, **attrs)
        self.edges[eid] = e
        self._out[u].append(eid)
        self._in[v].append(eid)
        if not self.directed and u != v:
            self._out[v].append(eid)
            self._in[u].append(eid)
        return e

    def remove_edge(self, eid):
        e = self.edges.pop(eid)
        for lst in (self._out[e.u], self._in[e.v], self._out[e.v], self._in[e.u]):
            if eid in lst:
                lst.remove(eid)

    def out(self, u):
        """Дуги, що виходять з u (для неорієнтованого — усі інцидентні)."""
        return [self.edges[i] for i in self._out[u]]

    def inn(self, u):
        return [self.edges[i] for i in self._in[u]]

    def incident(self, u):
        seen, res = set(), []
        for i in self._out[u] + self._in[u]:
            if i not in seen:
                seen.add(i)
                res.append(self.edges[i])
        return res

    def edge_between(self, u, v):
        for e in self.out(u):
            if e.other(u) == v and (not self.directed or e.u == u):
                return e
        return None

    def copy(self):
        g = Graph(self.directed, self.meta)
        for v in self.vertices.values():
            g.add_vertex(v.id, v.label, **v.attrs)
        for e in self.edges.values():
            g.add_edge(e.u, e.v, eid=e.id, **e.attrs)
        return g

    # --- JSON ---
    def to_json(self):
        return {"directed": self.directed, "vertices": list(self.vertices),
                "edges": [{"id": e.id, "u": e.u, "v": e.v, "attrs": e.attrs} for e in self.edges.values()],
                "meta": self.meta}
