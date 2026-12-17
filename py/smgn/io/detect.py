"""Автовизначення формату вводу."""
from .grid import to_grid, parse_value
from .matrix_text import parse_matrix, is_compact
from .edge_list import parse_edge_list
from .labeled_matrix import parse_labeled, is_labeled

FORMATS = {"auto": "Автовизначення", "matrix": "Матриця суміжності", "edges": "Список ребер",
           "labeled": "Матриця з підписами (Lab5, вставка з Excel)"}


def _numeric(c):
    try:
        parse_value(c)
        return True
    except ValueError:
        return False


def detect(text):
    rows = to_grid(text)
    if not rows:
        return None
    if is_compact(rows):
        return "matrix"
    if is_labeled(rows):
        return "labeled"
    n = len(rows)
    if n > 1 and all(len(r) == n for r in rows) and all(_numeric(c) for r in rows for c in r):
        return "matrix"          # n×n чисел; 3 ребра «1 2 5» теж сюди — тоді формат обирають явно
    return "edges"


def parse(text, fmt="auto"):
    f = detect(text) if fmt == "auto" else fmt
    if f is None:
        raise ValueError("порожній ввід")
    if f == "matrix":
        return parse_matrix(text)
    if f == "edges":
        return parse_edge_list(text)
    if f == "labeled":
        return parse_labeled(text)
    raise ValueError(f"невідомий формат: {fmt}")
