"""Словник смислових станів (ARCHITECTURE §5.1) — єдине джерело для Python, схеми і JS.

TRANSIENT — стани, що самі скидаються після commit().
"""

VERTEX = ["unvisited", "frontier", "final", "partial", "current", "source", "sink", "overflow",
          "reached", "dead_end", "merged", "added", "removed", "hidden", "dim", "selected",
          "queued", "settled", "terminal", "idle"]
EDGE = ["normal", "examined", "tree", "path", "path2", "path3", "augmenting", "bottleneck", "thin",
        "hidden", "removed", "reverse", "saturated", "dead", "added", "flow", "loop", "dim", "selected",
        "relaxed", "bucket1", "bucket2", "bucket3", "bucket4", "bucket5", "trial"]
CELL = ["normal", "changed", "current", "pivot", "negative", "muted", "selected", "loop"]
ITEM = ["normal", "current", "added", "removed", "rejected", "loop", "head", "path", "path2", "path3", "muted"]
TEXT = ["normal", "changed", "current", "muted", "emph", "error"]

TRANSIENT = {
    "vertex": {"current", "added", "removed", "selected"},
    "edge": {"examined", "added", "removed", "selected"},
    "cell": {"changed", "current", "selected"},
    "item": {"current", "added", "removed"},
    "text": {"changed", "current"},
}

ALL = {"vertex": VERTEX, "edge": EDGE, "cell": CELL, "item": ITEM, "text": TEXT}


def check(kind, states):
    bad = [s for s in states if s not in ALL[kind]]
    if bad:
        raise ValueError(f"невідомі стани {kind}: {bad}")
    return list(states)


def to_json():
    return {k: {"states": v, "transient": sorted(TRANSIENT[k])} for k, v in ALL.items()}
