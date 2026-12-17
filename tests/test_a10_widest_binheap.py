"""A10 найширші шляхи, двійкова купа: вміст черги як множина — як на лк07-10 с.19 (SPEC §A10)."""
import pytest
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from views import find_panel, list_texts, _plain
from golden import a08_widest as G


def a10(**params):
    e = EXAMPLES[G.EXAMPLE]
    return run_trace("widest_binheap", e["text"], e["format"], e["directed"], {**G.PARAMS, **params})


def is_heap(items):
    keys = [float("inf") if it["key"] in ("0", "∞", "—") else float(it["key"]) for it in items]
    return all(keys[(i - 1) // 2] >= keys[i] for i in range(1, len(keys)))


def test_queue_sets_match_slide():
    fr = a10().frames()
    assert [sorted(list_texts(s, "Q"), key=int, reverse=True) for s in fr[1:5]] == G.SLIDE_QUEUES


@pytest.mark.parametrize("update", ["increase_key", "lazy"])
def test_result(update):
    t = a10(update=update)
    assert {v: w for v, w in t.result["width"].items() if w is not None} == G.WIDTH


def test_heap_property_every_step():
    for s in a10().steps:
        H = find_panel(s["panels"], "H")
        assert is_heap(H["items"]), s["caption"]["title"]


def test_heap_tree_mirrors_array():
    for s in a10().frames():
        H = find_panel(s["panels"], "H")
        T = find_panel(s["panels"], "HT")
        assert [_plain(T["vertices"][f"h:{i + 1}"]["label"]) for i in range(len(H["items"]))] == list_texts(s, "H")
        assert len(T["vertices"]) == len(H["items"])
        assert {(e["u"], e["v"]) for e in T["edges"].values()} == {(f"h:{i // 2}", f"h:{i}") for i in range(2, len(H["items"]) + 1)}


@pytest.mark.q("Q-16")
def test_lazy_keeps_stale_entries():
    fr = a10(update="lazy").frames()
    H = find_panel(fr[2]["panels"], "H")            # після d: c 29 і застарілий c 8
    stale = [it for it in H["items"] if "muted" in it.get("state", [])]
    assert [(it["text"], it["key"]) for it in stale] == [("c", "8")]
    H = find_panel(fr[2]["panels"], "H")
    assert len(H["items"]) == 4
    H = find_panel(a10().frames()[2]["panels"], "H")
    assert len(H["items"]) == 3                        # increase-key: без дублікатів
