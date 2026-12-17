"""A4 множення матриць: L⁽¹⁾…L⁽⁴⁾ збігаються з лк01-06 с.37 (SPEC §A4)."""
import pytest
from smgn.api import run_trace
from smgn.examples import EXAMPLES
from views import mm_view, changed_cells
from golden import a04_matrix_mult as G


def mm(variant):
    e = EXAMPLES[G.EXAMPLE]
    return run_trace("matrix_mult", e["text"], e["format"], e["directed"], {"variant": variant})


@pytest.mark.q("Q-05")
def test_plain_matches_lecture():
    assert mm_view(mm("plain")) == G.PLAIN


@pytest.mark.q("Q-05")
def test_squaring_gives_same_final():
    assert mm_view(mm("squaring")) == G.SQUARING


def test_l1_from_adjacency_zeros():
    """с.35: недіагональні нулі матриці суміжності -> ∞."""
    assert mm_view(mm("plain"))[0][1][0][3] == "inf"


def test_changed_cells_and_detail_k():
    t = mm("plain")
    f2 = t.frames()[1]
    assert ("1", "4") in changed_cells(f2, "R")
    det = [s for s in t.steps if s["level"] == "detail" and "(1, 4)" in s["caption"]["title"]][0]
    assert "(k = 5)" in det["caption"]["text"] and "= 2" in det["caption"]["text"]
