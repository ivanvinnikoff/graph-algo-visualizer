"""Спільне для A8–A10 (найширші шляхи, лк07-10 с.18–24): ваги, цифрове сортування, підписи."""
from ..base import Param, Problem
from ..shortest.common import num, fmt, INF

SOURCE_LABELS = {"zero": "0", "inf": "∞", "dash": "—"}


def source_label_param():
    return Param("source_label", "enum", "Мітка джерела", default="zero",
                 options=[{"value": "zero", "label": "0 (як на слайдах)"},
                          {"value": "inf", "label": "∞ (за змістом)"},
                          {"value": "dash", "label": "— (немає мітки)"}],
                 question="Q-14", help="Лише підпис: усередині мітка джерела = ∞ [лк07-10 с.19]")


def check_weights(graph):
    """Ширина — пропускна спроможність: ваги мають бути числами > 0."""
    bad = []
    for e in graph.edges.values():
        w = num(e.attrs.get("w"))
        if not isinstance(w, (int, float)) or w == INF or w <= 0:
            bad.append(f"{e.u}–{e.v} = {e.attrs.get('w')}")
    if bad:
        raise Problem("найширші шляхи потребують додатних скінченних ваг: " + ", ".join(bad))


def edge_name(graph, e):
    """Ім'я ребра як на слайді: «bc», «ad» (для довших імен — «b-c»)."""
    a, b = graph.vertices[e.u].label, graph.vertices[e.v].label
    return a + b if len(a) == 1 and len(b) == 1 else f"{a}-{b}"


def counting_sort(graph):
    """Ребра за зростанням ваги [лк07-10 с.21: цифрове сортування, O(E+R)].

    Для цілих ваг — сортування підрахунком (стійке: рівні ваги — у порядку вводу);
    для дійсних — стійке сортування порівняннями (лекція радить тоді корзинний варіант).
    """
    edges = list(graph.edges.values())
    ws = [num(e.attrs["w"]) for e in edges]
    if all(float(w).is_integer() for w in ws):
        lo, hi = int(min(ws)), int(max(ws))
        count = [[] for _ in range(hi - lo + 1)]
        for e, w in zip(edges, ws):
            count[int(w) - lo].append(e)
        return [e for c in count for e in c], "counting"
    return sorted(edges, key=lambda e: num(e.attrs["w"])), "comparison"


def width_dict(order, cap, s):
    return {v: (None if v == s or cap[v] is None else cap[v]) for v in order}


__all__ = ["num", "fmt", "INF", "SOURCE_LABELS", "source_label_param", "check_weights",
           "edge_name", "counting_sort", "width_dict"]
