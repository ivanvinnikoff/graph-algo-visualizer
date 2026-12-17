"""Плагіни-алгоритми. Імпорт модулів реєструє їх у REGISTRY (порядок = порядок у списку UI)."""
from .registry import REGISTRY, register  # noqa: F401
from .shortest import dijkstra, bellman_ford, floyd_warshall, matrix_mult, johnson  # noqa: F401
from .kshortest import k_shortest, yen  # noqa: F401
from .widest import container, buckets, binheap  # noqa: F401
from .stwidest import kp_undirected, kp_directed, st_connectivity  # noqa: F401
from .flow import ford_fulkerson, edmonds_karp, dinic, push_relabel, relabel_to_front, highest_label  # noqa: F401
