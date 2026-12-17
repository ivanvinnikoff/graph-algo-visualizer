"""Поле explain (ARCHITECTURE §4.6): кожен кадр frame у всіх еталонах має непорожнє пояснення.

Еталони — EXAMPLES (приклади з лекцій і методички) × алгоритми, для яких вони задані.
"""
import pytest
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from smgn.algo import REGISTRY
from smgn.trace.tracer import Tracer


def _text(rich):
    return rich if isinstance(rich, str) else "".join(s["text"] for s in rich)


CASES = [(name, algo, params) for name, ex in EXAMPLES.items() for algo, params in ex["params"].items()]


@pytest.mark.parametrize("name,algo,params", CASES, ids=[f"{n}/{a}" for n, a, _ in CASES])
def test_frames_have_explain(name, algo, params):
    ex = EXAMPLES[name]
    t = run_trace(algo, ex["text"], ex["format"], ex["directed"], params)
    frames = t.frames()
    assert frames
    for s in frames:
        lines = s.get("explain") or []
        assert lines, f"{name}/{algo} крок {s['i']} ({_text(s['caption']['text'])[:60]}): explain порожній"
        assert any(_text(l["text"]).strip() for l in lines)


def test_every_algorithm_covered_by_some_example():
    covered = {a for _, a, _ in CASES}
    assert covered == set(REGISTRY), set(REGISTRY) - covered


def test_last_frame_explains_result():
    """Останній кадр пояснює результат: є рядок виду result."""
    for name, algo, params in CASES:
        ex = EXAMPLES[name]
        t = run_trace(algo, ex["text"], ex["format"], ex["directed"], params)
        last = t.frames()[-1]
        kinds = [l.get("kind", "text") for l in last.get("explain", [])]
        assert "result" in kinds, f"{name}/{algo}: в останньому кадрі немає рядка result"


def test_tracer_explain_carry_and_reset():
    tr = Tracer()
    tr.vars("v").set(x=1)
    tr.layout("v")
    tr.explain("a")
    tr.commit("d1", level="detail")
    tr.explain([("L(d) = ", False), ("11", True)], kind="formula", indent=1)
    s = tr.commit("f1")
    assert tr.steps[0]["explain"] == [{"text": "a"}]
    assert s["explain"][0] == {"text": "a"}
    assert s["explain"][1] == {"text": [{"text": "L(d) = ", "state": []}, {"text": "11", "state": ["changed"]}],
                               "kind": "formula", "indent": 1}
    s2 = tr.commit("f2")
    assert "explain" not in s2
    with pytest.raises(ValueError):
        tr.explain("x", kind="bogus")
