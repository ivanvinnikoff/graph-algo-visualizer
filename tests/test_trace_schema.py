"""Кожен знімок еталонних трас проходить JSON Schema; materialize і JSON round-trip (ARCHITECTURE §7.2)."""
import json, os
import pytest
import jsonschema
from smgn.api import run_trace, handle
from smgn.examples import EXAMPLES
from smgn.trace import states
from smgn.trace.trace import Trace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA_PATH = os.path.join(ROOT, "py", "smgn", "trace", "schema", "step.schema.json")


@pytest.fixture(scope="module")
def validator():
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        schema = json.load(f)
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema)


def traces():
    for name, ex in EXAMPLES.items():
        for algo, params in ex["params"].items():
            yield f"{name}/{algo}", run_trace(algo, ex["text"], ex["format"], ex["directed"], params)


@pytest.mark.parametrize("name,trace", list(traces()))
def test_every_step_valid(validator, name, trace):
    for i in range(len(trace)):
        errors = sorted(validator.iter_errors(trace.materialize(i)), key=str)
        assert not errors, f"{name} крок {i}: {errors[0].message}"


@pytest.mark.parametrize("name,trace", list(traces()))
def test_steps_numbered_and_materialize(name, trace):
    assert [s["i"] for s in trace.steps] == list(range(len(trace)))
    assert trace.materialize(3) == trace.steps[3]
    assert trace.materialize(3) is not trace.steps[3]


def test_json_round_trip():
    ex = EXAMPLES["G5"]
    t = run_trace("dijkstra", ex["text"], ex["format"], ex["directed"], {"source": "a"})
    d = json.loads(t.to_json())
    assert d["format"] == "smgn-trace" and d["version"] == 1
    t2 = Trace.from_dict(d)
    assert t2.to_dict() == d


def test_schema_enums_match_states_vocabulary():
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        defs = json.load(f)["$defs"]
    assert defs["vertexState"]["enum"] == states.VERTEX
    assert defs["edgeState"]["enum"] == states.EDGE
    assert defs["cellState"]["enum"] == states.CELL
    assert defs["itemState"]["enum"] == states.ITEM
    assert defs["textState"]["enum"] == states.TEXT


def test_theme_has_style_for_every_state():
    path = os.path.join(ROOT, "app", "theme", "lecture.json")
    with open(path, encoding="utf-8") as f:
        theme = json.load(f)
    for kind in ("vertex", "edge", "cell", "item", "text"):
        missing = [s for s in states.ALL[kind] if s not in theme[kind]]
        assert not missing, f"тема lecture: немає стилю {kind}: {missing}"


def test_api_errors_are_json():
    r = json.loads(handle("run", json.dumps({"algo": "dijkstra", "text": "a b -1", "format": "edges",
                                             "directed": True, "params": {"source": "a"}})))
    assert r["ok"] is False and "від'ємна" in r["error"]
    r = json.loads(handle("init", "{}"))
    assert r["ok"] and r["algorithms"][0]["id"] == "dijkstra"
