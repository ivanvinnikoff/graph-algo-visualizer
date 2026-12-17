"""A16 Дініц: рівні G_L, блокуючі потоки, G_f і G (f/c) — як на лк11-12 с.13 (сл.94), SPEC §A16."""
import pytest
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from views import find_panel, _plain, dinic_view
from golden import a16_dinic as G
from test_a14_ford_fulkerson import edges_with, residual, vars_of


def a16(**params):
    e = EXAMPLES[G.EXAMPLE]
    return run_trace("dinic", e["text"], e["format"], e["directed"], {**G.PARAMS, **params})


def labels(panel):
    return {e: _plain(d["label"]) for e, d in panel["edges"].items() if "removed" not in d.get("state", [])}


def test_example_params():
    assert EXAMPLES[G.EXAMPLE]["params"]["dinic"] == G.PARAMS


def test_frame_titles():
    assert [s["caption"]["title"] for s in a16().frames()] == G.FRAME_TITLES


def test_detail_step_after_each_blocking_flow():
    t = a16()
    det = [s["caption"]["title"] for s in t.steps if s["level"] == "detail"]
    assert det == ["Фаза 1: блокуючий потік", "Фаза 2: блокуючий потік"]


def test_three_graphs_like_slide():
    st = a16().frames()[0]
    ids = [find_panel(st["panels"], x)["title"] for x in ("G", "Gf", "GL")]
    assert ids == ["Transport network, G", "Residual network, G_f", "Level graph, G_L"]
    Gp = find_panel(st["panels"], "G")
    assert labels(Gp) == {e: "0/" + c.split("/")[1] for e, c in G.NETWORK_FLOW.items()}


@pytest.mark.q("Q-25")
def test_dinic_view_matches_slide():
    view, flow = dinic_view(a16())
    assert flow == G.MAX_FLOW
    want = [(k, lv, [(p, f) for p, f in paths]) for k, (lv, _, _, paths) in enumerate(G.PHASES, 1)]
    want.append((3, G.LAST_LEVELS, []))
    assert view == want


def test_level_graph_per_phase():
    t = a16()
    starts = [s for s in t.frames() if s["caption"]["title"].endswith(": G_L")]
    assert len(starts) == len(G.PHASES)
    for st, (lv, arcs, dead, _) in zip(starts, G.PHASES):
        GL = find_panel(st["panels"], "GL")
        assert set(GL["edges"]) == arcs
        assert {v: int(_plain(d["label"])) for v, d in GL["vertices"].items()} == lv
        assert {v for v, d in GL["vertices"].items() if "dead_end" in d.get("state", [])} == dead
        # ім'я вершини — у підказці, бо підпис — рівень
        assert GL["vertices"]["a"]["tip"].startswith("a")


@pytest.mark.q("Q-25")
def test_residual_and_ghosts_after_each_path():
    t = a16()
    pf = [s for s in t.frames() if "c_min" in s["caption"]["title"]]
    assert len(pf) == len(G.AFTER_PATH)
    flat = [pc for (_, _, _, paths) in G.PHASES for pc in paths]
    for st, (after, sat), (path, f) in zip(pf, G.AFTER_PATH, flat):
        Gf, GL = find_panel(st["panels"], "Gf"), find_panel(st["panels"], "GL")
        arcs = {f"{u}>{v}" for u, v in zip(path, path[1:])}
        assert residual(Gf) == after
        assert edges_with(Gf, "removed") == sat
        assert edges_with(GL, "removed") == sat          # насичена дуга вилучається і з G_L
        assert edges_with(GL, "augmenting") == arcs
        assert vars_of(st)["c_min"] == f
        # штучні дуги на сл.94 суцільні
        assert not edges_with(Gf, "reverse")


def test_network_at_phase2_start():
    st = [s for s in a16().frames() if s["caption"]["title"] == "Фаза 2: G_L"][0]
    assert labels(find_panel(st["panels"], "G")) == G.G_PHASE2
    assert residual(find_panel(st["panels"], "Gf")) == G.AFTER_PATH[1][0]


def test_disconnected_frame():
    st = a16().frames()[-2]
    GL = find_panel(st["panels"], "GL")
    assert _plain(GL["vertices"]["t"]["label"]) == "∞"
    assert "dim" in GL["vertices"]["t"]["state"] and "dim" in GL["vertices"]["b"]["state"]
    assert not any(e for e in GL["edges"] if e.endswith(">t"))


def test_network_flow_frame():
    t = a16()
    F = find_panel(t.frames()[-1]["panels"], "F")
    assert labels(F) == G.NETWORK_FLOW
    assert edges_with(F, "flow") == G.FLOW_EDGES
    assert t.result["max_flow"] == G.MAX_FLOW


def test_dash_reverse_option():
    st = [s for s in a16(dash_reverse=True).frames() if "c_min" in s["caption"]["title"]][0]
    assert edges_with(find_panel(st["panels"], "Gf"), "reverse") == {"a>s", "b>a", "t>b"}


def test_input_order_same_on_example():
    assert a16(vertex_order="input").result["paths"] == a16().result["paths"]


def test_lab5_network1_variant1():
    e = EXAMPLES["M5-1"]
    r = run_trace("dinic", e["text"], e["format"], e["directed"], e["params"]["dinic"]).result
    assert r["max_flow"] == 95
