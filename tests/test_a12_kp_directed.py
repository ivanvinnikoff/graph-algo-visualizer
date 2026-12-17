"""A12 модифікований Кайбель–Пейнхардт: M, T, L, H по ітераціях — як на лк07-10 с.32 (SPEC §A12)."""
import pytest
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from views import find_panel
from golden import a12_kp_directed as G


def a12(example=G.EXAMPLE, **params):
    e = EXAMPLES[example]
    base = G.PARAMS if example == G.EXAMPLE else e["params"]["kp_directed"]
    return run_trace("kp_directed", e["text"], e["format"], e["directed"], {**base, **params})


def vars_of(step):
    return {i["name"]: i["value"] for i in find_panel(step["panels"], "vars")["items"]}


def test_frame_titles():
    assert [s["caption"]["title"] for s in a12().frames()] == G.FRAME_TITLES


def test_start():
    v = vars_of(a12().frames()[0])
    assert (v["L"], v["H"], v["|U|"]) == G.START


@pytest.mark.q("Q-19")
def test_iterations_match_slide():
    fr = a12().frames()[1:-1]
    assert len(fr) == len(G.ITERATIONS)
    for st, (M, T, conn, L, H) in zip(fr, G.ITERATIONS):
        Gp = find_panel(st["panels"], "G")
        assert {e for e, d in Gp["edges"].items() if "trial" in d.get("state", [])} == T
        v = vars_of(st)
        assert (v["M"], v["s-t-зв'язний"], v["L"], v["H"]) == (M, "TRUE" if conn else "FALSE", L, H)


def test_final_graph():
    t = a12()
    assert t.result["width"] == G.WIDTH
    Gp = find_panel(t.frames()[-1]["panels"], "G")
    assert set(Gp["edges"]) == G.FINAL_EDGES
    # прибрані назавжди дуги ітерації 1 не малюються вже на кадрі ітерації 2
    assert not {"d>g", "b>c"} & set(find_panel(t.frames()[2]["panels"], "G")["edges"])


def test_text_rule_same_width():
    t = a12(lh_rule="median")
    assert t.result["width"] == G.WIDTH
    assert vars_of(t.frames()[1])["L"] == 4.5


@pytest.mark.parametrize("m", ["lower", "upper"])
def test_other_medians_same_width(m):
    assert a12(median=m).result["width"] == G.WIDTH


@pytest.mark.parametrize("example,target", [("G-W", "g"), ("M1", "8")])
def test_undirected_input_agrees_with_kp_undirected(example, target):
    e = EXAMPLES[example]
    s = e["params"]["kp_directed"]["source"]
    w = run_trace("kp_undirected", e["text"], e["format"], False, {"source": s, "target": target}).result["width"]
    assert a12(example).result["width"] == w


def test_agrees_with_widest_dijkstra_directed():
    e = EXAMPLES[G.EXAMPLE]
    w = run_trace("widest_container", e["text"], e["format"], True, {"source": "a"}).result["width"]["i"]
    assert w == G.WIDTH
