"""A7 Йєн: точки розгалуження, корені, прибрані дуги й кандидати — як на лк07-10 с.13 (SPEC §A7)."""
import pytest
from smgn.api import run_trace
from smgn.algo.base import Problem
from smgn.examples import EXAMPLES
from views import find_panel, list_texts
from golden import a07_yen as G

COL = {1: "path", 2: "path2", 3: "path3"}


def yen(ex=G.EXAMPLE, **params):
    e = EXAMPLES[ex]
    return run_trace("yen", e["text"], e["format"], e["directed"], {**G.PARAMS, **params})


def edges_with(step, state):
    Gp = find_panel(step["panels"], "G")
    return {eid for eid, e in Gp["edges"].items() if state in e.get("state", [])}


def arcs(path):
    vs = path.split("-")
    return {f"{a}>{b}" for a, b in zip(vs, vs[1:])}


def test_frames_match_slide():
    assert [s["caption"]["title"] for s in yen().frames()] == G.FRAME_TITLES


def test_result():
    r = yen().result["paths"]
    assert [("-".join(p), d) for p, d in r] == G.RESULT


def test_spur_frames():
    fr = {s["caption"]["title"]: s for s in yen().frames()}
    for k, i, R, hidden, S, cand, d in G.SPURS:
        st = fr[f"k={k}, i={i}"]
        Gp = find_panel(st["panels"], "G")
        assert "current" in Gp["vertices"][i]["state"]
        assert edges_with(st, "hidden") == hidden, (k, i)
        assert arcs(R) <= edges_with(st, COL[k - 1])
        txt = st["caption"]["text"]
        assert f"= ({R})" in txt
        if S is None:
            assert "() — шляху" in txt
            assert edges_with(st, COL[k]) == set()
        else:
            assert edges_with(st, COL[k]) == arcs(S), (k, i)
            assert f"({cand}), d={d}" in txt


@pytest.mark.q("Q-11")
def test_b_cleared_each_iteration():
    fr = {s["caption"]["title"]: s for s in yen().frames()}
    assert list_texts(fr["k=3, i=a"], "B") == ["i=a: (a-b-d-f)"]      # a-c-d-e-f з k=2 зник
    assert "B очищено" in fr["A²"]["caption"]["text"]


@pytest.mark.q("Q-11")
def test_standard_b_keeps_candidates():
    t = yen(b_mode="standard")
    assert [("-".join(p), d) for p, d in t.result["paths"]] == G.RESULT
    fr = {s["caption"]["title"]: s for s in t.frames()}
    assert "i=d: (a-c-d-e-f)" in list_texts(fr["k=3, i=e"], "B")


@pytest.mark.q("Q-13")
def test_tie_in_b():
    t = yen()
    ch = [c for c in t.choices if c["point"] == "b_tie"]
    assert ch and ch[0]["picked"] == "(a-b-d-f)"
    t2 = yen(b_ties="fewest_edges")
    assert t2.result["paths"][2] == [["a", "b", "d", "f"], 8]


def test_nested_dijkstra_is_detail_group():
    t = yen()
    nested = [s for s in t.steps if s["group"] and s["group"].startswith("dij")]
    assert nested and all(s["level"] == "detail" for s in nested)
    assert any(find_panel(s["panels"], "dij2.c.T") for s in nested)


def test_hidden_arcs_restored_in_summary():
    fr = {s["caption"]["title"]: s for s in yen().frames()}
    assert edges_with(fr["A³"], "hidden") == set()
    assert arcs("a-c-d-f") <= edges_with(fr["Результат"], "path")


@pytest.mark.q("Q-12")
def test_loop_candidates_rejected_on_undirected():
    e = EXAMPLES["G5"]
    t = run_trace("yen", e["text"], e["format"], e["directed"], {"source": "a", "target": "f", "k": 4})
    for p, _ in t.result["paths"]:
        assert len(set(p)) == len(p)
    t2 = run_trace("yen", e["text"], e["format"], e["directed"],
                   {"source": "a", "target": "f", "k": 4, "root_mode": "remove_vertices"})
    lens = [d for _, d in t2.result["paths"]]
    assert lens == sorted(lens) and lens[0] == 20


def test_fewer_paths_than_k():
    t = run_trace("yen", "a b 1\nb c 1\n", "edges", True, {"source": "a", "target": "c", "k": 3})
    assert len(t.result["paths"]) == 1
    assert "B порожній" in t.frames()[-2]["caption"]["text"]


def test_negative_weight_rejected():
    with pytest.raises(Problem):
        run_trace("yen", "a b -1\nb c 2\n", "edges", True, {"source": "a", "target": "c"})
