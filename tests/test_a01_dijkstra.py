"""A1 Дейкстра: кадри збігаються з лк01-06 с.28 (SPEC §A1)."""
import pytest
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from smgn.algo.base import Problem
from views import dijkstra_view, final_vertices, find_panel
from golden import a01_dijkstra as G


def g5_trace(**params):
    ex = EXAMPLES[G.EXAMPLE]
    return run_trace("dijkstra", ex["text"], ex["format"], ex["directed"], {**G.PARAMS, **params})


def test_frames_match_lecture():
    assert dijkstra_view(g5_trace()) == G.FRAMES


def test_final_vertices_match_slide():
    assert final_vertices(g5_trace())[:6] == G.FINAL


def test_result_and_paths():
    t = g5_trace()
    assert t.result["dist"] == {"a": 0, "b": 1, "c": 9, "d": 11, "e": 16, "f": 20}
    assert t.result["paths"]["f"] == ["a", "c", "d", "f"]
    assert t.result["paths"]["e"] == ["a", "b", "e"]


def test_changed_labels_marked_on_frame():
    """Кадр 3: d оновлено до 11 — мітка й клітинка таблиці позначені changed."""
    s = g5_trace().frames()[3]
    Gp = find_panel(s["panels"], "G")
    assert Gp["vertices"]["d"]["badge"] == [{"text": "11", "state": ["changed"]}]
    assert Gp["vertices"]["e"]["badge"] == "16"
    T = find_panel(s["panels"], "T")
    assert T["rows"][0][4] == {"v": 11, "state": ["changed"]}


def test_tree_edges_follow_prev():
    s = g5_trace().frames()[-1]
    Gp = find_panel(s["panels"], "G")
    tree = {e for e, d in Gp["edges"].items() if "tree" in d.get("state", [])}
    assert tree == {"a-b", "a-c", "c-d", "b-e", "d-f"}


def test_target_stops_early():
    t = g5_trace(target="d")
    assert [f[0] for f in dijkstra_view(t)] == [None, "a", "b", "c", "d"]
    assert "Зупинка" in t.frames()[-1]["caption"]["text"]


def test_detail_steps_between_frames():
    t = g5_trace()
    assert len(t.frames()) == 7
    assert any("11 ≥ 9" in s["caption"]["text"] for s in t.steps if s["level"] == "detail")


def test_ties_rule():
    # дві однакові мітки: s→x 1, s→y 1. name_asc бере x; insertion — y (вершина y введена раніше)
    text = "s y 1\ns x 1\n"
    a = run_trace("dijkstra", text, "edges", True, {"source": "s", "ties": "name_asc"})
    b = run_trace("dijkstra", text, "edges", True, {"source": "s", "ties": "insertion"})
    assert dijkstra_view(a)[2][0] == "x"
    assert dijkstra_view(b)[2][0] == "y"
    assert a.choices and a.choices[0]["picked"] == "x"


def test_directed_ignores_reverse_arcs():
    t = run_trace("dijkstra", "a b 1\nc a 1\n", "edges", True, {"source": "a"})
    assert t.result["dist"] == {"a": 0, "b": 1, "c": "inf"}


def test_negative_weight_rejected():
    with pytest.raises(Problem):
        run_trace("dijkstra", "a b -1\n", "edges", True, {"source": "a"})


def test_unknown_source_rejected():
    with pytest.raises(Problem):
        g5_trace(source="z")
