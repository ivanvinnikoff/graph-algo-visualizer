"""Список ребер 'u v [w]' (ARCHITECTURE §2.3). Без ваги — w=1."""
from .graph_input import GraphInput
from .grid import to_grid, parse_value


def parse_edge_list(text, directed_hint=None):
    rows = to_grid(text)
    if not rows:
        raise ValueError("порожній ввід")
    edges, vertices, warnings = [], [], []
    for k, r in enumerate(rows):
        r = [c for c in r if c != ""]
        if not (2 <= len(r) <= 3):
            raise ValueError(f"рядок {k + 1}: очікую «u v [w]», маю {len(r)} поля")
        if len(r) == 3:
            try:
                w = parse_value(r[2])
            except ValueError:
                if k == 0:
                    continue                   # заголовок
                raise ValueError(f"рядок {k + 1}: вага {r[2]!r} не число")
        else:
            w = 1
        u, v = r[0], r[1]
        for x in (u, v):
            if x not in vertices:
                vertices.append(x)
        edges.append((u, v, w))
    return GraphInput(vertices=vertices, edges=edges, directed_hint=directed_hint,
                      origin={"format": "edges"}, warnings=warnings)
