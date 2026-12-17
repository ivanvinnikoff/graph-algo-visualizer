"""A11, A12 на випадкових графах (фіксоване зерно) дають ту саму ширину s-t, що й перебір {max, min}."""
import random
import pytest
from smgn.api import run_trace
from test_widest_random import brute


def cases():
    rnd = random.Random(11)
    for k in range(60):
        n = rnd.randint(2, 9)
        directed = k % 2 == 0
        edges, seen = [], set()
        for _ in range(rnd.randint(1, 3 * n)):
            u, v = rnd.sample(range(n), 2)
            key = (u, v) if directed else tuple(sorted((u, v)))
            if key in seen:
                continue
            seen.add(key)
            edges.append((u, v, rnd.choice([rnd.randint(1, 9), rnd.randint(1, 4), rnd.randint(1, 120)])))
        yield k, n, edges, directed


@pytest.mark.parametrize("algo,params,only_undirected", [
    ("kp_undirected", {}, True), ("kp_undirected", {"thin_rule": "value"}, True),
    ("kp_undirected", {"drop_isolated": True}, True),
    ("kp_directed", {}, False), ("kp_directed", {"lh_rule": "median"}, False),
    ("kp_directed", {"median": "lower"}, False), ("kp_directed", {"median": "upper", "lh_rule": "median"}, False)])
def test_random_graphs(algo, params, only_undirected):
    checked = 0
    for k, n, edges, directed in cases():
        if only_undirected and directed:
            continue
        text = "".join(f"{u + 1} {v + 1} {c}\n" for u, v, c in edges)
        used = sorted({x for u, v, _ in edges for x in (u, v)})
        s, t = str(used[0] + 1), str(used[-1] + 1)
        exp = brute(n, edges, directed, used[0])[t]
        got = run_trace(algo, text, "edges", directed, {"source": s, "target": t, **params}).result["width"]
        assert got == exp, (k, text, s, t)
        checked += 1
    assert checked >= 25
