"""A6 k найкоротших (модифікована Дейкстра): кадри збігаються з лк07-10 с.3–4, 7 (SPEC §A6)."""
import pytest
from smgn.api import run_trace
from smgn.algo.base import Problem
from smgn.examples import EXAMPLES
from views import k_view, find_panel, cell_value
from golden import a06_k_shortest as G


def ks(ex=G.EXAMPLE, **params):
    e = EXAMPLES[ex]
    return run_trace("k_shortest", e["text"], e["format"], e["directed"], {**G.PARAMS, **params})


def test_heap_of_arrays_frames_match_lecture():
    v = k_view(ks())
    frames = v[:-1]                     # останній — «Результат»
    assert len(frames) == len(G.FRAMES)
    for i, ((title, arrs, counts), (want_arrs, want_counts)) in enumerate(zip(frames, G.FRAMES)):
        assert title == f"Кадр {i + 1}"
        assert arrs == want_arrs, f"кадр {i + 1} (лекція {G.LECTURE_NO[i]})"
        assert counts == want_counts, f"кадр {i + 1}"


def test_result_matches_lecture():
    t = ks()
    paths = {v: [f"{''.join(p)} {L}" for p, L in lst] for v, lst in t.result["paths"].items()}
    assert paths == G.RESULT
    last = t.frames()[-1]
    P = find_panel(last["panels"], "P")
    table = {r[0]: [cell_value(c) for c in r[1:]] for r in P["rows"]}
    assert table == G.RESULT


@pytest.mark.q("Q-10")
def test_element_heap_matches_slide_without_adf():
    v = k_view(ks(queue="elements"))
    got = [", ".join(arr) for _, arr, _ in v[:len(G.ELEMENT_FRAMES)]]
    assert got == G.ELEMENT_FRAMES
    t = ks(queue="elements")
    assert any(n["q"] == "Q-10" for s in t.steps for n in s.get("notes", []))
    paths = {v: [f"{''.join(p)} {L}" for p, L in lst] for v, lst in t.result["paths"].items()}
    assert paths == G.RESULT


def test_vertex_colours_follow_count():
    """Блакитна (count=0), зелена (0<count<k), чорна (count=k) — як на сл.50–51."""
    for s in ks().frames():
        Gp = find_panel(s["panels"], "G")
        C = find_panel(s["panels"], "C")
        counts = dict(zip(C["columns"][1:], (cell_value(c) for c in C["rows"][0][1:])))
        for v, d in Gp["vertices"].items():
            st = d["state"]
            want = "final" if counts[v] == 2 else "partial" if counts[v] else "unvisited"
            assert want in st, (s["caption"]["title"], v, st)


@pytest.mark.q("Q-09")
def test_dead_edges_incident_to_count_k():
    f1 = ks().frames()[0]
    Gp = find_panel(f1["panels"], "G")
    dead = {eid for eid, e in Gp["edges"].items() if "dead" in e.get("state", [])}
    assert dead == {"a-b", "a-c", "a-d"}           # сл.50, кадр 1: пунктир від a
    f4 = ks().frames()[3]                           # abc вилучено, count[c]=2
    Gp = find_panel(f4["panels"], "G")
    dead = {eid for eid, e in Gp["edges"].items() if "dead" in e.get("state", [])}
    assert dead == {"a-b", "a-c", "a-d", "b-c", "c-d", "c-e"}


def test_loop_path_marked():
    f4 = ks().frames()[3]
    H = find_panel(f4["panels"], "H")
    loops = [cell_value(c) for r in H["rows"] for c in r[1:]
             if isinstance(c, dict) and "loop" in c.get("state", [])]
    assert loops == ["abcb 21"]


def test_eviction_and_rejection_in_captions():
    fr = ks().frames()
    assert "Витіснено назавжди: ad 14" in fr[3]["caption"]["text"]
    assert "Відкинуто: abce 22" in fr[3]["caption"]["text"]
    assert "Відкинуто: abeb 31, abef 22" in fr[6]["caption"]["text"]


@pytest.mark.q("Q-08")
def test_stop_at_target():
    t = ks(target="d", stop_at_target=True)
    titles = [s["caption"]["title"] for s in t.frames()]
    assert titles[-2] == "Кадр 6" and "Зупинка" in t.frames()[-2]["caption"]["text"]
    assert t.result["count"]["d"] == 2


def test_k1_equals_dijkstra():
    e = EXAMPLES["G5"]
    t = ks(k=1)
    d = run_trace("dijkstra", e["text"], e["format"], e["directed"], {"source": "a"}).result["dist"]
    assert {v: lst[0][1] for v, lst in t.result["paths"].items()} == {v: x for v, x in d.items() if v != "a"}


def test_k3_paths_sorted_and_distinct():
    t = ks(k=3)
    for v, lst in t.result["paths"].items():
        lens = [L for _, L in lst]
        assert lens == sorted(lens) and len(lst) == 3
        assert len({tuple(p) for p, _ in lst}) == 3


def test_negative_weight_rejected():
    with pytest.raises(Problem):
        run_trace("k_shortest", "a b -1\nb c 2\n", "edges", True, {"source": "a"})
