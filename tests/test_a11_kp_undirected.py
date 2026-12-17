"""A11 Кайбель–Пейнхардт, неорієнтований: M, тонкі, зв'язність, стягування — як на лк07-10 с.28 (SPEC §A11)."""
import pytest
from smgn.api import run_trace
from smgn.algo.base import Problem
from smgn.examples import EXAMPLES
from views import find_panel, _plain
from golden import a11_kp_undirected as G


def a11(example=G.EXAMPLE, **params):
    e = EXAMPLES[example]
    base = G.PARAMS if example == G.EXAMPLE else e["params"]["kp_undirected"]
    return run_trace("kp_undirected", e["text"], e["format"], e["directed"], {**base, **params})


def graph_after(trace, k):
    """G на першому кроці після ітерації k (без привидів)."""
    nxt = (f"Ітерація {k + 1}", "Результат")
    st = next(s for s in trace.steps if s["caption"].get("title", "").startswith(nxt))
    Gp = find_panel(st["panels"], "G")
    alive = lambda d: "removed" not in d.get("state", [])       # noqa: E731
    return ({v for v, d in Gp["vertices"].items() if alive(d)},
            {e: d["attrs"]["w"] for e, d in Gp["edges"].items() if alive(d)}, Gp)


def test_frame_titles():
    assert [s["caption"]["title"] for s in a11().frames()] == G.FRAME_TITLES


@pytest.mark.q("Q-18")
def test_iterations_match_slide():
    t = a11()
    for k, (M, thin, conn, vs, es) in enumerate(G.ITERATIONS, 1):
        det = next(s for s in t.steps if s["caption"].get("title") == f"Ітерація {k}: M = {M}" and s["level"] == "detail")
        Gp = find_panel(det["panels"], "G")
        assert {e for e, d in Gp["edges"].items() if "thin" in d.get("state", [])} == thin, k
        V = find_panel(det["panels"], "vars")
        assert {i["name"]: i["value"] for i in V["items"]}["M"] == M
        fr = next(s for s in t.frames() if s["caption"].get("title") == f"Ітерація {k}: M = {M}")
        V = find_panel(fr["panels"], "vars")
        assert {i["name"]: i["value"] for i in V["items"]}["s-t-зв'язний"] == ("TRUE" if conn else "FALSE")
        got_vs, got_es, _ = graph_after(t, k)
        assert got_vs == vs and got_es == es, k


def test_merged_vertices_and_result():
    t = a11()
    assert t.result["width"] == G.WIDTH
    _, _, Gp = graph_after(t, len(G.ITERATIONS))
    assert {v: _plain(d.get("label", v)) for v, d in Gp["vertices"].items()} == G.LABELS_AFTER
    assert Gp["vertices"]["m:b,c,e"]["members"] == ["b", "c", "e"]
    assert "merged" in Gp["vertices"]["m:a,d"]["state"] and "source" in Gp["vertices"]["m:a,d"]["state"]
    fin = find_panel(t.frames()[-1]["panels"], "G")
    assert fin["edges"]["f-m:a,d"]["members"] == ["d-f"] and "path" in fin["edges"]["f-m:a,d"]["state"]
    ev = [e for s in t.steps for e in s.get("events", []) if e["op"] == "merge_vertices"]
    assert [e["into"] for e in ev] == ["m:c,e", "m:a,d", "m:b,c,e"]
    assert "Петля (bc 10) зникла" in t.frames()[3]["caption"]["text"]


def test_nested_connectivity_is_detail():
    t = a11()
    sub = [s for s in t.steps if s["caption"].get("title", "").startswith("Перевірка s-t-зв'язності")]
    assert sub and all(s["level"] == "detail" for s in sub)
    assert {s["group"] for s in sub} == {"it1.conn", "it2.conn"}
    # тонкі ребра у вкладеній перевірці — приховані (пунктир), але видно, що вони тонкі
    Gp = find_panel(sub[0]["panels"], "G")
    assert set(Gp["edges"]["a-c"]["state"]) >= {"thin", "hidden"}
    acc = find_panel(sub[-1]["panels"], "it2.conn.acc")
    assert [i["text"] for i in acc["items"]] == ["a", "d"]


def test_value_rule_same_width():
    assert a11(thin_rule="value").result["width"] == G.WIDTH


def test_drop_isolated():
    t = a11(drop_isolated=True)
    assert t.result["width"] == G.WIDTH


def test_rejects_directed_and_same_st():
    e = EXAMPLES["G-KPd"]
    with pytest.raises(Problem):
        run_trace("kp_undirected", e["text"], e["format"], True, {"source": "a", "target": "i"})
    with pytest.raises(Problem):
        a11(target="a")


def test_not_connected():
    t = run_trace("kp_undirected", "a b 3\nc d 4\n", "edges", False, {"source": "a", "target": "d"})
    assert t.result["width"] is None


@pytest.mark.parametrize("example,target", [("G-W", "g"), ("M1", "8")])
def test_agrees_with_widest_dijkstra(example, target):
    e = EXAMPLES[example]
    s = e["params"]["kp_undirected"]["source"]
    w = run_trace("widest_container", e["text"], e["format"], False, {"source": s}).result["width"][target]
    assert a11(example).result["width"] == w
