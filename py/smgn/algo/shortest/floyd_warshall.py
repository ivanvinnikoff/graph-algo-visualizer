"""A3. Флойд–Уоршелл (лк01-06 с.39–43, приклад с.41–42). SPEC.md §A3.

Кадр (frame) = матриця L⁽ᵏ⁾ після k-ї ітерації (k = 0…N), змінені клітинки — changed
(на слайді червоні жирні), вершини 1…k — final (чорні). Дрібні кроки (detail) — кожна
клітинка, що зменшилась. Матриця prev — за с.43.
"""
from ..base import Algorithm, AlgoMeta, Param
from ..registry import register
from .common import pf, INF, fmt, sup, weight_matrix, matrix_json, add


def fw_path(prev, i, j, n):
    if prev[i][j] is None:
        return None
    seq, x = [j], j
    while x != i and len(seq) <= n + 1:
        x = prev[i][x]
        if x is None:
            return None
        seq.append(x)
    return seq[::-1] if x == i else None


@register
class FloydWarshall(Algorithm):
    meta = AlgoMeta(id="floyd_warshall", spec="A3", title="Алгоритм Флойда–Уоршелла", lab=1,
                    lecture="лк01-06 с.39–43, приклад с.41–42",
                    requires={"directed": None, "weights": "any", "source": False, "sink": False},
                    example="G4")
    params = [
        Param("show_prev", "bool", "Показувати матрицю prev (реконструкція шляхів)", default=True,
              help="лк01-06 с.43: prev[i][j]=i, якщо дуга є; prev[i][i]=i; при оновленні prev[i][j]=prev[k][j]."),
    ]

    def run(self, graph, params, tr):
        p = self.resolve_params(graph, params)
        order = graph.order()
        n = len(order)
        lab = [graph.vertices[v].label for v in order]
        L = weight_matrix(graph)
        prev = [[(i if (i == j or L[i][j] != INF) else None) for j in range(n)] for i in range(n)]

        G = tr.graph("G", title="G", directed=graph.directed, layout="main", from_graph=graph,
                     edge_label=lambda e: fmt(e.attrs.get("w")))
        M = tr.matrix("L", title="L⁽⁰⁾", rows=lab, cols=lab)
        P = tr.matrix("P", title="prev", rows=lab, cols=lab) if p["show_prev"] else None
        tr.layout(("row", ["G", ("column", ["L", "P"] if P else ["L"])]))

        def prev_json():
            return [[(lab[x] if x is not None else None) for x in r] for r in prev]

        def path_txt(i, j):
            seq = fw_path(prev, i, j, n)
            return "-".join(lab[x] for x in seq) if seq else f"{lab[i]}…{lab[j]}"

        for v in order:
            G.vertex(v).set("unvisited")
        M.set_cells(matrix_json(L))
        if P:
            P.set_cells(prev_json())
        tr.explain("База [лк01-06 с.40]: L⁽⁰⁾ᵢⱼ = ω(i, j) — вага дуги i→j; L⁽⁰⁾ᵢᵢ = 0; ∞, якщо дуги немає.",
                   "formula")
        tr.explain(f"Далі для k = 1…{n} (вузли {', '.join(lab)}): "
                   "L⁽ᵏ⁾ᵢⱼ = min(L⁽ᵏ⁻¹⁾ᵢⱼ, L⁽ᵏ⁻¹⁾ᵢₖ + L⁽ᵏ⁻¹⁾ₖⱼ) для всіх пар (i, j).")
        tr.commit("k = 0 (початкова матриця відстаней): L⁽⁰⁾ᵢⱼ = ω(i, j), ∞ — якщо дуги немає.",
                  title="k = 0", lecture="лк01-06 с.41, рядок 1")

        neg = None
        for k in range(n):
            old = [r[:] for r in L]
            changed = []
            G.vertex(order[k]).clear("unvisited").state("final", "current")
            M.title = f"L⁽{sup(k + 1)}⁾"
            tr.explain(f"k = {k + 1} (проміжний вузол {lab[k]}): L⁽{sup(k + 1)}⁾ᵢⱼ = min(L⁽{sup(k)}⁾ᵢⱼ, "
                       f"L⁽{sup(k)}⁾ᵢ,{lab[k]} + L⁽{sup(k)}⁾{lab[k]},ⱼ).", "heading")
            for i in range(n):
                for j in range(n):
                    alt = add(old[i][k], old[k][j])
                    if alt < old[i][j]:
                        L[i][j] = alt
                        prev[i][j] = prev[k][j]
                        changed.append((i, j))
                        # дрібний крок: пояснення клітинки
                        M.set_cells(matrix_json(L), changed=[(i, j)])
                        M.mark(i, k, "current")
                        M.mark(k, j, "current")
                        if P:
                            P.set_cells(prev_json(), changed=[(i, j)])
                        G.vertex(order[k]).state("current")
                        tr.explain([f"L[{lab[i]}][{lab[j]}] = min({fmt(old[i][j])}, {fmt(old[i][k])} + "
                                    f"{pf(old[k][j])}) = min({fmt(old[i][j])}, {fmt(alt)}) = ", (fmt(alt), True),
                                    f"; prev[{lab[i]}][{lab[j]}] = prev[{lab[k]}][{lab[j]}] = {lab[prev[i][j]]}; "
                                    f"шлях {path_txt(i, j)}"], "formula", indent=1)
                        tr.commit(f"L⁽{sup(k + 1)}⁾[{lab[i]}][{lab[j]}] = min(L[{lab[i]}][{lab[j]}], "
                                  f"L[{lab[i]}][{lab[k]}] + L[{lab[k]}][{lab[j]}]) = min({fmt(old[i][j])}, "
                                  f"{fmt(old[i][k])} + {fmt(old[k][j])}) = {fmt(alt)}; шлях {path_txt(i, j)}.",
                                  title=f"k = {lab[k]}: клітинка ({lab[i]}, {lab[j]})", level="detail")
            M.set_cells(matrix_json(L), changed=changed)
            if P:
                P.set_cells(prev_json(), changed=changed)
            G.vertex(order[k]).state("current")
            via = ", ".join(lab[: k + 1])
            if changed:
                news = [f"{path_txt(i, j)} довжиною {fmt(L[i][j])}" for i, j in changed]
                what = ("шлях " if len(news) == 1 else "шляхи ") + "; ".join(news)
            else:
                what = "коротших шляхів не з'явилось"
            diag = [i for i in range(n) if L[i][i] < 0]
            tail = ""
            if diag:
                for i in diag:
                    M.mark(i, i, "negative")
                neg = diag
                tail = (" Від'ємний елемент діагоналі " +
                        ", ".join(f"L[{lab[i]}][{lab[i]}] = {fmt(L[i][i])}" for i in diag) +
                        ": граф має цикл від'ємної ваги, найкоротших шляхів не існує. Зупинка.")
            same = [(i, j) for i in range(n) for j in range(n)
                    if i != k and j != k and (i, j) not in changed
                    and old[i][k] != INF and old[k][j] != INF]
            for i, j in same[:12]:
                tr.explain(f"L[{lab[i]}][{lab[j]}] = min({fmt(old[i][j])}, {fmt(old[i][k])} + {pf(old[k][j])}) = "
                           f"{fmt(L[i][j])} — без змін", "check", indent=1)
            if len(same) > 12:
                tr.explain(f"… і ще {len(same) - 12} клітинок зі скінченною сумою — без змін.", indent=1)
            tr.explain(f"Рядок і стовпець {lab[k]} не змінюються (L[{lab[k]}][{lab[k]}] = 0); у решти клітинок "
                       f"L[i][{lab[k]}] або L[{lab[k]}][j] = ∞. Змінено клітинок: {len(changed)}.", indent=1)
            if diag:
                tr.explain("Від'ємний елемент діагоналі: " + ", ".join(
                    f"L[{lab[i]}][{lab[i]}] = {fmt(L[i][i])} < 0" for i in diag)
                    + " ⇒ є цикл від'ємної ваги, найкоротших шляхів не існує. Зупинка.", "result")
            elif k == n - 1:
                tr.explain(f"k = N = {n}: L⁽{sup(n)}⁾ — матриця найкоротших відстаней між усіма парами "
                           "вузлів (будь-які проміжні вершини).", "result")
            vz = "вузол" if k == 0 else "вузли"
            tr.commit(f"k = {lab[k]} (найкоротші шляхи через {vz} {via}): {what}.{tail}",
                      title=f"k = {lab[k]}", lecture=("лк01-06 с.41–42" if n == 4 else None))
            if neg:
                break

        paths = {}
        if not neg:
            for i in range(n):
                for j in range(n):
                    if i != j and L[i][j] != INF:
                        paths[f"{order[i]}>{order[j]}"] = [order[x] for x in fw_path(prev, i, j, n)]
        return {"matrix": {"rows": lab, "cols": lab, "cells": matrix_json(L)},
                "prev": prev_json(), "paths": paths, "negative_cycle": bool(neg)}
