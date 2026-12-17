"""A8, A9, A10 на випадкових графах (фіксоване зерно) дають ту саму ширину, що й перебір Беллмана–Форда з {max, min}."""
import random
import pytest
from smgn.api import run_trace


def brute(n, edges, directed, s):
    INF = float("inf")
    w = {v: None for v in range(n)}
    w[s] = INF
    for _ in range(n):
        for u, v, c in edges:
            for a, b in ([(u, v)] if directed else [(u, v), (v, u)]):
                if w[a] is not None:
                    x = min(w[a], c)
                    if w[b] is None or x > w[b]:
                        w[b] = x
    return {str(v + 1): (None if v == s else w[v]) for v in range(n)}


def cases():
    rnd = random.Random(7)
    for k in range(40):
        n = rnd.randint(2, 9)
        directed = k % 3 == 0
        edges, seen = [], set()
        for _ in range(rnd.randint(1, 2 * n)):
            u, v = rnd.sample(range(n), 2)
            key = (u, v) if directed else tuple(sorted((u, v)))
            if key in seen:
                continue
            seen.add(key)
            edges.append((u, v, rnd.choice([rnd.randint(1, 9), rnd.randint(1, 120)])))
        yield k, n, edges, directed


@pytest.mark.parametrize("algo,params", [("widest_container", {}), ("widest_container", {"cell": "vector"}),
                                         ("widest_binheap", {}), ("widest_binheap", {"update": "lazy"}),
                                         ("widest_buckets", {}), ("widest_buckets", {"split": "median", "s_schedule": "2"})])
def test_random_graphs(algo, params):
    for k, n, edges, directed in cases():
        M = [[0] * n for _ in range(n)]
        for u, v, c in edges:
            M[u][v] = c
            if not directed:
                M[v][u] = c
        text = "".join(" ".join(map(str, r)) + "\n" for r in M)
        try:
            t = run_trace(algo, text, "matrix", directed, {"source": "1", **params})
        except Exception as e:      # noqa
            raise AssertionError(f"випадок {k}: {e}")
        got = {v: w for v, w in t.result["width"].items()}
        want = {v: w for v, w in brute(n, edges, directed, 0).items() if v in got}
        assert got == want, (k, edges)
