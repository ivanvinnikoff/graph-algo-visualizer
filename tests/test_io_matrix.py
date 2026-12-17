"""Адаптери вводу: матриця методички, матриця з роздільниками, список ребер (ARCHITECTURE §2.3)."""
import pytest
from smgn.io.detect import parse, detect
from smgn.io.graph_input import to_graph
from smgn.examples import EXAMPLES

V1 = EXAMPLES["M1"]["text"]          # табл. 1.2, варіант 1


def test_compact_matrix_variant1():
    gi = parse(V1)
    assert gi.origin["format"] == "matrix_compact"
    assert gi.vertices == [str(i) for i in range(1, 9)]
    assert gi.directed_hint is False            # симетрична -> підказка «неор.» (Q-01)
    g = to_graph(gi)
    assert not g.directed
    assert len(g.edges) == 13
    assert g.edge_between("1", "3").attrs["w"] == 5
    assert g.edge_between("6", "1").attrs["w"] == 7
    assert g.edge_between("2", "8").attrs["w"] == 8
    assert g.edge_between("1", "2") is None


def test_compact_matrix_as_directed():
    g = to_graph(parse(V1), directed=True)
    assert g.directed and len(g.edges) == 26


def test_delimited_matrix_with_inf_and_negative():
    text = "0 3 inf\n-2 0 ∞\n-  12 0\n"
    gi = parse(text)
    assert gi.origin["format"] == "matrix" and gi.directed_hint is True
    assert sorted(gi.edges) == [("1", "2", 3), ("2", "1", -2), ("3", "2", 12)]


@pytest.mark.parametrize("sep", [",", ";", "\t"])
def test_separators(sep):
    text = "\n".join(sep.join(r) for r in [["0", "10", "0"], ["10", "0", "25"], ["0", "25", "0"]])
    g = to_graph(parse(text))
    assert {e.id: e.attrs["w"] for e in g.edges.values()} == {"1-2": 10, "2-3": 25}


def test_tsv_empty_cells_keep_columns():
    text = "0\t5\t\n5\t0\t7\n\t7\t0\n"
    g = to_graph(parse(text, "matrix"))
    assert {e.id: e.attrs["w"] for e in g.edges.values()} == {"1-2": 5, "2-3": 7}


def test_non_square_matrix_error():
    with pytest.raises(ValueError, match="не квадратна"):
        parse("0 1 2\n1 0\n2 1 0\n", "matrix")


def test_edge_list_with_header_and_default_weight():
    gi = parse("u,v,w\na,b,3\nb,c,4\nc,d\n")
    assert detect("u,v,w\na,b,3\n") == "edges"
    assert gi.vertices == ["a", "b", "c", "d"]
    assert gi.edges == [("a", "b", 3), ("b", "c", 4), ("c", "d", 1)]


def test_g5_example_edge_list():
    ex = EXAMPLES["G5"]
    g = to_graph(parse(ex["text"]), directed=False)
    assert list(g.vertices) == list("abcdef")
    assert len(g.edges) == 9 and g.edges["a-b"].attrs["w"] == 1


def test_undirected_conflict_warns():
    g = to_graph(parse("a b 1\nb a 2\n"), directed=False)
    assert len(g.edges) == 1 and g.meta["warnings"]


def test_comments_and_blank_lines():
    gi = parse("# G5\n\na b 1\n\n")
    assert gi.edges == [("a", "b", 1)]
