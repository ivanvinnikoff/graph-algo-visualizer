"""A13 перевірка s-t-зв'язності: accessible, last, neighbors — як на лк07-10 с.34 (SPEC §A13)."""
import pytest
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from views import find_panel
from golden import a13_st_connectivity as G


def a13(**params):
    e = EXAMPLES[G.EXAMPLE]
    return run_trace("st_connectivity", e["text"], e["format"], e["directed"], {**G.PARAMS, **params})


def sets(step):
    get = lambda pid: [i["text"] for i in find_panel(step["panels"], pid)["items"]]   # noqa: E731
    return get("nb"), get("last"), get("acc")


def test_frames_count_and_result():
    t = a13()
    assert len(t.frames()) == len(G.FRAMES)
    assert t.result["connected"] is G.CONNECTED


def test_frames_1_to_3_match_slide():
    fr = a13().frames()
    for st, exp in zip(fr[:4], G.FRAMES[:4]):
        assert sets(st) == exp


@pytest.mark.q("Q-20")
def test_frame_4_full_neighbors():
    st = a13().frames()[4]
    nb, _, _ = sets(st)
    assert nb == G.FRAMES[4][0]
    assert [x for x in nb if x != "b"] == G.SLIDE_STEP4        # слайд без b
    assert "TRUE" in st["caption"]["text"]


def test_false_when_unreachable():
    t = a13(source="i", target="a")
    assert t.result["connected"] is False
    assert "FALSE" in t.frames()[-1]["caption"]["text"]


def test_hidden_edges_skipped():
    g = "a b 1\nb c 1\na c 1\n"
    from smgn.io.detect import parse
    from smgn.io.graph_input import to_graph
    from smgn.algo.registry import get
    from smgn.trace.tracer import Tracer
    gr = to_graph(parse(g, "edges"), directed=True)
    gr.edges["a>c"].attrs["hidden"] = True
    tr = Tracer()
    r = get("st_connectivity").run(gr, {"source": "a", "target": "c"}, tr)
    assert r["connected"] and r["iterations"] == 2
    assert "hidden" in tr.steps[0]["panels"][0]["children"][0]["edges"]["a>c"]["state"]
