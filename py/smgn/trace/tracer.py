"""Tracer (Builder): робоча сцена панелей -> незмінні знімки (Memento). ARCHITECTURE §4.1.

Алгоритм змінює лише те, що змінилося; commit() фіксує повний знімок і
скидає перехідні стани (states.TRANSIENT), привиди (remove(ghost=True)) і події.
"""
import copy
from contextlib import contextmanager
from . import states as S
from .trace import Trace

SLOT = "@sub"          # місце для панелей підзапуску в композиції батька


def _rich(text, changed=False, state=None):
    if isinstance(text, (list, tuple)):       # уже розмічений текст: [(текст, змінено?) | рядок, …]
        segs = []
        for x in text:
            t, ch = (x, False) if isinstance(x, str) else x
            segs.append({"text": str(t), "state": ["changed"] if ch else []})
        return segs
    st = list(state or []) + (["changed"] if changed else [])
    return [{"text": str(text), "state": st}] if st else str(text)


def _val(x):
    if x == float("inf") or x == "inf":
        return "inf"
    return x


class _Elem:
    kind = "vertex"

    def __init__(self, panel, eid):
        self.p, self.id = panel, eid
        self.states, self.attrs = [], {}
        self.label_text, self.label_changed = None, False
        self.badge_text, self.badge_changed = None, False
        self.ghost = False
        self.tip = None
        self.member_ids = None

    def state(self, *s):
        for x in S.check(self.kind, s):
            if x not in self.states:
                self.states.append(x)
        return self

    def clear(self, *s):
        self.states = [x for x in self.states if s and x not in s]
        return self

    def set(self, *s):
        self.states = S.check(self.kind, s)
        return self

    def attr(self, **kw):
        self.attrs.update({k: _val(v) for k, v in kw.items()})
        return self

    def label(self, text, changed=False):
        self.label_text, self.label_changed = text, changed
        return self

    def members(self, ids):
        """Склад злитої вершини або ребра-нащадка (ARCHITECTURE §2.1, злиття KP)."""
        self.member_ids = [str(x) for x in ids]
        return self

    def remove(self, ghost=True):
        if ghost:
            self.ghost = True
            self.state("removed")
        else:
            self.p._drop(self)
        return self

    def _after_commit(self):
        tr = S.TRANSIENT[self.kind]
        self.states = [x for x in self.states if x not in tr]
        self.badge_changed = self.label_changed = False


class VertexRef(_Elem):
    kind = "vertex"

    def badge(self, text, changed=False):
        self.badge_text, self.badge_changed = text, changed
        return self

    def to_json(self):
        d = {}
        if self.label_text is not None:
            d["label"] = _rich(self.label_text, self.label_changed)
        if self.badge_text is not None:
            d["badge"] = _rich(self.badge_text, self.badge_changed)
        if self.states:
            d["state"] = list(self.states)
        if self.attrs:
            d["attrs"] = dict(self.attrs)
        if self.member_ids:
            d["members"] = list(self.member_ids)
        if self.tip:
            d["tip"] = self.tip
        return d


class EdgeRef(_Elem):
    kind = "edge"

    def __init__(self, panel, eid, u, v):
        super().__init__(panel, eid)
        self.u, self.v = u, v

    def to_json(self):
        d = {"u": self.u, "v": self.v}
        if self.label_text is not None:
            d["label"] = _rich(self.label_text, self.label_changed)
        if self.states:
            d["state"] = list(self.states)
        if self.attrs:
            d["attrs"] = dict(self.attrs)
        if self.member_ids:
            d["members"] = list(self.member_ids)
        if self.tip:
            d["tip"] = self.tip
        return d


class GraphPanel:
    def __init__(self, pid, title, directed, layout):
        self.id, self.title, self.directed, self.layout = pid, title, directed, layout
        self.vertices, self.edges = {}, {}

    def load(self, g, edge_label=None, vertex_label=None):
        for v in g.vertices.values():
            ref = self.add_vertex(v.id)
            if v.label != v.id:
                ref.label(v.label)
            if vertex_label:
                ref.label(vertex_label(v))
        for e in g.edges.values():
            ref = self.add_edge(e.id, e.u, e.v)
            if edge_label:
                ref.label(edge_label(e))
        return self

    def add_vertex(self, vid):
        self.vertices[vid] = VertexRef(self, vid)
        return self.vertices[vid]

    def add_edge(self, eid, u, v):
        self.edges[eid] = EdgeRef(self, eid, u, v)
        return self.edges[eid]

    def vertex(self, vid):
        return self.vertices[vid]

    def edge(self, eid):
        return self.edges[eid]

    def _drop(self, el):
        (self.vertices if el.kind == "vertex" else self.edges).pop(el.id, None)

    def to_json(self):
        d = {"type": "graph", "id": self.id, "directed": self.directed, "layout": self.layout,
             "vertices": {k: v.to_json() for k, v in self.vertices.items()},
             "edges": {k: e.to_json() for k, e in self.edges.items()}}
        if self.title:
            d["title"] = self.title
        return d

    def after_commit(self):
        for coll in (self.vertices, self.edges):
            for k in [k for k, el in coll.items() if el.ghost]:
                del coll[k]
            for el in coll.values():
                el._after_commit()


class ListPanel:
    def __init__(self, pid, title, kind):
        self.id, self.title, self.kind = pid, title, kind
        self.items = []

    def set_items(self, items):
        """items: [{"text", "key"?, "state"?, "ref"?}]"""
        self.items = []
        for it in items:
            it = dict(it)
            if "state" in it:
                it["state"] = S.check("item", it["state"])
                if not it["state"]:
                    del it["state"]
            if "key" in it:
                it["key"] = _val(it["key"])
            self.items.append(it)
        return self

    def to_json(self):
        d = {"type": "list", "id": self.id, "kind": self.kind, "items": copy.deepcopy(self.items)}
        if self.title:
            d["title"] = self.title
        return d

    def after_commit(self):
        tr = S.TRANSIENT["item"]
        for it in self.items:
            if "state" in it:
                it["state"] = [x for x in it["state"] if x not in tr]
                if not it["state"]:
                    del it["state"]
        self.items = [it for it in self.items if "removed" not in it.get("state", [])]


class TablePanel:
    def __init__(self, pid, title, columns, orientation=None):
        self.id, self.title, self.columns, self.orientation = pid, title, list(columns), orientation
        self.rows = []

    def set_rows(self, rows):
        self.rows = [[self._cell(c) for c in r] for r in rows]
        return self

    def set_cell(self, r, c, value, *states):
        self.rows[r][c] = self._cell({"v": value, "state": list(states)} if states else value)
        return self

    @staticmethod
    def _cell(c):
        if isinstance(c, dict):
            c = dict(c)
            c["v"] = _val(c["v"])
            if c.get("state"):
                c["state"] = S.check("cell", c["state"])
            else:
                c.pop("state", None)
                if set(c) == {"v"}:
                    return c["v"]
            return c
        return _val(c)

    def to_json(self):
        d = {"type": "table", "id": self.id, "columns": list(self.columns), "rows": copy.deepcopy(self.rows)}
        if self.title:
            d["title"] = self.title
        if self.orientation:
            d["orientation"] = self.orientation
        return d

    def after_commit(self):
        tr = S.TRANSIENT["cell"]
        for r in (self.cells if isinstance(self, MatrixPanel) else self.rows):
            for i, c in enumerate(r):
                if isinstance(c, dict):
                    st = [x for x in c.get("state", []) if x not in tr]
                    c2 = {k: v for k, v in c.items() if k != "state"}
                    if st:
                        c2["state"] = st
                    r[i] = c2["v"] if set(c2) == {"v"} else c2


class MatrixPanel:
    """Матриця (L⁽ᵏ⁾, D′, D, prev): підписи рядків і стовпців, клітинки зі станами (§4.4)."""

    def __init__(self, pid, title, rows, cols):
        self.id, self.title = pid, title
        self.rows, self.cols = [str(r) for r in rows], [str(c) for c in cols]
        self.cells = [[None] * len(self.cols) for _ in self.rows]

    def set_cells(self, values, changed=()):
        """values: 2D-список значень; changed: пари (i, j), позначені «changed»."""
        ch = set(changed)
        self.cells = [[TablePanel._cell({"v": v, "state": ["changed"]} if (i, j) in ch else v)
                       for j, v in enumerate(r)] for i, r in enumerate(values)]
        return self

    def set_cell(self, i, j, value, *states):
        self.cells[i][j] = TablePanel._cell({"v": value, "state": list(states)} if states else value)
        return self

    def mark(self, i, j, *states):
        """Додає стани клітинці, не змінюючи значення."""
        c = self.cells[i][j]
        v, st = (c["v"], list(c.get("state", []))) if isinstance(c, dict) else (c, [])
        for x in states:
            if x not in st:
                st.append(x)
        self.cells[i][j] = TablePanel._cell({"v": v, "state": st})
        return self

    def to_json(self):
        d = {"type": "matrix", "id": self.id, "rows": list(self.rows), "cols": list(self.cols),
             "cells": copy.deepcopy(self.cells)}
        if self.title:
            d["title"] = self.title
        return d

    def after_commit(self):
        TablePanel.after_commit(self)


class VarsPanel:
    def __init__(self, pid, title):
        self.id, self.title, self.items = pid, title, []

    def set(self, **kw):
        names = [i["name"] for i in self.items]
        for k, v in kw.items():
            item = {"name": k, "value": _val(v)}
            if k in names:
                self.items[names.index(k)] = item
            else:
                self.items.append(item)
        return self

    def to_json(self):
        d = {"type": "vars", "id": self.id, "items": copy.deepcopy(self.items)}
        if self.title:
            d["title"] = self.title
        return d

    def after_commit(self):
        pass


class Tracer:
    def __init__(self, max_steps=20000):
        self.panels = {}
        self.composition = None
        self.steps, self.choices, self.groups, self.warnings = [], [], [], []
        self.max_steps = max_steps
        self._group_stack = []
        self._events = []
        self._subs = []
        self._explain = []            # рядки explain поточного кроку (tr.explain)
        self._explain_acc = []        # рядки дрібних кроків від останнього кадру frame

    # --- пояснення кроку (explain, §4.6) ---
    EXPLAIN_KINDS = ("text", "formula", "check", "result", "heading")
    EXPLAIN_CARRY_MAX = 80            # скільки рядків дрібних кроків переносити в кадр

    def explain(self, text, kind="text", indent=0):
        """Додає рядок пояснення до наступного commit().

        text — рядок або розмічений текст [(частина, змінено?) | рядок, …] (як у label/badge).
        kind: text | formula | check | result | heading; indent — відступ 0…4.
        Рядки дрібного кроку (level=detail) потрапляють і в його explain, і в explain
        найближчого кадру frame — кадр пояснює все, що сталося від попереднього кадру.
        """
        if kind not in self.EXPLAIN_KINDS:
            raise ValueError(f"невідомий вид рядка explain: {kind}")
        line = {"text": _rich(text)}
        if kind != "text":
            line["kind"] = kind
        if indent:
            line["indent"] = max(0, min(4, int(indent)))
        self._explain.append(line)
        return self

    # --- будівники панелей ---
    def graph(self, pid, title=None, directed=False, layout="main", from_graph=None,
              edge_label=None, vertex_label=None):
        p = GraphPanel(pid, title, directed, layout)
        if from_graph is not None:
            p.load(from_graph, edge_label, vertex_label)
        self.panels[pid] = p
        return p

    def list(self, pid, title=None, kind="set"):
        self.panels[pid] = ListPanel(pid, title, kind)
        return self.panels[pid]

    def table(self, pid, title=None, columns=(), orientation=None):
        self.panels[pid] = TablePanel(pid, title, columns, orientation)
        return self.panels[pid]

    def matrix(self, pid, title=None, rows=(), cols=()):
        self.panels[pid] = MatrixPanel(pid, title, rows, cols)
        return self.panels[pid]

    def vars(self, pid="vars", title=None):
        if pid not in self.panels:
            self.panels[pid] = VarsPanel(pid, title)
        return self.panels[pid]

    def layout(self, spec):
        """spec: id панелі або ("row"|"column"|"tabs", [spec…])."""
        self.composition = spec

    def event(self, op, panel, **kw):
        self._events.append({"op": op, "panel": panel, **kw})

    @contextmanager
    def group(self, gid, title, collapsed=False):
        parent = self._group_stack[-1] if self._group_stack else None
        self.groups.append({"id": gid, "title": title, "parent": parent, "collapsed": collapsed})
        self._group_stack.append(gid)
        try:
            yield
        finally:
            self._group_stack.pop()

    def record_choice(self, point, options, picked, by):
        self.choices.append({"point": point, "step": len(self.steps), "options": list(options),
                             "picked": picked, "by": by})

    # --- знімок ---
    def _compose(self, spec):
        if spec == SLOT:
            if not self._subs or not self._subs[-1].own:
                return None
            sub = self._subs[-1]
            return self._compose(("column", [x for x in sub.own if x in self.panels]))
        if isinstance(spec, str):
            return self.panels[spec].to_json()
        kind, children = spec
        kids = [k for k in (self._compose(c) for c in children) if k is not None]
        return {"type": kind, "children": kids}

    @contextmanager
    def sub(self, prefix, title, share=None, group=None, collapsed=True, frame_level="detail"):
        """Підзапуск іншого алгоритму (ARCHITECTURE §3.2): панелі дитини з префіксом id,
        спільні панелі (share: {id дитини: (id батька, заголовок)}) тимчасово замінюються.
        Панелі дитини стають у слот SLOT композиції батька; на виході прибираються."""
        st = SubTracer(self, prefix, title, share or {}, frame_level)
        self._subs.append(st)
        carry = len(self._explain_acc)    # рядки підзапуску лишаються в його кроках, у кадр батька не йдуть
        try:
            if group:
                with self.group(group, title, collapsed):
                    yield st
            else:
                yield st
        finally:
            st.close()
            self._subs.pop()
            del self._explain_acc[carry:]

    def commit(self, text, title=None, level="frame", lecture=None, notes=None, explain=None):
        for x in explain or ():
            self.explain(*x) if isinstance(x, tuple) else self.explain(x)
        if len(self.steps) >= self.max_steps:
            raise RuntimeError(f"перевищено max_steps={self.max_steps}")
        spec = self.composition or ("row", list(self.panels))
        caption = {"text": text}
        if title:
            caption["title"] = title
        step = {"i": len(self.steps), "level": level,
                "group": self._group_stack[-1] if self._group_stack else None,
                "caption": caption, "panels": [self._compose(spec)]}
        if lecture:
            step["lecture"] = lecture
        if self._events:
            step["events"] = self._events
        if notes:
            step["notes"] = list(notes)
        own = self._explain
        if level == "frame":
            acc = self._explain_acc
            if len(acc) > self.EXPLAIN_CARRY_MAX:
                cut = len(acc) - self.EXPLAIN_CARRY_MAX
                acc = ([{"text": f"… ще {cut} рядків — у дрібних кроках перед цим кадром",
                         "kind": "heading"}] + acc[cut:])
            lines = acc + own
            self._explain_acc = []
        else:
            lines = own
            self._explain_acc.extend(own)
        if lines:
            step["explain"] = copy.deepcopy(lines)
        self._explain = []
        self.steps.append(step)
        self._events = []
        for p in self.panels.values():
            p.after_commit()
        return step

    def trace(self, algorithm, graph, params, result):
        return Trace(algorithm=algorithm, input=graph.to_json(), params=params, steps=self.steps,
                     choices=self.choices, groups=self.groups, result=result, warnings=self.warnings)


class SubTracer:
    """Tracer для вкладеного алгоритму: той самий інтерфейс, що й Tracer (§3.2).

    Кадри дитини стають кроками рівня frame_level (за замовчуванням detail, Q-06),
    заголовок кроку дістає префікс «title › …».
    """

    def __init__(self, parent, prefix, title, share, frame_level):
        self.parent, self.prefix, self.title = parent, prefix, title
        self.share, self.frame_level = share, frame_level
        self.own, self.saved = [], {}
        self.warnings = parent.warnings

    def _pid(self, pid):
        return self.share[pid][0] if pid in self.share else self.prefix + pid

    def _shared(self, pid, title):
        ppid, ptitle = self.share[pid]
        if ppid not in self.saved:
            self.saved[ppid] = self.parent.panels.get(ppid)
        return ppid, (ptitle or title)

    def _own(self, panel):
        if panel.id not in self.own:
            self.own.append(panel.id)
        return panel

    def graph(self, pid, title=None, **kw):
        if pid in self.share:
            ppid, t = self._shared(pid, title)
            return self.parent.graph(ppid, title=t, **kw)
        return self._own(self.parent.graph(self.prefix + pid, title, **kw))

    def list(self, pid, title=None, kind="set"):
        return self._own(self.parent.list(self._pid(pid), title, kind))

    def table(self, pid, title=None, columns=(), orientation=None):
        return self._own(self.parent.table(self._pid(pid), title, columns, orientation))

    def matrix(self, pid, title=None, rows=(), cols=()):
        return self._own(self.parent.matrix(self._pid(pid), title, rows, cols))

    def vars(self, pid="vars", title=None):
        return self._own(self.parent.vars(self._pid(pid), title))

    def layout(self, spec):
        pass                         # композицію задає батько (слот SLOT)

    def event(self, op, panel, **kw):
        self.parent.event(op, self._pid(panel), **kw)

    def group(self, gid, title, collapsed=False):
        return self.parent.group(self.prefix + gid, title, collapsed)

    def record_choice(self, point, options, picked, by):
        self.parent.record_choice(self.prefix + point, options, picked, by)

    def explain(self, text, kind="text", indent=0):
        return self.parent.explain(text, kind, indent)

    def commit(self, text, title=None, level="frame", lecture=None, notes=None, explain=None):
        lvl = self.frame_level if level == "frame" else level
        t = f"{self.title} › {title}" if title else self.title
        return self.parent.commit(text, title=t, level=lvl, lecture=lecture, notes=notes,
                                  explain=explain)

    def close(self):
        for pid in self.own:
            self.parent.panels.pop(pid, None)
        for ppid, panel in self.saved.items():
            if panel is None:
                self.parent.panels.pop(ppid, None)
            else:
                self.parent.panels[ppid] = panel
        self.own = []
