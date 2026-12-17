"""Перехресні перевірки потоків на випадкових мережах (ARCHITECTURE §7.2, test_invariants):
A14 (DFS, BFS) = A15 = A16 = A17 = A18 = A19 = мінімальний розріз перебором; 0 ≤ f ≤ c і збереження потоку у вершинах;
обмеження вершини = розріз перебором на розщепленій вручну мережі."""
import itertools, random
import pytest
from smgn.api import run_trace


def random_net(rnd, n):
    names = ["s"] + [str(i) for i in range(1, n - 1)] + ["t"]
    arcs = {("s", names[1]): rnd.randint(1, 9), (names[-2], "t"): rnd.randint(1, 9)}
    for u in names[:-1]:
        for v in names[1:]:
            if u != v and rnd.random() < 0.45:
                arcs[(u, v)] = rnd.randint(1, 9)
    return names, arcs


def text(arcs):
    return "".join(f"{u} {v} {c}\n" for (u, v), c in arcs.items())


def min_cut(names, arcs, s="s", t="t"):
    mid = [v for v in names if v not in (s, t)]
    best = None
    for r in range(len(mid) + 1):
        for S in itertools.combinations(mid, r):
            S = set(S) | {s}
            c = sum(cap for (u, v), cap in arcs.items() if u in S and v not in S)
            best = c if best is None else min(best, c)
    return best


CASES = [random_net(random.Random(seed), random.Random(seed).randint(4, 7)) for seed in range(40)]


@pytest.mark.parametrize("names,arcs", CASES)
def test_all_agree_with_min_cut(names, arcs):
    want = min_cut(names, arcs)
    p = {"source": "s", "target": "t"}
    res = [run_trace("ford_fulkerson", text(arcs), "edges", True, {**p, "path_rule": r}).result
           for r in ("dfs", "bfs")] + [run_trace(a, text(arcs), "edges", True, p).result
                                       for a in ("edmonds_karp", "dinic", "push_relabel", "relabel_to_front",
                                                 "highest_label")]
    for r in res:
        assert r["max_flow"] == want
        f = r["flows"]
        for a, x in f.items():
            u, v = a.split(">")
            assert 0 < x <= arcs[(u, v)]
        for v in names[1:-1]:
            inflow = sum(x for a, x in f.items() if a.split(">")[1] == v)
            out = sum(x for a, x in f.items() if a.split(">")[0] == v)
            assert inflow == out


@pytest.mark.parametrize("names,arcs", CASES[:20])
def test_vertex_cap_agrees_with_manual_split(names, arcs):
    v, cap = names[1], 3
    split = {}
    for (a, b), c in arcs.items():
        split[(f"{a}:out" if a == v else a, f"{b}:in" if b == v else b)] = c
    split[(f"{v}:in", f"{v}:out")] = cap
    nn = [x for x in names if x != v] + [f"{v}:in", f"{v}:out"]
    want = min_cut(nn, split)
    r = run_trace("edmonds_karp", text(arcs), "edges", True,
                  {"source": "s", "target": "t", "vertex_caps": f"{v}:{cap}"}).result
    assert r["max_flow"] == want


@pytest.mark.parametrize("names,arcs", CASES)
def test_dinic_phases_grow(names, arcs):
    """Дініц (сл.96): dist(t) у G_L зростає з кожною фазою, фаз не більше V − 1; кожен шлях фази має довжину dist(t)."""
    r = run_trace("dinic", text(arcs), "edges", True, {"source": "s", "target": "t"}).result
    log = [ph for ph in r["phase_log"] if "t" in ph["levels"]]
    d = [ph["levels"]["t"] for ph in log]
    assert d == sorted(set(d)) and len(d) <= len(names) - 1
    for ph in log:
        assert ph["paths"], "фаза без шляхів можлива лише остання"
        for path, f in ph["paths"]:
            assert len(path) - 1 == ph["levels"]["t"] and f > 0


@pytest.mark.parametrize("names,arcs", CASES)
def test_push_relabel_bounds(names, arcs):
    """Сл.105–106: висоти < 2V; relabel ≤ (2V−1)(V−2); насичувальних push ≤ 2VE; передпотік став потоком."""
    V, E = len(names), len(arcs)
    for a in ("push_relabel", "relabel_to_front", "highest_label"):
        r = run_trace(a, text(arcs), "edges", True, {"source": "s", "target": "t"}).result
        assert all(h < 2 * V for h in r["heights"].values())
        assert r["heights"]["s"] == V and r["heights"]["t"] == 0
        assert r["counts"]["relabels"] <= (2 * V - 1) * (V - 2)
        assert r["counts"]["saturating"] <= 2 * V * E
