"""Текст -> сітка клітинок (ARCHITECTURE §2.3). Таб, ';', ',' — точні роздільники; інакше пробіли."""


def to_grid(text):
    lines = [ln.rstrip("\r") for ln in text.replace("﻿", "").split("\n")]
    lines = [ln for ln in lines if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        return []
    sample = "\n".join(lines)
    if "\t" in sample:
        sep = "\t"
    elif ";" in sample:
        sep = ";"
    elif "," in sample:
        sep = ","
    else:
        sep = None
    rows = []
    for ln in lines:
        cells = ln.split(sep) if sep else ln.split()
        rows.append([c.strip() for c in cells])
    return rows


def parse_value(tok):
    """Число, 'inf' або None (порожньо). ∞, inf, - означають нескінченність."""
    t = tok.strip()
    if t == "":
        return None
    if t.lower() in ("inf", "∞", "-", "+inf"):
        return "inf"
    try:
        return int(t)
    except ValueError:
        pass
    try:
        f = float(t.replace(",", "."))
        return int(f) if f.is_integer() else f
    except ValueError:
        raise ValueError(f"не число: {t!r}")
