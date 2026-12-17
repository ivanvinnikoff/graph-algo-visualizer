"""A15 Едмондс–Карп: шари BFS, шляхи, залишкові мережі — як на лк11-12 с.11 (сл.92); обмеження вершин (сл.114)."""
import pytest
from smgn.api import run_trace
from smgn.algo.base import Problem
from smgn.examples import EXAMPLES
from views import find_panel, _plain
from golden import a15_edmonds_karp as G
from test_a14_ford_fulkerson import edges_with, residual, vars_of


def a15(text=None, **params):
    e = EXAMPLES[G.EXAMPLE]
    return run_trace("edmonds_karp", text or e["text"], e["format"], True, {**G.PARAMS, **params})


def badges(panel):
    return {v: int(_plain(d["badge"])) for v, d in panel["vertices"].items() if "badge" in d}


def test_frame_titles():
    assert [s["caption"]["title"] for s in a15().frames()] == G.FRAME_TITLES


def test_iterations_match_slide():
    t = a15()
    fr = t.frames()[1:4]
    bfs = [s for s in t.steps if s["caption"].get("title", "").endswith(": BFS")]
    assert len(bfs) == len(G.ITERATIONS)
    for k, (st, b, (path, cmin, layers, after, reverse)) in enumerate(zip(fr, bfs, G.ITERATIONS), 1):
        arcs = {f"{u}>{v}" for u, v in zip(path, path[1:])}
        It, Gf = find_panel(st["panels"], "It"), find_panel(st["panels"], "Gf")
        assert It["title"] == f"Iteration {k}. c_min={cmin}"
        assert edges_with(It, "augmenting") == arcs
        assert vars_of(st)["c_min"] == cmin
        assert residual(Gf) == after
        # штучні зворотні дуги — пунктир (сл.92)
        assert edges_with(Gf, "reverse") == reverse & set(after)
        # дрібний крок BFS: шари й дерево попередників
        Ib = find_panel(b["panels"], "It")
        assert b["level"] == "detail"
        assert badges(Ib) == layers
        assert arcs <= edges_with(Ib, "tree")


def test_not_connected_frame():
    st = a15().frames()[-2]
    It = find_panel(st["panels"], "It")
    assert It["title"] == "Iteration 4. Residual network is not connected"
    assert badges(It) == G.LAST_BFS


def test_network_flow_frame():
    t = a15()
    F = find_panel(t.frames()[-1]["panels"], "F")
    assert {e: d["attrs"]["f"] for e, d in F["edges"].items() if "flow" in d.get("state", [])} == G.FLOW
    assert {e: _plain(d["label"]) for e, d in F["edges"].items() if "flow" not in d.get("state", [])} == G.ZERO_FLOW
    assert t.result["max_flow"] == G.MAX_FLOW


def test_input_order_same_on_example():
    assert a15(vertex_order="input").result["paths"] == a15().result["paths"]


# --- обмеження пропускної спроможності вершин (сл.114, Q-23) ---

@pytest.mark.q("Q-23")
def test_vertex_cap_split_frame():
    t = a15(vertex_caps="c:5")
    first = t.frames()[0]
    assert first["caption"]["title"] == "Розщеплення вершин"
    Gs = find_panel(first["panels"], "Gf")
    assert {"c:in", "c:out"} <= set(Gs["vertices"]) and "c" not in Gs["vertices"]
    assert _plain(Gs["vertices"]["c:in"]["label"]) == "c′" and _plain(Gs["vertices"]["c:out"]["label"]) == "c″"
    assert Gs["edges"]["c:in>c:out"]["label"] == "5"
    assert {"s>c:in", "a>c:in", "b>c:in", "c:out>a", "c:out>d"} <= set(Gs["edges"])
    ops = [ev["op"] for ev in first["events"]]
    assert ops.count("add_vertex") == 2 and "split_vertex" in ops


@pytest.mark.q("Q-23")
def test_vertex_cap_limits_flow():
    t = a15(vertex_caps="c:5")
    f = t.result["flows"]
    assert f.get("c:in>c:out", 0) <= 5
    # без c потік обмежено s→a→b→t (12); з c ≤ 5 через c: s→c:in 5 → ... ; разом 17
    assert t.result["max_flow"] == 17


def test_vertex_cap_large_changes_nothing():
    assert a15(vertex_caps="c:100, d:100").result["max_flow"] == G.MAX_FLOW


def test_split_without_step():
    t = a15(vertex_caps="c:5", split_as_step=False)
    assert t.frames()[0]["caption"]["title"] == "Початкова мережа"
    assert any("розщеплено" in n["text"] for n in t.frames()[0].get("notes", []))
    assert t.result["max_flow"] == 17


def test_cap_on_source_is_error():
    with pytest.raises(Problem, match="джерело або стік"):
        a15(vertex_caps="s:5")


def test_cap_bad_vertex_is_error():
    with pytest.raises(Problem, match="вершини z немає"):
        a15(vertex_caps="z:5")
