"""A18 «підняти у голову» і A19 розрядка найвищої вершини. Прикладу в лекції немає (Q-29):
еталон — фінальний потік G-Flow (23, сл.104) і правила алгоритмів (сл.108–112). SPEC §A18, §A19."""
import pytest
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from smgn.algo.base import Problem
from views import find_panel, _plain
from golden import a17_push_relabel as G


def run(algo, example="G-Flow", **params):
    e = EXAMPLES[example]
    return run_trace(algo, e["text"], e["format"], e["directed"], {"source": "s", "target": "t", **params})


@pytest.mark.q("Q-29")
@pytest.mark.parametrize("algo", ["relabel_to_front", "highest_label"])
def test_final_flow_g_flow(algo):
    t = run(algo)
    assert t.result["max_flow"] == G.MAX_FLOW
    assert t.result["flows"] == G.FLOWS
    assert t.frames()[-1]["caption"]["title"] == "Network flow"


@pytest.mark.parametrize("algo", ["relabel_to_front", "highest_label"])
def test_example_params(algo):
    assert EXAMPLES["G-Flow"]["params"][algo] == {"source": "s", "target": "t"}


@pytest.mark.parametrize("algo", ["relabel_to_front", "highest_label"])
def test_only_admissible_operations(algo):
    """Push лише по припустимих дугах (h_u = h_v + 1), relabel — лише без припустимих дуг (сл.108).
    Перевіряємо дрібні кроки: знімок одразу після однієї операції."""
    t = run(algo, "M5-1")
    prev, n = None, 0
    for st in t.steps:
        Gf = find_panel(st["panels"], "Gf")
        if Gf is None:
            continue
        h = {v: d["attrs"]["h"] for v, d in Gf["vertices"].items()}
        op = st["caption"]["title"].split(": ")[-1]
        if st["level"] == "detail" and op.startswith("Push "):
            cur = [v for v, d in Gf["vertices"].items() if "current" in d.get("state", [])][0]
            arc = [k for k, d in Gf["edges"].items() if "examined" in d.get("state", []) and k.startswith(cur + ">")][0]
            v = arc.split(">")[1]
            assert h[cur] == h[v] + 1, st["caption"]["title"]
            n += 1
        if st["level"] == "detail" and op.startswith("Relabel "):
            cur = [v for v, d in Gf["vertices"].items() if "current" in d.get("state", [])][0]
            # до підйому з cur не було припустимих дуг: усі нащадки мали h ≥ h_cur(старе)
            arcs = [k.split(">")[1] for k, d in Gf["edges"].items() if k.startswith(cur + ">")
                    and "removed" not in d.get("state", [])]
            assert all(prev[w] != prev[cur] - 1 for w in arcs), st["caption"]["title"]
            assert h[cur] == min(h[w] for w in arcs) + 1
        prev = h
    assert n > 0


def test_rtf_moves_relabeled_vertex_to_front():
    t = run("relabel_to_front")
    for st in t.frames():
        if "переставлено на голову L" in st["caption"]["text"]:
            L = find_panel(st["panels"], "L")
            cur = [it for it in L["items"]][0]["text"].split(":")[0]
            assert st["caption"]["title"].split(". Розрядка ")[1].startswith(cur)
            assert "current" in L["items"][1].get("state", []) or len(L["items"]) == 1


def test_rtf_initial_order_param():
    t = run("relabel_to_front", initial_order="d c b a")
    assert t.result["max_flow"] == 23
    first = [s for s in t.frames() if "Розрядка" in s["caption"]["title"]][0]
    assert "Розрядка c" in first["caption"]["title"]   # d не переповнена, it іде до c
    with pytest.raises(Problem, match="Початковий список L"):
        run("relabel_to_front", initial_order="a b c")


def test_rtf_discharges_each_vertex_to_zero():
    t = run("relabel_to_front")
    for st in t.frames():
        if "Розрядку" in st["caption"]["text"]:
            Gf = find_panel(st["panels"], "Gf")
            cur = [v for v, d in Gf["vertices"].items() if "current" in d.get("state", [])][0]
            assert Gf["vertices"][cur]["attrs"]["e"] == 0


@pytest.mark.parametrize("tie", ["fifo", "name"])
def test_hl_always_discharges_highest(tie):
    t = run("highest_label", "M5-1", hl_tie=tie)
    assert t.result["max_flow"] == 95
    seen = set()
    for st in t.steps:
        title = st["caption"]["title"]
        if "Розрядка" not in title:
            continue
        k = title.split(".")[0]
        if k in seen:
            continue
        seen.add(k)
        B = find_panel(st["panels"], "B")
        top = B["rows"][0]
        assert isinstance(top[0], dict) and "current" in top[0]["state"], title
    assert len(seen) == len(t.result["discharges"])


def test_hl_bucket_table_rows_sorted_desc():
    t = run("highest_label")
    for st in t.steps:
        B = find_panel(st["panels"], "B")
        if B is None:
            continue
        hs = [r[0]["v"] if isinstance(r[0], dict) else r[0] for r in B["rows"]]
        hs = [h for h in hs if h != "—"]
        assert hs == sorted(hs, reverse=True)
