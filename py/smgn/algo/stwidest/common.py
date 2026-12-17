"""Спільне для лаби 4 (A11–A13, лк07-10 с.27–34): s і t, медіана, імена ребер, множини."""
from ..base import Param, Problem
from ..widest.common import num, fmt, check_weights

HIDDEN = "hidden"          # атрибут ребра: тимчасово прибране (A13 його пропускає)
SHOW = "show_states"       # атрибут ребра: додаткові стани для малюнка у вкладеному A13


def st_params(source_label="Початок s", target_label="Кінець t"):
    return [Param("source", "vertex", source_label),
            Param("target", "vertex", target_label, optional=True,
                  help="Порожньо — t з підписів вводу або остання вершина.")]


def resolve_st(algo, graph, params):
    p = algo.resolve_params(graph, params)
    if p.get("target") is None:
        p["target"] = graph.meta.get("sink_hint") or graph.order()[-1]
        if p["target"] not in graph.vertices:
            p["target"] = graph.order()[-1]
    if p["source"] == p["target"]:
        raise Problem("s і t мають бути різними вершинами")
    return p


def vname(graph, v):
    return graph.vertices[v].label


def ename(graph, e):
    """Ім'я ребра як на слайді: «ab», «de»; для довших імен — «ad–f»."""
    a, b = vname(graph, e.u), vname(graph, e.v)
    return a + b if len(a) == 1 and len(b) == 1 else f"{a}–{b}"


def eitem(graph, e):
    return f"{ename(graph, e)} {fmt(num(e.attrs['w']))}"


def set_text(graph, vs):
    return "{" + ",".join(vname(graph, v) for v in vs) + "}" if vs else "∅"


def reachable(graph, s, t):
    """Звичайна перевірка s-t-зв'язності без траси (ребра з атрибутом hidden пропускаються)."""
    seen, stack = {s}, [s]
    while stack:
        u = stack.pop()
        for e in graph.out(u):
            if e.attrs.get(HIDDEN):
                continue
            w = e.other(u) if not graph.directed else e.v
            if w not in seen:
                seen.add(w)
                stack.append(w)
    return t in seen


def median(ws, mode="mean"):
    """Медіана впорядкованого списку ваг ws.

    mean — для парної кількості середнє двох середніх (сл.79: 4.5, 7.5); lower / upper — нижня / верхня.
    """
    n = len(ws)
    if n % 2:
        return ws[n // 2]
    a, b = ws[n // 2 - 1], ws[n // 2]
    if mode == "lower":
        return a
    if mode == "upper":
        return b
    m = (a + b) / 2
    return int(m) if float(m).is_integer() else m


__all__ = ["HIDDEN", "SHOW", "st_params", "resolve_st", "vname", "ename", "eitem", "set_text",
           "reachable", "median", "num", "fmt", "check_weights", "Problem"]
