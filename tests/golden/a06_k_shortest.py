"""Еталон A6 (SPEC.md §A6): G5, s=a, k=2, лк07-10 с.7 (сл.54), «Черга як купа масивів».

Кадр: (масиви у порядку голів, count a..f). Лекція нумерує кадри за варіантом «купа елементів»
(1–5, 7–11, 13, 14); програма нумерує підряд, тож LECTURE_NO дає відповідність.
Останній кадр (acbe 34 — нічого, черга порожня) на слайді не показано.
"""
EXAMPLE = "G5"
PARAMS = {"source": "a", "k": 2}


def c(a, b, c_, d, e, f):
    return {"a": a, "b": b, "c": c_, "d": d, "e": e, "f": f}


FRAMES = [
    ([("b", ["ab 1"]), ("c", ["ac 9"]), ("d", ["ad 14"])], c(2, 0, 0, 0, 0, 0)),
    ([("c", ["ac 9", "abc 11"]), ("d", ["ad 14"]), ("e", ["abe 16"])], c(2, 1, 0, 0, 0, 0)),
    ([("c", ["abc 11"]), ("d", ["acd 11", "ad 14"]), ("e", ["abe 16", "ace 20"]), ("b", ["acb 19"])],
     c(2, 1, 1, 0, 0, 0)),
    ([("d", ["acd 11", "abcd 13"]), ("e", ["abe 16", "ace 20"]), ("b", ["acb 19", "abcb 21"])],
     c(2, 1, 2, 0, 0, 0)),
    ([("d", ["abcd 13"]), ("e", ["abe 16", "ace 20"]), ("b", ["acb 19", "abcb 21"]), ("f", ["acdf 20"])],
     c(2, 1, 2, 1, 0, 0)),
    ([("e", ["abe 16", "ace 20"]), ("b", ["acb 19", "abcb 21"]), ("f", ["acdf 20", "abcdf 22"])],
     c(2, 1, 2, 2, 0, 0)),
    ([("b", ["acb 19", "abcb 21"]), ("e", ["ace 20"]), ("f", ["acdf 20", "abcdf 22"])],
     c(2, 1, 2, 2, 1, 0)),
    ([("e", ["ace 20", "acbe 34"]), ("f", ["acdf 20", "abcdf 22"]), ("b", ["abcb 21"])],
     c(2, 2, 2, 2, 1, 0)),
    ([("f", ["acdf 20", "abcdf 22"]), ("b", ["abcb 21"]), ("e", ["acbe 34"])], c(2, 2, 2, 2, 2, 0)),
    ([("b", ["abcb 21"]), ("f", ["abcdf 22"]), ("e", ["acbe 34"])], c(2, 2, 2, 2, 2, 1)),
    ([("f", ["abcdf 22"]), ("e", ["acbe 34"])], c(2, 2, 2, 2, 2, 1)),
    ([("e", ["acbe 34"])], c(2, 2, 2, 2, 2, 2)),
    ([], c(2, 2, 2, 2, 2, 2)),
]
LECTURE_NO = [1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 13, 14, None]

# Результат [Л с.4, «Two shortest paths»]
RESULT = {"b": ["ab 1", "acb 19"], "c": ["ac 9", "abc 11"], "d": ["acd 11", "abcd 13"],
          "e": ["abe 16", "ace 20"], "f": ["acdf 20", "abcdf 22"]}

# Кольори вершин на сл.50–51 (купа елементів): чорні (count=k) і зелені (0<count<k) по кадрах
# 1–11 і 14 слайда; у варіанті з масивами ті самі count, тож перевіряємо по count.

# «Купа елементів» (сл.54 вгорі), кадри 1–14; adf 23 прибрано (Q-10: за текстом сл.49 його немає).
ELEMENT_FRAMES = [
    "ab 1, ac 9, ad 14",
    "ac 9, abc 11, ad 14, abe 16",
    "abc 11, acd 11, ad 14, abe 16, acb 19, ace 20",
    "acd 11, abcd 13, ad 14, abe 16, acb 19, ace 20, abcb 21, abce 22",
    "abcd 13, ad 14, abe 16, acb 19, ace 20, acdf 20, abcb 21, abce 22",
    "ad 14, abe 16, acb 19, ace 20, acdf 20, abcb 21, abce 22, abcdf 22",
    "abe 16, acb 19, ace 20, acdf 20, abcb 21, abce 22, abcdf 22",
    "acb 19, ace 20, acdf 20, abcb 21, abce 22, abcdf 22, abef 22, abeb 31",
    "ace 20, acdf 20, abcb 21, abce 22, abcdf 22, abef 22, abeb 31, acbe 34",
    "acdf 20, abcb 21, abce 22, abcdf 22, abef 22, acef 26, abeb 31, acbe 34",
    "abcb 21, abce 22, abcdf 22, abef 22, acef 26, abeb 31, acbe 34",
    "abce 22, abcdf 22, abef 22, acef 26, abeb 31, acbe 34",
    "abcdf 22, abef 22, acef 26, abeb 31, acbe 34",
    "abef 22, acef 26, abeb 31, acbe 34",
]
