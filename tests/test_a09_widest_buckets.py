"""A9 корзинний варіант Дейкстри: корзини, номери ребер, cap, k_min — як на лк07-10 с.23 (SPEC §A9)."""
import pytest
from smgn.api import run_trace
from smgn.algo.base import Problem
from smgn.examples import EXAMPLES
from views import find_panel, cell_value, _plain
from golden import a09_buckets as G


def a9(**params):
    e = EXAMPLES[G.EXAMPLE]
    return run_trace("widest_buckets", e["text"], e["format"], e["directed"], {**G.PARAMS, **params})


def test_frame_titles():
    assert [s["caption"]["title"] for s in a9().frames()] == G.FRAME_TITLES


@pytest.mark.q("Q-15")
def test_iterations_match_slide():
    fr = {s["caption"]["title"]: s for s in a9().frames()}
    for k, (title, brow, nums, caps, kmin, removed) in enumerate(G.ITERATIONS, 1):
        st = fr[title]
        B = find_panel(st["panels"], "B")
        assert [cell_value(c) for c in B["rows"][0]] == brow, title
        Gp = find_panel(st["panels"], "G")
        assert {e: int(_plain(d["label"])) for e, d in Gp["edges"].items()} == nums, title
        for e, n in nums.items():
            assert G.COLORS[n] in Gp["edges"][e]["state"]
        ad = fr[f"After Dijkstra ({k})"]
        D = find_panel(ad["panels"], "D")
        assert {v: int(_plain(d["badge"])) for v, d in D["vertices"].items() if d.get("badge")} == caps
        assert f"k_min = {kmin}" in ad["caption"]["text"]
        Gp = find_panel(ad["panels"], "G")
        assert {e for e, d in Gp["edges"].items() if "removed" in d.get("state", [])} == removed


def test_result_table():
    t = a9()
    assert {v: w for v, w in t.result["width"].items() if w is not None} == G.WIDTH
    R = find_panel(t.frames()[-1]["panels"], "R")
    assert dict(zip(R["columns"][1:], (cell_value(c) for c in R["rows"][0][1:]))) == G.WIDTH


def test_nested_container_dijkstra_is_detail():
    t = a9()
    sub = [s for s in t.steps if s["caption"].get("title", "").startswith("Дейкстра з контейнерною")]
    assert sub and all(s["level"] == "detail" for s in sub)
    assert {s["group"] for s in sub} == {"it1", "it2", "it3"}
    C = find_panel(sub[0]["panels"], "it1.C")
    assert [cell_value(c) for c in C["rows"][1][1:]] == [1, 2, 3]   # ваги = номери корзин


@pytest.mark.parametrize("params", [{"split": "median"}, {"s_schedule": "2"}, {"s_schedule": "4, 2", "hi": "53"},
                                    {"s_schedule": "3, 2, 2"}])
def test_other_partitions_same_widths(params):
    assert {v: w for v, w in a9(**params).result["width"].items() if w is not None} == G.WIDTH


def test_bad_schedule():
    with pytest.raises(Problem):
        a9(s_schedule="1")
    with pytest.raises(Problem):
        a9(hi="40")


def test_agrees_with_container_on_lab_network():
    e = EXAMPLES["M1"]
    a = run_trace("widest_buckets", e["text"], e["format"], e["directed"], {"source": "1"}).result["width"]
    b = run_trace("widest_container", e["text"], e["format"], e["directed"], {"source": "1"}).result["width"]
    c = run_trace("widest_binheap", e["text"], e["format"], e["directed"], {"source": "1"}).result["width"]
    assert a == b == c
