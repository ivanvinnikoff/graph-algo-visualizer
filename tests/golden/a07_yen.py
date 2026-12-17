"""Еталон A7 (SPEC.md §A7): G-Yen, s=a, t=f, k=3, лк07-10 с.13 (сл.60).

Кадр точки розгалуження: (k, i, корінь R, прибрані дуги, відгалуження S | None, кандидат | None, d).
"""
EXAMPLE = "G-Yen"
PARAMS = {"source": "a", "target": "f", "k": 3}

FRAME_TITLES = ["A¹", "k=2, i=a", "k=2, i=c", "k=2, i=d", "A²",
                "k=3, i=a", "k=3, i=c", "k=3, i=e", "A³", "Результат"]

SPURS = [
    (2, "a", "a", {"a>c"}, "a-b-d-f", "a-b-d-f", 8),
    (2, "c", "a-c", {"c>d"}, "c-e-f", "a-c-e-f", 7),
    (2, "d", "a-c-d", {"d>f"}, "d-e-f", "a-c-d-e-f", 8),
    (3, "a", "a", {"a>c"}, "a-b-d-f", "a-b-d-f", 8),
    (3, "c", "a-c", {"c>d", "c>e"}, "c-b-d-f", "a-c-b-d-f", 8),
    (3, "e", "a-c-e", {"e>f"}, None, None, None),
]

RESULT = [("a-c-d-f", 5), ("a-c-e-f", 7), ("a-b-d-f", 8)]
