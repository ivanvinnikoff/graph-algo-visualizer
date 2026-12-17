"""A8 найширші шляхи, контейнерна черга: кадри, черга, стеки комірок — як на лк07-10 с.19 (SPEC §A8)."""
import pytest
from smgn.api import run_trace
from smgn.algo.base import Problem
from smgn.examples import EXAMPLES
from views import find_panel, list_texts, cell_value, _plain
from golden import a08_widest as G


def a8(ex=G.EXAMPLE, **params):
    e = EXAMPLES[ex]
    return run_trace("widest_container", e["text"], e["format"], e["directed"], {**G.PARAMS, **params})


def cells(step):
    """{індекс: [вершини, верх першим]}, затінена комірка."""
    C = find_panel(step["panels"], "C")
    stack_rows = [r for r in C["rows"] if cell_value(r[0]) in ("stack", "vector", "")]
    out, shaded = {}, None
    for j in range(1, len(C["columns"])):
        col = [cell_value(r[j]) for r in stack_rows if cell_value(r[j]) is not None]
        if col:
            out[j] = col
        c = stack_rows[0][j]
        if isinstance(c, dict) and "current" in c.get("state", []):
            shaded = j
    return out, shaded


def view(trace):
    res = []
    for s in trace.frames()[:-1]:
        Gp = find_panel(s["panels"], "G")
        cur = [v for v, d in Gp["vertices"].items() if "current" in d.get("state", [])]
        badges = {v: _plain(d["badge"]) for v, d in Gp["vertices"].items()
                  if d.get("badge") is not None and (not res or "changed" in str(d["badge"]) or v == "a")}
        cs, sh = cells(s)
        res.append((cur[0] if cur else None, badges, list_texts(s, "Q"), cs, sh))
    return res


def test_sorted_edges_row():
    s = a8().frames()[0]
    C = find_panel(s["panels"], "C")
    assert [cell_value(c) for c in C["rows"][0][1:]] == G.SORTED
    assert [cell_value(c) for c in C["rows"][1][1:]] == G.WEIGHTS


def test_frames_match_slide():
    got = view(a8())
    assert len(got) == len(G.FRAMES)
    for i, (g, (u, upd, q, cs, sh)) in enumerate(zip(got, G.FRAMES)):
        assert g[0] == u, i
        for v, lab in upd.items():
            assert g[1].get(v) == lab, (i, v)
        assert g[2] == q, i
        assert g[3] == cs, i
        assert g[4] == sh, i


def test_states_like_slide():
    fr = a8().frames()
    Gp = find_panel(fr[1]["panels"], "G")
    st = {v: d["state"] for v, d in Gp["vertices"].items()}
    assert "settled" in st["a"] and "final" in st["a"]
    assert all("queued" in st[v] for v in "bcd")
    assert all("unvisited" in st[v] for v in "efg")
    relaxed = {e for e, d in Gp["edges"].items() if "relaxed" in d.get("state", [])}
    assert relaxed == {"a-b", "a-c", "a-d"}


def test_result():
    assert {v: w for v, w in a8().result["width"].items() if w is not None} == G.WIDTH


@pytest.mark.q("Q-14")
def test_source_label_param():
    s = a8().frames()[1]
    assert _plain(find_panel(s["panels"], "G")["vertices"]["a"]["badge"]) == "0"
    s = a8(source_label="inf").frames()[1]
    assert _plain(find_panel(s["panels"], "G")["vertices"]["a"]["badge"]) == "∞"


def test_vector_cells_same_result():
    t = a8(cell="vector")
    assert {v: w for v, w in t.result["width"].items() if w is not None} == G.WIDTH
    order = [view_u for view_u, *_ in view(t)][1:]
    assert order == ["a", "d", "c", "f", "e", "g", "b"]       # вектор: e доданий раніше за g


def test_detail_steps_per_edge():
    t = a8()
    det = [s["caption"]["title"] for s in t.steps if s["level"] == "detail"]
    assert "Крок 3: ребро c–b" in det
    txt = next(s["caption"]["text"] for s in t.steps if s["caption"].get("title") == "Крок 3: ребро c–b")
    assert "min(29, 3) = 3 ≤ 11" in txt


def test_rejects_nonpositive():
    with pytest.raises(Problem):
        run_trace("widest_container", "a b 0\nb c 2\n", "edges", False, {"source": "a"})


def test_directed_uses_out_arcs():
    t = run_trace("widest_container", "a b 5\nc a 9\nb c 3\n", "edges", True, {"source": "a"})
    assert t.result["width"] == {"a": None, "b": 5, "c": 3}


@pytest.mark.q("Q-31")
def test_result_frame_shows_prev_tree():
    last = a8().frames()[-1]
    Gp = find_panel(last["panels"], "G")
    tree = {e for e, d in Gp["edges"].items() if "tree" in d.get("state", [])}
    assert tree == {"a-d", "c-d", "c-f", "e-f", "f-g", "b-e"}
