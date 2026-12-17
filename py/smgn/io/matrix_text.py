"""Матриця суміжності: формат методички (00500700) і з роздільниками (ARCHITECTURE §2.3)."""
from .graph_input import GraphInput
from .grid import to_grid, parse_value


def is_compact(rows):
    """n рядків по одному токену з n цифр (табл. 1.2 методички)."""
    n = len(rows)
    return n > 1 and all(len(r) == 1 and r[0].isdigit() and len(r[0]) == n for r in rows)


def parse_matrix(text, names=None):
    rows = to_grid(text)
    if not rows:
        raise ValueError("порожній ввід")
    if is_compact(rows):
        vals = [[int(ch) for ch in r[0]] for r in rows]
        fmt = "matrix_compact"
    else:
        n = len(rows)
        bad = [i + 1 for i, r in enumerate(rows) if len(r) != n]
        if bad:
            raise ValueError(f"матриця не квадратна: рядки {bad} мають не {n} елементів")
        vals = [[parse_value(c) for c in r] for r in rows]
        fmt = "matrix"
    n = len(vals)
    names = names or [str(i + 1) for i in range(n)]
    edges, warnings = [], []
    sym = all(vals[i][j] == vals[j][i] for i in range(n) for j in range(n))
    for i in range(n):
        for j in range(n):
            x = vals[i][j]
            if i == j:
                if x not in (0, None, "inf"):
                    warnings.append(f"діагональ ({names[i]},{names[i]})={x} пропущено")
                continue
            if x in (0, None, "inf"):          # 0 поза діагоналлю — немає ребра [лк01-06 с.35]
                continue
            edges.append((names[i], names[j], x))
    return GraphInput(vertices=names, edges=edges, directed_hint=not sym,
                      origin={"format": fmt, "n": n}, warnings=warnings)
