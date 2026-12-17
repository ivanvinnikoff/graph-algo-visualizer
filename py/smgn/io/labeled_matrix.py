"""Матриця з підписами (Lab5_1 / Lab5_2, вставка блоку з Excel) — ARCHITECTURE §2.3.

Перший рядок — імена стовпців (кут може містити «Вар. 4»), перший стовпець — імена рядків.
Матриця може бути прямокутною: у Lab5 рядки s,a…g, стовпці a…g,t. Вершини — рядки, потім нові
стовпці (s,a,…,g,t). Порожня клітинка або 0 — немає дуги. Підписи s / t → source_hint / sink_hint.
"""
import re
from .graph_input import GraphInput
from .grid import to_grid, parse_value

VARIANT = re.compile(r"^\s*Вар\.?\s*(\d+|No)\s*$", re.I)


def _num(c):
    try:
        parse_value(c)
        return True
    except ValueError:
        return False


def is_labeled(rows):
    """Підписи в першому рядку й першому стовпці, решта — числа або порожньо."""
    if len(rows) < 2 or len(rows[0]) < 2:
        return False
    head = [c for c in rows[0][1:] if c != ""]
    if not head or any(_num(c) for c in head):
        return False
    if any(r[0] == "" or _num(r[0]) for r in rows[1:]):
        return False
    return all(_num(c) for r in rows[1:] for c in r[1:])


def parse_labeled(text):
    rows = to_grid(text)
    if not is_labeled(rows):
        raise ValueError("матриця з підписами: перший рядок і перший стовпець мають містити імена вершин")
    corner, cols = rows[0][0], rows[0][1:]
    while cols and cols[-1] == "":
        cols = cols[:-1]
    names = [r[0] for r in rows[1:]]
    vertices = list(dict.fromkeys(names + cols))
    edges, warnings = [], []
    for r in rows[1:]:
        u = r[0]
        cells = r[1:] + [""] * (len(cols) - len(r) + 1)
        if any(c != "" for c in cells[len(cols):]):
            warnings.append(f"рядок {u}: зайві клітинки праворуч пропущено")
        for v, c in zip(cols, cells):
            x = parse_value(c)
            if x in (None, 0):
                continue
            if u == v:
                warnings.append(f"петлю {u}–{v} пропущено")
                continue
            edges.append((u, v, x))
    m = VARIANT.match(corner or "")
    square_same = names == cols
    sym = square_same and all(
        (a, b) in {(e[0], e[1]) for e in edges} for (b, a, _) in edges)
    return GraphInput(vertices=vertices, edges=edges, directed_hint=not sym,
                      source_hint="s" if "s" in vertices else None,
                      sink_hint="t" if "t" in vertices else None,
                      variant=f"Вар. {m.group(1)}" if m else None,
                      origin={"format": "labeled", "rows": len(names), "cols": len(cols)},
                      warnings=warnings)
