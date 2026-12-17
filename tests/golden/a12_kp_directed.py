"""Еталон A12 (SPEC.md §A12): G-KPd, s=a, t=i, лк07-10 с.32 (сл.79).

Ітерація: (M, тонкі дуги T, s-t-зв'язний без T?, L, H після ітерації).
L і H — фактичні ваги (L = min F, H = max T), як на слайді (Q-19); M парної кількості — середнє (Q-18).
"""
EXAMPLE = "G-KPd"
PARAMS = {"source": "a", "target": "i"}

START = (1, 9, 20)          # L, H, |U|

FRAME_TITLES = ["Початковий граф", "Ітерація 1: M = 4.5", "Ітерація 2: M = 7.5", "Ітерація 3: M = 7",
                "Final graph"]

ITERATIONS = [
    (4.5, {"d>g", "e>b", "f>h", "e>c", "e>h", "g>e", "b>c", "h>i", "c>f", "g>h"}, True, 5, 9),
    (7.5, {"d>e", "a>d", "a>b", "a>e", "f>i"}, False, 5, 7),
    (7, {"d>e", "a>d"}, True, 7, 7),
]

# «Final graph» сл.79: лишились 8 дуг
FINAL_EDGES = {"a>b", "a>e", "b>d", "b>f", "d>h", "e>f", "e>i", "f>i"}
WIDTH = 7
