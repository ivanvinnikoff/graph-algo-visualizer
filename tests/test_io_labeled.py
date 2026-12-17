"""Матриця з підписами (лаба 5: блок варіанта Lab5_1.xlsx, скопійований з Excel як TSV) — ARCHITECTURE §2.3."""
from smgn.io.detect import parse, detect
from smgn.io.graph_input import to_graph
from smgn.api import run_trace

# Lab5_1.xlsx, вар. 1 (порожні клітинки — порожні поля між табами, як у буфері Excel)
VAR1 = """Вар. 1\ta\tb\tc\td\te\tf\tg\tt
s\t32\t\t27\t\t\t56\t\t
a\t\t12\t15\t7\t8\t5\t5\t
b\t\t\t10\t9\t13\t8\t7\t40
c\t12\t10\t\t16\t14\t17\t17\t
d\t13\t17\t\t\t24\t16\t20\t
e\t20\t11\t9\t\t\t9\t20\t19
f\t12\t14\t18\t7\t19\t\t49\t
g\t13\t11\t13\t8\t16\t17\t\t36
"""


def test_detect_and_parse_var1():
    assert detect(VAR1) == "labeled"
    gi = parse(VAR1)
    assert gi.vertices == ["s", "a", "b", "c", "d", "e", "f", "g", "t"]
    assert len(gi.edges) == 45
    assert (gi.source_hint, gi.sink_hint, gi.variant, gi.directed_hint) == ("s", "t", "Вар. 1", True)
    assert ("s", "a", 32) in gi.edges and ("g", "t", 36) in gi.edges and ("a", "c", 15) in gi.edges


def test_trailing_tabs_trimmed_by_editor():
    text = "\n".join(line.rstrip("\t") for line in VAR1.splitlines())
    assert len(parse(text).edges) == 45


def test_other_formats_not_mistaken():
    assert detect("a b 1\nb c 2\n") == "edges"
    assert detect("u v w\na b 1\n") == "edges"
    assert detect("a b\na d\n") == "edges"
    assert detect("0 3\n3 0\n") == "matrix"


def test_flow_on_var1_defaults_s_t_from_labels():
    g = to_graph(parse(VAR1))
    assert g.directed
    a = run_trace("edmonds_karp", VAR1, "auto", None, {})
    b = run_trace("ford_fulkerson", VAR1, "auto", None, {})
    assert a.result["source"] == "s" and a.result["target"] == "t"
    # мінімальний розріз — дуги в t: b→t 40 + e→t 19 + g→t 36
    assert a.result["max_flow"] == b.result["max_flow"] == 40 + 19 + 36
