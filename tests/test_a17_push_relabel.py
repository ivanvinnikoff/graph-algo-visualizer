"""A17 базовий push-relabel: кадри сл.103 (G-Flow), фінал сл.104, M5-1. SPEC §A17."""
import pytest
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from smgn.algo.base import Problem
from views import find_panel, _plain
from golden import a17_push_relabel as G


def run(algo="push_relabel", example=G.EXAMPLE, **params):
    e = EXAMPLES[example]
    base = G.PARAMS if (algo == "push_relabel" and example == G.EXAMPLE) else {"source": "s", "target": "t"}
    return run_trace(algo, e["text"], e["format"], e["directed"], {**base, **params})


def gf_state(step):
    Gf = find_panel(step["panels"], "Gf")
    h = {v: d["attrs"]["h"] for v, d in Gf["vertices"].items()}
    e = {v: d["attrs"]["e"] for v, d in Gf["vertices"].items() if v not in ("s", "t")}
    cf = {k: d["attrs"]["cf"] for k, d in Gf["edges"].items() if "removed" not in d.get("state", [])}
    return Gf, h, e, cf


def test_example_params():
    assert EXAMPLES[G.EXAMPLE]["params"]["push_relabel"] == G.PARAMS


def test_panels_like_slide():
    st = run().frames()[0]
    assert find_panel(st["panels"], "G")["title"] == "Transport network, G"
    assert find_panel(st["panels"], "Gf")["title"] == "Residual capacities"
    assert {k: int(_plain(d["label"])) for k, d in find_panel(st["panels"], "G")["edges"].items()} == G.CF0


@pytest.mark.q("Q-27")
def test_frames_match_slide_103():
    frames = run().frames()
    want = G.states()
    for st, (title, h, e, cf) in zip(frames, want):
        assert st["caption"]["title"] == title
        _, hh, ee, cc = gf_state(st)
        assert hh == h, title
        assert ee == e, title
        assert cc == cf, title


def test_frame_marks_like_slide():
    """Переповнені — overflow (синя заливка), решта — idle (біла); змінена висота і змінені дуги підсвічено."""
    fr = run().frames()
    Gf, *_ = gf_state(fr[1])                      # Relabel a; Push ab, Push ac
    st = {v: d.get("state", []) for v, d in Gf["vertices"].items()}
    assert "idle" in st["a"] and "overflow" in st["b"] and "overflow" in st["c"] and "idle" in st["d"]
    assert "terminal" in st["s"] and "terminal" in st["t"] and "current" in st["a"]
    badge = Gf["vertices"]["a"]["badge"]
    assert badge[0] == {"text": "h=1", "state": ["changed"]} and _plain(badge) == "h=1, e=0"
    ex = {k for k, d in Gf["edges"].items() if "examined" in d.get("state", [])}
    assert ex == {"a>b", "b>a", "a>c", "c>a"}
    assert "removed" in Gf["edges"]["a>b"]["state"]       # насичена дуга — привид
    assert "c>a" in Gf["edges"] and _plain(Gf["edges"]["c>a"]["label"]) == "8"


def test_detail_steps_one_per_operation():
    t = run()
    first = [s["caption"]["title"] for s in t.steps[1:4]]
    assert first == ["1. Relabel a", "1. Push ab", "1. Relabel a; Push ab, Push ac"]
    assert [s["level"] for s in t.steps[1:4]] == ["detail", "detail", "frame"]


def test_final_flow_like_slide_104():
    t = run()
    assert t.result["max_flow"] == G.MAX_FLOW
    assert t.result["flows"] == G.FLOWS
    last = t.frames()[-1]
    assert last["caption"]["title"] == "Network flow"
    F = find_panel(last["panels"], "F")
    assert {k: int(_plain(d["label"])) for k, d in F["edges"].items()} == G.FLOWS
    assert all("flow" in d["state"] for d in F["edges"].values())


@pytest.mark.q("Q-27")
def test_counters_close_to_lecture():
    """Лічильники рахуються за правилами; лекція наводить 6 / 15 / 16 для свого (невідомого) порядку."""
    c = run().result["counts"]
    assert c["saturating"] + c["nonsaturating"] + c["relabels"] == len(run().result["ops"])
    assert abs(c["relabels"] - G.LECTURE_COUNTS["relabels"]) <= 2
    assert c["nonsaturating"] == G.LECTURE_COUNTS["nonsaturating"]


def test_fifo_default_reaches_same_flow():
    t = run(pr_rule="fifo", script="")
    assert t.result["max_flow"] == 23 and t.result["flows"] == G.FLOWS
    # FIFO: після a — c (обидві переповнені після насичення дуг з s), далі b, d
    assert [v for v, _ in t.result["passes"][:4]] == ["a", "c", "b", "d"]


def test_script_exhausted_falls_back_to_fifo():
    t = run()
    assert any("сценарій вершин вичерпано" in w for w in t.warnings)
    assert [v for v, _ in t.result["passes"][:8]] == G.SCRIPT.split()


def test_script_rejects_not_overflowing_vertex():
    with pytest.raises(Problem, match="прохід 2: вершина d не переповнена"):
        run(script="a d")


@pytest.mark.parametrize("algo", ["push_relabel", "relabel_to_front", "highest_label"])
def test_m5_1_flow_95(algo):
    assert run(algo, "M5-1").result["max_flow"] == 95


@pytest.mark.parametrize("algo", ["push_relabel", "relabel_to_front", "highest_label"])
def test_heights_properties_every_step(algo):
    """Властивості сл.105: h(s)=V, h(t)=0, висоти не спадають, h<2V, для дуг G_f h_u ≤ h_v + 1."""
    t = run(algo, "M5-1")
    V = 9
    prev = None
    for st in t.steps:
        if find_panel(st["panels"], "Gf") is None:
            continue
        _, h, e, cf = gf_state(st)
        assert h["s"] == V and h["t"] == 0
        assert all(x < 2 * V for x in h.values())
        assert all(x >= 0 for x in e.values())
        for k in cf:
            u, v = k.split(">")
            assert h[u] <= h[v] + 1, (st["caption"]["title"], k)
        if prev:
            assert all(h[v] >= prev[v] for v in h)
        prev = h
