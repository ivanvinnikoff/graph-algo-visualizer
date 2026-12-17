"""Id ребер і натуральне сортування імен вершин (ARCHITECTURE §2.1)."""
import re

_NUM = re.compile(r"(\d+)")


def natural_key(name):
    """Натуральний порядок: 2 < 10, a < b. Числа йдуть перед літерами."""
    parts = _NUM.split(str(name))
    return tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in parts if p != "")


def edge_id(u, v, directed, order=None):
    """'u>v' для дуги, 'u-v' для ребра (кінці за порядком вершин)."""
    if directed:
        return f"{u}>{v}"
    if order is not None:
        a, b = (u, v) if order.index(u) <= order.index(v) else (v, u)
    else:
        a, b = sorted((u, v), key=natural_key)
    return f"{a}-{b}"
