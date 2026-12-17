"""Точки входу для JS (воркер) і для тестів: handle(op, json) -> json.

Операції: init, parse, run (ARCHITECTURE §1, протокол воркера).
"""
import json, sys
from . import __version__
from .algo import REGISTRY
from .algo.registry import get
from .algo.base import Problem
from .io.detect import parse as parse_text, FORMATS
from .io.graph_input import to_graph
from .trace import states
from .trace.tracer import Tracer
from .examples import EXAMPLES


def init(_args=None):
    return {"ready": True, "version": __version__, "python": sys.version.split()[0],
            "platform": sys.platform,
            "algorithms": [cls.describe() for cls in REGISTRY.values()],
            "states": states.to_json(), "formats": FORMATS, "examples": EXAMPLES}


def parse(args):
    gi = parse_text(args["text"], args.get("format", "auto"))
    directed = args.get("directed")
    g = to_graph(gi, directed=directed)
    return {"input": gi.to_json(), "graph": g.to_json(), "warnings": g.meta["warnings"]}


def run_trace(algo_id, text, fmt="auto", directed=None, params=None):
    gi = parse_text(text, fmt)
    g = to_graph(gi, directed=directed)
    algo = get(algo_id)
    tr = Tracer()
    tr.warnings.extend(g.meta["warnings"])
    result = algo.run(g.copy(), dict(params or {}), tr)
    meta = algo.meta
    full = algo.resolve_params(g, dict(params or {}))
    return tr.trace({"id": meta.id, "spec": meta.spec, "title": meta.title}, g, full, result)


def run(args):
    t = run_trace(args["algo"], args["text"], args.get("format", "auto"),
                  args.get("directed"), args.get("params"))
    return {"trace": t.to_dict()}


OPS = {"init": init, "parse": parse, "run": run, "echo": lambda a: {"echo": a}}


def handle(op, args_json):
    """Завжди повертає JSON: {"ok": true, ...} або {"ok": false, "error", "kind"}."""
    try:
        if op not in OPS:
            raise ValueError("невідома операція: " + op)
        return json.dumps({"ok": True, **OPS[op](json.loads(args_json))}, ensure_ascii=False)
    except (Problem, ValueError, KeyError, RuntimeError) as e:
        msg = e.args[0] if e.args else str(e)
        return json.dumps({"ok": False, "error": str(msg), "kind": type(e).__name__}, ensure_ascii=False)
