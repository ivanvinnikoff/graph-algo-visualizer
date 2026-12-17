"""Іменовані правила вибору (ARCHITECTURE §3.4). Етап 3: лише режим rule."""
from ..model.ids import natural_key

RULES = {
    "name_asc": "Менше ім'я (натуральний порядок: 2 < 10, a < b)",
    "insertion": "Раніше у порядку вершин вводу",
}


def pick(rule, candidates, order):
    """candidates: id вершин з однаковим ключем; order: порядок вершин графа."""
    if rule == "name_asc":
        return min(candidates, key=natural_key)
    if rule == "insertion":
        return min(candidates, key=order.index)
    raise ValueError(f"невідоме правило: {rule}")
