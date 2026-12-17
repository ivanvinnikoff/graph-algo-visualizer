"""Спільне для A2–A5: ∞, форматування чисел, матриця ваг, дуги, верхні індекси."""
import re
from ..base import Problem

INF = float("inf")
_SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def num(w):
    """Вага ребра як число (∞ для "inf")."""
    return INF if w in ("inf", None) or w == INF else w


def fmt(x):
    if x is None:
        return "—"
    if x == INF:
        return "∞"
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    return str(x).replace("-", "−")


def pf(x):
    """Доданок у формулі: від'ємне число в дужках — «4 + (−5)»."""
    return f"({fmt(x)})" if isinstance(x, (int, float)) and x < 0 else fmt(x)


def val(x):
    """Значення для клітинки/атрибута: ∞ -> "inf", цілі float -> int."""
    if x == INF:
        return "inf"
    if isinstance(x, float) and x.is_integer():
        return int(x)
    return x


def sup(n):
    return str(n).translate(_SUP)


def arcs(graph):
    """Дуги в порядку вводу: (id ребра, u, v, w). Неорієнтоване ребро дає дві дуги поспіль."""
    out = []
    for e in graph.edges.values():
        w = num(e.attrs.get("w"))
        if w == INF:
            continue
        out.append((e.id, e.u, e.v, w))
        if not graph.directed:
            out.append((e.id, e.v, e.u, w))
    return out


def order_arcs(graph, all_arcs, spec):
    """Порядок дуг у проході (Q-04). spec — рядок «u v, u v, …» (дозволено «u>v», «(u,v)»).

    Порожній spec — порядок вводу. Дуги, яких немає в списку, йдуть після, у порядку вводу.
    """
    if not spec or not str(spec).strip():
        return list(all_arcs)
    toks = re.findall(r"[^\s,;()>→\-–]+", str(spec))
    if len(toks) % 2:
        raise Problem(f"порядок дуг: непарна кількість імен ({len(toks)}); очікую пари «u v»")
    pairs = list(zip(toks[::2], toks[1::2]))
    by_pair = {}
    for a in all_arcs:
        by_pair.setdefault((a[1], a[2]), []).append(a)
    lab = {v.label: v.id for v in graph.vertices.values()}
    res, used = [], set()
    for x, y in pairs:
        u, v = lab.get(x, x), lab.get(y, y)
        cand = [a for a in by_pair.get((u, v), []) if id(a) not in used]
        if not cand:
            if (u, v) in by_pair:
                raise Problem(f"порядок дуг: дуга {x}→{y} повторюється")
            raise Problem(f"порядок дуг: дуги {x}→{y} немає в графі")
        used.add(id(cand[0]))
        res.append(cand[0])
    res += [a for a in all_arcs if id(a) not in used]
    return res


def weight_matrix(graph):
    """L⁽⁰⁾ / L⁽¹⁾: 0 на діагоналі, вага дуги, ∞ якщо дуги немає (паралельні — мінімум)."""
    order = graph.order()
    idx = {v: i for i, v in enumerate(order)}
    n = len(order)
    W = [[0 if i == j else INF for j in range(n)] for i in range(n)]
    for _, u, v, w in arcs(graph):
        i, j = idx[u], idx[v]
        if i != j and w < W[i][j]:
            W[i][j] = w
    return W


def matrix_json(M):
    return [[val(x) for x in r] for r in M]


def add(a, b):
    return INF if a == INF or b == INF else a + b
