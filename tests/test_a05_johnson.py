"""A5 Джонсон: h, дерево, ω′, D′, D збігаються з лк01-06 с.47 (SPEC §A5)."""
import pytest
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from views import johnson_view, find_panel
from golden import a05_johnson as G


def jn(ex=G.EXAMPLE, params=None):
    e = EXAMPLES[ex]
    return run_trace("johnson", e["text"], e["format"], e["directed"], params or {})


def test_matches_lecture():
    v = johnson_view(jn())
    assert v["h"] == G.H
    assert v["tree"] == G.TREE
    assert v["w2"] == G.W2
    assert v["Dp"] == G.DP
    assert v["D"] == G.D


@pytest.mark.q("Q-06")
def test_frames_and_nested_steps():
    t = jn()
    assert [s["caption"]["title"] for s in t.frames()] == G.FRAME_TITLES
    groups = {g["id"] for g in t.groups}
    assert {"bf", "dij.1", "dij.2", "dij.3", "dij.4"} <= groups
    nested = [s for s in t.steps if s["group"]]
    assert nested and all(s["level"] == "detail" for s in nested)
    assert any(s["caption"]["title"].startswith("Беллман–Форд від 5 › Прохід") for s in nested)
    assert any(s["caption"]["title"].startswith("Дейкстра від 3 (ваги ω′) ›") for s in nested)


def test_vertex_5_added_then_removed():
    t = jn()
    f1, f4, f5 = t.frames()[1], t.frames()[4], t.frames()[5]
    assert "added" in find_panel(f1["panels"], "G")["vertices"]["5"]["state"]
    assert f1["events"][0]["op"] == "add_vertex" and f1["events"][0]["id"] == "5"
    assert "removed" in find_panel(f4["panels"], "G")["vertices"]["5"]["state"]
    assert "5" not in find_panel(f5["panels"], "G")["vertices"]


def test_nested_panels_prefixed_and_cleaned():
    t = jn()
    det = next(s for s in t.steps if s["group"] == "dij.2")
    assert find_panel(det["panels"], "dij2.Q") is not None
    assert find_panel(t.frames()[-1]["panels"], "dij2.Q") is None
    bfs = next(s for s in t.steps if s["group"] == "bf")
    assert find_panel(bfs["panels"], "bf.T") is not None


def test_matches_floyd_warshall():
    for ex in ("G4", "G-CLRS-5", "G-BF", "M1"):
        e = EXAMPLES[ex]
        a = run_trace("johnson", e["text"], e["format"], e["directed"], {})
        b = run_trace("floyd_warshall", e["text"], e["format"], e["directed"], {})
        assert a.result["matrix"]["cells"] == b.result["matrix"]["cells"], ex


def test_negative_cycle_stops():
    t = run_trace("johnson", "a b 1\nb a -2\n", "edges", True, {})
    assert t.result["negative_cycle"] is True
    assert "зупиняється" in t.frames()[-1]["caption"]["text"]


def test_lettered_graph_new_vertex_s():
    t = jn("G-BF")
    assert t.result["new_vertex"] == "s"
