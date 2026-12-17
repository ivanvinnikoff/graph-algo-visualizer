"""A2 Беллман–Форд: мітки після проходів збігаються з лк01-06 с.32 (SPEC §A2)."""
import pytest
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from smgn.algo.base import Problem
from views import bf_view, find_panel
from golden import a02_bellman_ford as G


def bf(params=None, ex=G.EXAMPLE):
    e = EXAMPLES[ex]
    return run_trace("bellman_ford", e["text"], e["format"], e["directed"], params if params is not None else G.PARAMS)


@pytest.mark.q("Q-04")
def test_passes_match_lecture():
    assert bf_view(bf()) == G.FRAMES


def test_result_true_and_paths():
    t = bf()
    assert t.result["ok"] is True and t.result["negative_cycle"] is False
    assert t.result["dist"] == G.FRAMES[-1][1]
    assert t.result["paths"]["e"] == ["a", "d", "c", "b", "e"]
    assert "return True" in t.frames()[-1]["caption"]["text"]


@pytest.mark.q("Q-04")
def test_row_order_gives_other_frames():
    """SPEC §A2 [В]: за порядком «рядок за рядком» кадри інші — тому порядок є параметром."""
    t = bf({"source": "a", "edge_order": G.ROW_ORDER})
    assert bf_view(t)[1][1] == G.ROW_ORDER_PASS1
    assert t.result["dist"] == G.FRAMES[-1][1]


def test_default_order_is_input_order():
    t = bf({"source": "a"})
    first = [s["caption"]["title"] for s in t.steps if s["level"] == "detail"][:3]
    assert first == ["Прохід 1: дуга a→b", "Прохід 1: дуга b→c", "Прохід 1: дуга c→b"]


def test_detail_step_per_arc():
    t = bf()
    n_arcs = len(EXAMPLES[G.EXAMPLE]["text"].strip().splitlines())
    assert len([s for s in t.steps if s["level"] == "detail"]) == 4 * n_arcs
    assert any("< ∞ → L(b) = 6" in s["caption"]["text"] for s in t.steps)


def test_changed_labels_marked():
    s = bf().frames()[4]               # після проходу 4: змінилась лише e
    Gp = find_panel(s["panels"], "G")
    assert Gp["vertices"]["e"]["badge"] == [{"text": "−2", "state": ["changed"]}]
    assert Gp["vertices"]["b"]["badge"] == "2"


def test_negative_cycle_detected():
    t = run_trace("bellman_ford", "a b 1\nb c -3\nc b 1\n", "edges", True, {"source": "a"})
    assert t.result["negative_cycle"] is True and t.result["ok"] is False
    assert "return False" in t.frames()[-1]["caption"]["text"]
    assert set(t.result["cycle"]) == {"b", "c"}
    Gp = find_panel(t.frames()[-1]["panels"], "G")
    assert "path2" in Gp["edges"]["b>c"]["state"]


def test_early_stop():
    t = bf({"source": "a", "early_stop": True}, ex="G5")
    assert t.result["passes"] < 5


def test_undirected_edges_relaxed_both_ways():
    t = run_trace("bellman_ford", "a b 2\nb c 3\n", "edges", False, {"source": "c"})
    assert t.result["dist"] == {"a": 5, "b": 3, "c": 0}


def test_bad_edge_order():
    with pytest.raises(Problem):
        bf({"source": "a", "edge_order": "a c"})
    with pytest.raises(Problem):
        bf({"source": "a", "edge_order": "a b, a"})
