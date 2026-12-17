"""Спільне для потокових алгоритмів лаби 5 (лк11-12 с.3–11): залишкова мережа, пошук шляху, кадри.

Залишкова мережа [Л с.5]: на кожну впорядковану пару (u, v) — одна дуга «u>v» з c_f; дуга є в G_f,
якщо c_f > 0. c_f(u,v) = c(u,v) − f(u,v) + f(v,u), тож для зустрічних дуг мережі (a⇄c у G-Flow)
потоки скорочуються самі. Фінальні потоки: f(u,v) = max{0, c(u,v) − c_f(u,v)} [Л с.5].
Дуги, що входять у s або виходять з t, ігноруються [Л с.82].

Кадр ітерації — як на сл.87 / сл.92: ліворуч «Iteration k. c_min=…» (G_f до кроку, шлях червоний,
дуга c_min товста), праворуч «Residual network» (після кроку, змінені дуги чорні).
"""
import re
from ..base import Param, Problem
from ...model.ids import natural_key
from ..stwidest.common import st_params, resolve_st
from ..widest.common import num, fmt

PANELS = ("It", "Gf")


def flow_params(dash_default):
    return st_params("Джерело s", "Стік t") + [
        Param("vertex_order", "enum", "Порядок сусідів під час пошуку шляху", default="name",
              options=[{"value": "name", "label": "за іменем (a < b, 2 < 10)"},
                       {"value": "input", "label": "за порядком вершин у вводі"}]),
        Param("dash_reverse", "bool", "Штучні зворотні дуги G_f — пунктиром", default=dash_default,
              help="Так на сл.92 (Едмондс–Карп); на сл.87 (Форд–Фалкерсон) — суцільні."),
    ]


def arc(u, v):
    return f"{u}>{v}"


class Residual:
    """Транспортна мережа + залишкова мережа G_f (cap, cf за впорядкованими парами)."""

    def __init__(self, graph, s, t):
        self.g, self.s, self.t = graph, s, t
        self.order = graph.order()
        self.cap, self.cf, self.orig = {}, {}, []      # orig — дуги мережі в порядку вводу
        self.warnings = []
        ignored = []
        for e in graph.edges.values():
            pairs = [(e.u, e.v)] if graph.directed else [(e.u, e.v), (e.v, e.u)]
            c = e.attrs.get("w")
            if c == "inf" or c is None:
                raise Problem(f"Дуга {self.name(e.u)}→{self.name(e.v)}: пропускна спроможність має бути числом")
            c = num(c)
            if c < 0:
                raise Problem(f"Дуга {self.name(e.u)}→{self.name(e.v)}: від'ємна пропускна спроможність {fmt(c)}")
            for u, v in pairs:
                if v == s or u == t:
                    ignored.append(f"{self.name(u)}→{self.name(v)}")
                    continue
                if (u, v) in self.cap:
                    self.warnings.append(f"паралельні дуги {self.name(u)}→{self.name(v)}: ємності додано")
                    self.cap[(u, v)] += c
                else:
                    self.cap[(u, v)] = c
                    self.orig.append((u, v))
        if not graph.directed:
            self.warnings.append("неорієнтовані ребра розщеплено на пари зустрічних дуг (лк11-12 с.33)")
        if ignored:
            self.warnings.append("дуги в s або з t ігноруються (лк11-12 с.82): " + ", ".join(ignored))
        self.cf = {p: c for p, c in self.cap.items() if c > 0}
        self.drawn = [p for p in self.orig if p in self.cf]   # порядок малювання дуг G_f

    # --- імена ---
    def name(self, v):
        return self.g.vertices[v].label

    def path_text(self, path, sep=","):
        return sep.join(self.name(v) for v in path)

    def sort_key(self, mode):
        if mode == "input":
            return self.order.index
        def key(v):
            x = self.g.vertices[v]
            base = x.attrs.get("split_of")
            return (natural_key(base), 0 if v.endswith(":in") else 1) if base else (natural_key(v), -1)
        return key

    # --- G_f ---
    def is_artificial(self, p):
        return self.cap.get(p, 0) == 0

    def neighbors(self, u, mode):
        return sorted((v for (a, v), c in self.cf.items() if a == u and c > 0), key=self.sort_key(mode))

    def augment(self, path, cmin):
        """c_f(u,v) −= c_min, c_f(v,u) += c_min [Л с.5]. Повертає (змінені, зниклі, нові) дуги."""
        changed, removed, added = [], [], []
        for u, v in zip(path, path[1:]):
            self.cf[(u, v)] -= cmin
            changed.append((u, v))
            if self.cf[(u, v)] == 0:
                del self.cf[(u, v)]
                removed.append((u, v))
            if (v, u) not in self.cf:
                self.cf[(v, u)] = 0
                added.append((v, u))
                if (v, u) not in self.drawn:
                    self.drawn.append((v, u))
            self.cf[(v, u)] += cmin
            changed.append((v, u))
        return changed, removed, added

    def flows(self):
        """f(u,v) = max{0, c(u,v) − c_f(u,v)} для дуг мережі [Л с.5]."""
        return {p: max(0, self.cap[p] - self.cf.get(p, 0)) for p in self.orig}

    def value(self, flows):
        return sum(f for (u, v), f in flows.items() if u == self.s) - \
            sum(f for (u, v), f in flows.items() if v == self.s)

    # --- пошук шляху ---
    def dfs(self, mode):
        """DFS з s за порядком сусідів; перший знайдений s-t-шлях (Q-22). Повертає (шлях | None, відвідані)."""
        seen, prev = {self.s}, {}
        stack = [(self.s, iter(self.neighbors(self.s, mode)))]
        while stack:
            u, it = stack[-1]
            nxt = next((v for v in it if v not in seen), None)
            if nxt is None:
                stack.pop()
                continue
            seen.add(nxt)
            prev[nxt] = u
            if nxt == self.t:
                return self._path(prev), seen, prev
            stack.append((nxt, iter(self.neighbors(nxt, mode))))
        return None, seen, prev

    def bfs(self, mode):
        """BFS з попередниками (як перевірка s-t-зв'язності, лк11-12 с.10). Повертає (шлях | None, dist, prev, черга)."""
        dist, prev, queue = {self.s: 0}, {}, [self.s]
        i = 0
        while i < len(queue):
            u = queue[i]
            i += 1
            for v in self.neighbors(u, mode):
                if v not in dist:
                    dist[v], prev[v] = dist[u] + 1, u
                    queue.append(v)
                    if v == self.t:
                        return self._path(prev), dist, prev, queue
        return None, dist, prev, queue

    def _path(self, prev):
        p = [self.t]
        while p[-1] != self.s:
            p.append(prev[p[-1]])
        return p[::-1]

    def check_path(self, path, k):
        if not path or path[0] != self.s or path[-1] != self.t:
            raise Problem(f"Ітерація {k}: шлях сценарію {self.path_text(path or [])} має йти з "
                          f"{self.name(self.s)} у {self.name(self.t)}")
        if len(set(path)) != len(path):
            raise Problem(f"Ітерація {k}: шлях сценарію {self.path_text(path)} проходить вершину двічі")
        for u, v in zip(path, path[1:]):
            if self.cf.get((u, v), 0) <= 0:
                raise Problem(f"Ітерація {k}: у G_f немає дуги {self.name(u)}→{self.name(v)} "
                              f"(шлях сценарію {self.path_text(path)})")


def parse_paths(text, graph):
    """Сценарій шляхів (Q-22): шляхи через «;» або новий рядок, вершини через пробіл, кому, «-» чи «→»."""
    if not text:
        return []
    by_label = {v.label: v.id for v in graph.vertices.values()}
    out = []
    for chunk in re.split(r"[;\n]+", str(text)):
        toks = [x for x in re.split(r"[\s,→>\-–]+", chunk.strip()) if x]
        if not toks:
            continue
        path = []
        for x in toks:
            vid = x if x in graph.vertices else by_label.get(x)
            if vid is None:
                raise Problem(f"Сценарій шляхів: вершини {x} немає в графі")
            path.append(vid)
        out.append(path)
    return out


# --- малювання ---

def terminals(G, R):
    G.vertex(R.s).state("source", "terminal")
    G.vertex(R.t).state("sink", "terminal")


def network_panel(tr, pid, title, R, label="c", flows=None, zero="hide"):
    """Мережа G: label c — ємності; f — потоки (дуги з f>0 — стан flow; zero: hide / capacity)."""
    G = tr.graph(pid, title=title, directed=True, layout="main")
    for v in R.g.vertices.values():
        ref = G.add_vertex(v.id)
        if v.label != v.id:
            ref.label(v.label)
    terminals(G, R)
    for (u, v) in R.orig:
        c = R.cap[(u, v)]
        if label == "c":
            G.add_edge(arc(u, v), u, v).label(fmt(c)).attr(c=c)
        elif label == "cf":
            cf = R.cf.get((u, v), 0)
            if cf > 0:
                G.add_edge(arc(u, v), u, v).label(fmt(cf)).attr(cf=cf)
        else:
            f = flows[(u, v)]
            if f > 0:
                G.add_edge(arc(u, v), u, v).label(fmt(f)).attr(f=f, c=c).state("flow")
            elif zero == "capacity":
                G.add_edge(arc(u, v), u, v).label(fmt(c)).attr(f=0, c=c)
    return G


def residual_panel(tr, pid, title, R, dash, path=(), cmin=None, changed=(), removed=(), added=()):
    """G_f: дуги з c_f>0 (+ привиди зниклих). Шлях — augmenting, дуги c_min — bottleneck, змінені — examined."""
    G = tr.graph(pid, title=title, directed=True, layout="main")
    for v in R.g.vertices.values():
        ref = G.add_vertex(v.id)
        if v.label != v.id:
            ref.label(v.label)
    terminals(G, R)
    on_path = set(zip(path, path[1:]))
    for p in R.drawn:
        cf = R.cf.get(p, 0)
        if cf <= 0 and p not in removed:
            continue
        e = G.add_edge(arc(*p), *p).attr(cf=cf)
        e.label(fmt(cf), changed=p in on_path)
        if dash and R.is_artificial(p):
            e.state("reverse")
        if p in on_path:
            e.state("augmenting")
            if cmin is not None and cf == cmin:
                e.state("bottleneck")
        if p in changed:
            e.state("examined")
        if p in removed:
            e.state("saturated", "removed")
    return G


def path_items(R, paths, cmins, panel="It"):
    items = []
    for i, (p, c) in enumerate(zip(paths, cmins)):
        it = {"text": f"{i + 1}: {R.path_text(p)}; c_min = {fmt(c)}",
              "ref": {"panel": panel, "path": list(p)}}
        if i == len(paths) - 1:
            it["state"] = ["current"]
        items.append(it)
    return items


__all__ = ["PANELS", "flow_params", "arc", "Residual", "parse_paths", "terminals", "network_panel",
           "residual_panel", "path_items", "resolve_st", "num", "fmt", "Problem", "Param"]


# --- пояснення кроків (explain, ARCHITECTURE §4.6) ---
def cf_snapshot(R, path):
    """Залишкові ємності дуг шляху і зворотних до них — до augment."""
    snap = {}
    for u, v in zip(path, path[1:]):
        snap[(u, v)] = R.cf.get((u, v), 0)
        snap[(v, u)] = R.cf.get((v, u), 0)
    return snap


def explain_augment(tr, R, path, cmin, before, added, indent=2, extra_removed=None):
    """Рядки «c_f(u,v) = 16 − 4 = 12», «c_f(v,u) = 0 + 4 = 4 — створюємо» для шляху після augment."""
    for u, v in zip(path, path[1:]):
        nu, nv = R.name(u), R.name(v)
        new = R.cf.get((u, v), 0)
        tail = []
        if new == 0:
            tail = [" — насичена, вилучаємо з " + (extra_removed or "G_f")]
        tr.explain([f"c_f({nu},{nv}) = {fmt(before[(u, v)])} − {fmt(cmin)} = ", (fmt(new), True)] + tail,
                   "formula", indent)
        back = R.cf.get((v, u), 0)
        tr.explain([f"c_f({nv},{nu}) = {fmt(before[(v, u)])} + {fmt(cmin)} = ", (fmt(back), True)]
                   + ([" — зворотної дуги не було, створюємо"] if (v, u) in added else []), "formula", indent)


def explain_flows(tr, R, flows, total, step="п.5"):
    """f(u,v) = max{0; c(u,v) − c_f(u,v)} для кожної дуги мережі і величина потоку."""
    tr.explain(f"{step}: f(u,v) = max{{0; c(u,v) − c_f(u,v)}}:", "heading")
    for (u, v), f in flows.items():
        tr.explain([f"f({R.name(u)},{R.name(v)}) = max{{0; {fmt(R.cap[(u, v)])} − {fmt(R.cf.get((u, v), 0))}}} = ",
                    (fmt(f), f > 0)], "formula", 1)
    out = [f for (u, v), f in flows.items() if u == R.s and f > 0]
    tr.explain([f"Максимальний потік |f| = Σ f({R.name(R.s)},v) = "
                + (" + ".join(fmt(f) for f in out) if out else "0") + " = ", (fmt(total), True)], "result")
