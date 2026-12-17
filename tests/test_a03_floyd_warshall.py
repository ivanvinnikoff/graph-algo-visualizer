"""A3 Флойд–Уоршелл: L⁽⁰⁾…L⁽⁴⁾ і підписи кадрів збігаються з лк01-06 с.41–42 (SPEC §A3)."""
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from views import fw_view, matrix_cells, find_panel
from golden import a03_floyd_warshall as G


def fw(params=None, ex=G.EXAMPLE):
    e = EXAMPLES[ex]
    return run_trace("floyd_warshall", e["text"], e["format"], e["directed"], params or {})


def test_frames_match_lecture():
    assert fw_view(fw()) == G.FRAMES


def test_captions_list_new_paths():
    for s in fw().frames():
        for p in G.PATHS.get(s["caption"]["title"], []):
            assert p in s["caption"]["text"], (s["caption"]["title"], p)


def test_prev_matrix_reconstructs_paths():
    t = fw()
    assert t.result["paths"]["1>3"] == ["1", "2", "4", "3"]
    assert t.result["paths"]["3>1"] == ["3", "2", "4", "1"]
    P = matrix_cells(t.frames()[-1], "P")
    assert P[0][0] == "1" and P[0][2] == "4"         # prev[1][1]=1, prev[1][3]=4


def test_without_prev_panel():
    s = fw({"show_prev": False}).frames()[-1]
    assert find_panel(s["panels"], "P") is None


def test_negative_cycle_stops():
    t = run_trace("floyd_warshall", "a b 1\nb a -2\n", "edges", True, {})
    assert t.result["negative_cycle"] is True
    assert "від'ємної ваги" in t.frames()[-1]["caption"]["text"]


def test_matches_matrix_mult_on_clrs5():
    e = EXAMPLES["G-CLRS-5"]
    a = run_trace("floyd_warshall", e["text"], e["format"], e["directed"], {})
    b = run_trace("matrix_mult", e["text"], e["format"], e["directed"], {})
    assert a.result["matrix"]["cells"] == b.result["matrix"]["cells"]
