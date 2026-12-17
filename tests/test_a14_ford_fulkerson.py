"""A14 Форд–Фалкерсон: шляхи, c_min і залишкові мережі — як на лк11-12 с.6–7 (сл.87–88), SPEC §A14."""
import pytest
from smgn.api import run_trace
from smgn.algo.base import Problem
from smgn.examples import EXAMPLES
from views import find_panel, _plain
from golden import a14_ford_fulkerson as G


def a14(**params):
    e = EXAMPLES[G.EXAMPLE]
    return run_trace("ford_fulkerson", e["text"], e["format"], e["directed"], {**G.PARAMS, **params})


def vars_of(step):
    return {i["name"]: i["value"] for i in find_panel(step["panels"], "vars")["items"]}


def edges_with(panel, state):
    return {e for e, d in panel["edges"].items() if state in d.get("state", [])}


def residual(panel):
    """{дуга: c_f} без привидів (зниклих на цьому кроці дуг)."""
    return {e: d["attrs"]["cf"] for e, d in panel["edges"].items() if "removed" not in d.get("state", [])}


def test_example_uses_slide_paths():
    assert EXAMPLES[G.EXAMPLE]["params"]["ford_fulkerson"] == G.PARAMS


def test_frame_titles():
    assert [s["caption"]["title"] for s in a14().frames()] == G.FRAME_TITLES


@pytest.mark.q("Q-22")
def test_iterations_match_slide():
    fr = a14().frames()[1:-1]
    assert len(fr) == len(G.ITERATIONS)
    prev = None
    for k, (st, (path, cmin, thick, after)) in enumerate(zip(fr, G.ITERATIONS), 1):
        It, Gf = find_panel(st["panels"], "It"), find_panel(st["panels"], "Gf")
        assert It["title"] == f"Iteration {k}. c_min={cmin}"
        assert edges_with(It, "augmenting") == {f"{u}>{v}" for u, v in zip(path, path[1:])}
        assert edges_with(It, "bottleneck") == thick
        assert vars_of(st)["c_min"] == cmin
        # «Iteration k» — це G_f до кроку, тобто «Residual network» попереднього кадру
        if prev is not None:
            assert residual(It) == prev
        assert residual(Gf) == after
        # зниклі (насичені) дуги — привиди, змінені — чорні
        assert edges_with(Gf, "removed") == thick
        arcs = set(zip(path, path[1:]))
        assert edges_with(Gf, "examined") == {f"{u}>{v}" for u, v in arcs} | {f"{v}>{u}" for u, v in arcs}
        prev = after


def test_reverse_arcs_solid_as_on_slide_87():
    for st in a14().frames():
        for pid in ("It", "Gf"):
            p = find_panel(st["panels"], pid)
            if p:
                assert not edges_with(p, "reverse")
    t = a14(dash_reverse=True)
    assert edges_with(find_panel(t.frames()[1]["panels"], "Gf"), "reverse") == {"a>s", "b>a", "c>b", "d>c", "t>d"}


def test_final_frame_capacities_minus_residual_equals_flow():
    t = a14()
    last = t.frames()[-1]
    C, R, F = (find_panel(last["panels"], x) for x in ("C", "R", "F"))
    assert (C["title"], R["title"], F["title"]) == ("Network capacities", "Residual capacities", "Network flow")
    assert {e: d["attrs"]["cf"] for e, d in R["edges"].items()} == G.RESIDUAL_CAPACITIES
    assert {e: d["attrs"]["f"] for e, d in F["edges"].items()} == G.FLOW
    assert edges_with(F, "flow") == set(G.FLOW)
    assert t.result["max_flow"] == G.MAX_FLOW and t.result["flows"] == G.FLOW
    assert vars_of(last)["потік"] == G.MAX_FLOW


def test_terminals_black():
    G0 = find_panel(a14().frames()[0]["panels"], "It")
    assert {"source", "terminal"} <= set(G0["vertices"]["s"]["state"])
    assert {"sink", "terminal"} <= set(G0["vertices"]["t"]["state"])


def test_paths_list():
    last = a14().frames()[-2]
    items = find_panel(last["panels"], "P")["items"]
    assert [_plain(i["text"]) for i in items][0] == "1: s,a,b,c,d,t; c_min = 4"
    assert len(items) == 5


def test_no_path_detail_step():
    t = a14()
    st = [s for s in t.steps if s["caption"].get("title") == "Ітерація 6: шляху немає"]
    assert st and st[0]["level"] == "detail"
    It = find_panel(st[0]["panels"], "It")
    assert {v for v, d in It["vertices"].items() if "reached" in d.get("state", [])} == {"s", "a", "c", "d"}


@pytest.mark.parametrize("rule", ["dfs", "bfs"])
def test_other_rules_same_flow(rule):
    t = a14(path_rule=rule)
    assert t.result["max_flow"] == G.MAX_FLOW


def test_dfs_by_name_first_path_matches_slide_then_differs():
    # Q-22: DFS за іменем дає шлях ітерації 1 зі сл.87, а на ітерації 2 — s-a-b-t (на слайді s-a-c-d-b-t)
    paths = a14(path_rule="dfs").result["paths"]
    assert paths[0] == ["s", "a", "b", "c", "d", "t"] and paths[1] == ["s", "a", "b", "t"]


def test_bfs_rule_equals_edmonds_karp():
    e = EXAMPLES[G.EXAMPLE]
    ek = run_trace("edmonds_karp", e["text"], e["format"], True, {"source": "s", "target": "t"})
    assert a14(path_rule="bfs").result["paths"] == ek.result["paths"]


def test_script_bad_path_is_error():
    with pytest.raises(Problem, match="Ітерація 2: у G_f немає дуги"):
        a14(script="s a b c d t; s a b c d t")


def test_script_exhausted_falls_back_to_dfs():
    t = a14(script="s a b c d t")
    assert t.result["max_flow"] == G.MAX_FLOW
    assert any("сценарій шляхів вичерпано" in w for w in t.warnings)


def test_arcs_into_source_ignored():
    t = run_trace("ford_fulkerson", "s a 3\na t 2\na s 5\nt a 1\n", "edges", True,
                  {"source": "s", "target": "t"})
    assert t.result["max_flow"] == 2
    assert any("ігноруються" in w for w in t.warnings)


def test_undirected_edges_split_into_two_arcs():
    t = run_trace("ford_fulkerson", "s a 3\na b 2\nb t 4\ns b 1\n", "edges", False,
                  {"source": "s", "target": "t"})
    assert t.result["max_flow"] == 3
