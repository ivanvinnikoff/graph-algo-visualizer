"""Еталон A13 (SPEC.md §A13): G-Conn, s=a, t=i, лк07-10 с.34 (сл.81).

Кадр: (neighbors, last, accessible) — множини в порядку появи, як на слайді.
Крок 4: на слайді neighbors={i,c,f}, без b (дуга e→b) — Q-20: збираємо повністю.
"""
EXAMPLE = "G-Conn"
PARAMS = {"source": "a", "target": "i"}

FRAMES = [
    ([], ["a"], ["a"]),
    (["b", "d"], ["b", "d"], ["a", "b", "d"]),
    (["f", "g"], ["f", "g"], ["a", "b", "d", "f", "g"]),
    (["h", "b", "e"], ["h", "e"], ["a", "b", "d", "f", "g", "h", "e"]),
    (["i", "b", "c", "f"], [], ["a", "b", "d", "f", "g", "h", "e"]),
]
SLIDE_STEP4 = ["i", "c", "f"]
CONNECTED = True
