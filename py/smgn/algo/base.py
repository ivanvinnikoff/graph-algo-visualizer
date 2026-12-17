"""Інтерфейс алгоритму (Strategy), метадані й схема параметрів (ARCHITECTURE §3.1, §3.3)."""
from dataclasses import dataclass, field, asdict


@dataclass
class Param:
    key: str
    type: str                     # int|float|bool|text|enum|vertex|rule|…
    label: str
    default: object = None
    options: list = None          # для enum / rule: [{"value", "label"}]
    optional: bool = False
    lecture_default: bool = True
    question: str = None
    help: str = None

    def to_json(self):
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class ChoicePoint:
    id: str
    title: str
    rules: list
    default: str
    question: str = None


@dataclass
class AlgoMeta:
    id: str
    spec: str
    title: str
    lab: int
    lecture: str
    requires: dict = field(default_factory=dict)
    variants: list = None
    uses: list = None
    example: str = None


class Problem(Exception):
    """Вхід не підходить алгоритму (наприклад, від'ємні ваги для Дейкстри)."""


class Algorithm:
    meta: AlgoMeta
    params: list = []
    choice_points: list = []

    def validate(self, graph, params):
        return []

    def run(self, graph, params, tracer):
        raise NotImplementedError

    def resolve_params(self, graph, params):
        """Підставляє значення за замовчуванням; vertex без значення -> перша вершина."""
        out = {}
        for p in self.params:
            v = params.get(p.key, p.default)
            if p.type == "vertex":
                if v in (None, "") and not p.optional:
                    v = graph.meta.get("source_hint") or next(iter(graph.vertices), None)
                if v not in (None, "") and str(v) not in graph.vertices:
                    raise Problem(f"{p.label}: вершини {v} немає в графі")
                v = None if v in (None, "") else str(v)
            out[p.key] = v
        return out

    @classmethod
    def describe(cls):
        m = asdict(cls.meta)
        m["params"] = [p.to_json() for p in cls.params]
        m["choice_points"] = [asdict(c) for c in cls.choice_points]
        return m
