"""Реєстр алгоритмів (Registry, ARCHITECTURE §3.2)."""
REGISTRY = {}


def register(cls):
    if cls.meta.id in REGISTRY:
        raise ValueError(f"алгоритм {cls.meta.id} уже зареєстровано")
    REGISTRY[cls.meta.id] = cls
    return cls


def get(algo_id):
    if algo_id not in REGISTRY:
        raise KeyError(f"невідомий алгоритм: {algo_id}")
    return REGISTRY[algo_id]()
