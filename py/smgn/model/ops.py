"""Операції над графом, що змінюють його структуру (ARCHITECTURE §2.1): merge (A11), split (A15).

merge — стягування ребра / злиття вершин (Кайбель–Пейнхардт, A11):
нова вершина має id "m:" + ",".join(members) і атрибут members (вихідні вершини
в порядку вводу). Підпис — склейка імен («ad», «bce»), якщо всі імена однолітерні,
інакше «{1,2}». Петлі видаляються, з паралельних ребер лишається одне з combine(w)
і атрибутом members (ребра-джерела).
"""


def members_of(graph, vid):
    return list(graph.vertices[vid].attrs.get("members") or [vid])


def merged_label(labels):
    labels = [str(x) for x in labels]
    if all(len(x) == 1 for x in labels):
        return "".join(labels)
    return "{" + ",".join(labels) + "}"


def merge(graph, a, b, order, labels=None, combine=max, key="w"):
    """Зливає вершини a і b неорієнтованого графа в одну.

    order — порядок вихідних вершин (для складу й id); labels — {вихідна вершина: підпис}.
    Повертає (id нової вершини, [видалені петлі], [(нове ребро, [старі ребра])]).
    """
    if graph.directed:
        raise ValueError("стягування визначене лише для неорієнтованого графа")
    labels = labels or {}
    mem = sorted(set(members_of(graph, a)) | set(members_of(graph, b)), key=order.index)
    nid = "m:" + ",".join(mem)
    groups, loops = {}, []
    for x in (a, b):
        for e in graph.incident(x):
            w = e.other(x)
            if w in (a, b):
                if e.id not in loops:
                    loops.append(e.id)
                continue
            groups.setdefault(w, [])
            if e not in groups[w]:
                groups[w].append(e)
    snap = {w: [(e.id, dict(e.attrs)) for e in es] for w, es in groups.items()}
    graph.remove_vertex(a)
    graph.remove_vertex(b)
    graph.add_vertex(nid, merged_label([labels.get(m, m) for m in mem]), members=mem)
    created = []
    for w, es in snap.items():
        attrs = dict(es[0][1])
        attrs[key] = combine(x[1][key] for x in es)
        src = []
        for eid, at in es:
            src.extend(at.get("members") or [eid])
        attrs["members"] = src
        if "ord" in attrs:
            attrs["ord"] = min(x[1].get("ord", 0) for x in es)
        e = graph.add_edge(nid, w, **attrs)
        created.append((e.id, [eid for eid, _ in es]))
    return nid, loops, created


def split(graph, v, cap, key="w"):
    """Розщеплення вершини з обмеженою пропускною спроможністю (A15, лк11-12 с.33, сл.114).

    v → v_in (id «v:in», підпис «v′») і v_out («v:out», «v″»): усі дуги, що входили у v, входять у v_in,
    усі вихідні виходять з v_out; додається дуга v_in → v_out з key = cap. Орієнтований граф.
    Порядок вершин зберігається (v_in, v_out стають на місце v), порядок дуг — теж.
    Повертає (новий граф, v_in, v_out, {старий id дуги: новий id}, id дуги v_in → v_out).
    """
    from .graph import Graph
    if not graph.directed:
        raise ValueError("розщеплення вершини визначене для орієнтованої мережі")
    if v not in graph.vertices:
        raise ValueError(f"вершини {v} немає в графі")
    vin, vout = f"{v}:in", f"{v}:out"
    lab = graph.vertices[v].label
    g = Graph(True, graph.meta)
    for x in graph.vertices.values():
        if x.id == v:
            g.add_vertex(vin, lab + "′", split_of=v)
            g.add_vertex(vout, lab + "″", split_of=v)
        else:
            g.add_vertex(x.id, x.label, **x.attrs)
    mapping = {}
    for e in graph.edges.values():
        u, w = (vout if e.u == v else e.u), (vin if e.v == v else e.v)
        ne = g.add_edge(u, w, **e.attrs)
        mapping[e.id] = ne.id
    inner = g.add_edge(vin, vout, **{key: cap, "vertex_cap": v})
    return g, vin, vout, mapping, inner.id
