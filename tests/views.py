"""Проєкції траси для порівняння з еталоном (ARCHITECTURE §7.1)."""


def find_panel(panels, pid):
    for p in panels:
        if p.get("id") == pid:
            return p
        if "children" in p:
            r = find_panel(p["children"], pid)
            if r:
                return r
    return None


def cell_value(c):
    return c["v"] if isinstance(c, dict) else c


def dijkstra_view(trace):
    """[(вилучено, {мітки}, множина черги), …] по кадрах (level=frame)."""
    out = []
    for s in trace.frames():
        G = find_panel(s["panels"], "G")
        T = find_panel(s["panels"], "T")
        Q = find_panel(s["panels"], "Q")
        cur = [v for v, d in G["vertices"].items() if "current" in d.get("state", [])]
        names = T["columns"][1:]
        labels = dict(zip(names, (cell_value(c) for c in T["rows"][0][1:])))
        queue = {it["text"] for it in Q["items"]}
        out.append((cur[0] if cur else None, labels, queue))
    return out


def final_vertices(trace):
    res = []
    for s in trace.frames():
        G = find_panel(s["panels"], "G")
        res.append({v for v, d in G["vertices"].items() if "final" in d.get("state", [])})
    return res


def _plain(rich):
    if rich is None:
        return None
    return rich if isinstance(rich, str) else "".join(s["text"] for s in rich)


def table_last_row(trace_step, pid="T"):
    T = find_panel(trace_step["panels"], pid)
    names = T["columns"][1:]
    return dict(zip(names, (cell_value(c) for c in T["rows"][-1][1:])))


def bf_view(trace, pid="T"):
    """[(заголовок кадру, {мітки після кадру}), …] (SPEC §A2)."""
    return [(s["caption"]["title"], table_last_row(s, pid)) for s in trace.frames()]


def matrix_cells(step, pid):
    M = find_panel(step["panels"], pid)
    return [[cell_value(c) for c in r] for r in M["cells"]]


def changed_cells(step, pid):
    M = find_panel(step["panels"], pid)
    return {(M["rows"][i], M["cols"][j]) for i, r in enumerate(M["cells"]) for j, c in enumerate(r)
            if isinstance(c, dict) and "changed" in c.get("state", [])}


def fw_view(trace):
    """[(k, L⁽ᵏ⁾, змінені клітинки, постійні вершини), …] (SPEC §A3)."""
    out = []
    for s in trace.frames():
        G = find_panel(s["panels"], "G")
        fin = {v for v, d in G["vertices"].items() if "final" in d.get("state", [])}
        out.append((s["caption"]["title"], matrix_cells(s, "L"), changed_cells(s, "L"), fin))
    return out


def mm_view(trace):
    """{степінь n: L⁽ⁿ⁾} по кадрах (SPEC §A4)."""
    out = []
    for s in trace.frames():
        R = find_panel(s["panels"], "R")
        out.append((s["caption"]["title"], matrix_cells(s, "R")))
        assert R is not None
    return out


def johnson_view(trace):
    """h, w′, D′, D з фінального кадру + дерево (SPEC §A5)."""
    last = trace.frames()[-1]
    h_step = next(s for s in trace.frames() if find_panel(s["panels"], "tree"))
    tree = find_panel(h_step["panels"], "tree")
    G = find_panel(last["panels"], "G")
    return {
        "h": table_last_row(last, "h"),
        "tree": {(e["u"], e["v"]) for e in tree["edges"].values()},
        "w2": {eid: _plain(e["label"]) for eid, e in G["edges"].items()},
        "Dp": matrix_cells(last, "Dp"),
        "D": matrix_cells(last, "D"),
    }


def k_view(trace):
    """A6: [(заголовок, [(вершина, [шляхи масиву])…] у порядку голів, {count}), …] по кадрах."""
    out = []
    for s in trace.frames():
        H = find_panel(s["panels"], "H")
        C = find_panel(s["panels"], "C")
        if H["type"] == "table":
            cols = H["columns"][1:]
            arrs = [(v, [cell_value(r[j + 1]) for r in H["rows"] if cell_value(r[j + 1]) is not None])
                    for j, v in enumerate(cols)]
        else:
            arrs = [f"{_plain(it['text'])} {it['key']}" for it in H["items"]]
        counts = dict(zip(C["columns"][1:], (cell_value(c) for c in C["rows"][0][1:])))
        out.append((s["caption"]["title"], arrs, counts))
    return out


def list_texts(step, pid):
    L = find_panel(step["panels"], pid)
    return [_plain(it["text"]) for it in L["items"]]


def dinic_view(trace):
    """A16: [(фаза, {рівні}, [(шлях, f)…]), …], потік (SPEC §A16, ARCHITECTURE §7.1).
    Рівні — підписи вершин G_L на кадрі «Фаза k: G_L»; шляхи — список «Блокуючий потік» останнього кадру фази."""
    out, cur = [], None
    for s in trace.frames():
        title = s["caption"]["title"]
        if not title.startswith("Фаза "):
            continue
        k = int(title.split()[1].rstrip(":"))
        GL = find_panel(s["panels"], "GL")
        if cur is None or cur[0] != k:
            levels = {v: int(_plain(d["label"])) for v, d in GL["vertices"].items() if (d.get("attrs") or {}).get("level") is not None}
            cur = (k, levels, [])
            out.append(cur)
        P = find_panel(s["panels"], "paths")
        if P and "c_min" in title:
            it = P["items"][-1]
            path = it["ref"]["path"]
            f = int(_plain(it["text"]).rsplit("f = ", 1)[1])
            cur[2].append((path, f))
    return out, trace.result["max_flow"]
