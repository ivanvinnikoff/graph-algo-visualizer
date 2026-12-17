"""A4. Відстані множенням матриць (лк01-06 с.35–38, приклад с.37). SPEC.md §A4.

L⁽¹⁾ — матриця суміжності, недіагональні нулі -> ∞ (с.35).
Звичайний варіант (с.36–37): L⁽ⁿ⁾ = L⁽ⁿ⁻¹⁾ ∘ L⁽¹⁾, n = 2…V−1.
Покращений (с.38): L⁽²⁾ = L⁽¹⁾∘L⁽¹⁾, L⁽⁴⁾ = L⁽²⁾∘L⁽²⁾, … до m ≥ V−1.
Операція ∘: (A∘B)ᵢⱼ = minₖ(Aᵢₖ + Bₖⱼ). Кадр (frame) — одна матриця-результат; дрібні
кроки (detail) — кожна клітинка, що зменшилась, з k, на якому досягнуто мінімуму.
"""
from ..base import Algorithm, AlgoMeta, Param
from ..registry import register
from .common import pf, INF, fmt, sup, weight_matrix, matrix_json, add

VARIANTS = {"plain": "Звичайний: L⁽¹⁾, L⁽²⁾, …, L⁽ⱽ⁻¹⁾ (с.36–37)",
            "squaring": "Покращений: повторне піднесення до квадрату (с.38)"}


def circ(A, B):
    """(A∘B) і argmin k для кожної клітинки."""
    n = len(A)
    R = [[INF] * n for _ in range(n)]
    K = [[None] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            for k in range(n):
                x = add(A[i][k], B[k][j])
                if x < R[i][j]:
                    R[i][j], K[i][j] = x, k
    return R, K


@register
class MatrixMult(Algorithm):
    meta = AlgoMeta(id="matrix_mult", spec="A4", title="Відстані множенням матриць", lab=1,
                    lecture="лк01-06 с.35–38, приклад с.37",
                    requires={"directed": None, "weights": "any", "source": False, "sink": False},
                    example="G-CLRS-5")
    params = [
        Param("variant", "enum", "Варіант", default="plain",
              options=[{"value": k, "label": v} for k, v in VARIANTS.items()],
              lecture_default=False, question="Q-05"),
    ]

    def run(self, graph, params, tr):
        p = self.resolve_params(graph, params)
        order = graph.order()
        n = len(order)
        lab = [graph.vertices[v].label for v in order]
        L1 = weight_matrix(graph)

        G = tr.graph("G", title="G", directed=graph.directed, layout="main", from_graph=graph,
                     edge_label=lambda e: fmt(e.attrs.get("w")))
        A = tr.matrix("A", rows=lab, cols=lab)
        B = tr.matrix("B", rows=lab, cols=lab)
        R = tr.matrix("R", title="L⁽¹⁾", rows=lab, cols=lab)
        V = tr.vars("vars", title="Змінні")
        tr.layout(("row", ["G", ("column", ["R", "vars"])]))

        R.set_cells(matrix_json(L1))
        V.set(**{"V−1": n - 1, "n": 1})
        tr.explain("L⁽¹⁾ [лк01-06 с.35]: матриця суміжності, у якій недіагональні нулі замінено на ∞; "
                   "L⁽¹⁾ᵢⱼ — довжина найкоротшого шляху з однієї дуги.", "formula")
        tr.explain("Крок [с.36]: L⁽ⁿ⁾ᵢⱼ = minₖ (L⁽ⁿ⁻¹⁾ᵢₖ + L⁽¹⁾ₖⱼ) — «множення» матриць, де Σ замінено на min, "
                   "а × — на +." + (" Варіант з піднесенням у квадрат [с.38]: L⁽²ᵐ⁾ = L⁽ᵐ⁾ ∘ L⁽ᵐ⁾."
                                    if p["variant"] == "squaring" else ""))
        tr.explain(f"Потрібно дійти до L⁽ᵐ⁾ з m ≥ V − 1 = {n - 1}.", indent=1)
        tr.commit("L⁽¹⁾: матриця суміжності, у якій недіагональні нулі замінено на ∞ "
                  "(найкоротші шляхи з однієї дуги).", title="L⁽¹⁾",
                  lecture="лк01-06 с.35 (матриця), с.37 (приклад)")

        # план множень: (m_лівої, m_правої, m_результату)
        plan = []
        if p["variant"] == "squaring":
            m = 1
            while m < n - 1:
                plan.append((m, m, 2 * m))
                m *= 2
        else:
            plan = [(m - 1, 1, m) for m in range(2, n)]
        mats = {1: L1}
        tr.layout(("row", ["G", ("column", [("row", ["A", "B"]), "R", "vars"])]))
        for ma, mb, mr in plan:
            X, Y = mats[ma], mats[mb]
            Z, K = circ(X, Y)
            mats[mr] = Z
            A.title, B.title, R.title = f"L⁽{sup(ma)}⁾", f"L⁽{sup(mb)}⁾", f"L⁽{sup(mr)}⁾ = L⁽{sup(ma)}⁾ ∘ L⁽{sup(mb)}⁾"
            changed = [(i, j) for i in range(n) for j in range(n) if Z[i][j] < X[i][j]]
            V.set(**{"n": mr})
            tr.explain(f"L⁽{sup(mr)}⁾ᵢⱼ = minₖ (L⁽{sup(ma)}⁾ᵢₖ + L⁽{sup(mb)}⁾ₖⱼ): шляхи з не більше ніж {mr} дуг.",
                       "heading")

            def terms(i, j):
                ts = [f"{fmt(X[i][t])} + {pf(Y[t][j])}" for t in range(n) if X[i][t] != INF and Y[t][j] != INF]
                return ", ".join(ts) if ts else "∞"
            for i, j in changed:
                k = K[i][j]
                A.set_cells(matrix_json(X))
                B.set_cells(matrix_json(Y))
                for t in range(n):
                    A.mark(i, t, "current")
                    B.mark(t, j, "current")
                A.mark(i, k, "pivot")
                B.mark(k, j, "pivot")
                R.set_cells(matrix_json(Z), changed=[(i, j)])
                V.set(**{"i": lab[i], "j": lab[j], "k": lab[k]})
                tr.explain([f"L[{lab[i]}][{lab[j]}] = min({terms(i, j)}) = ", (fmt(Z[i][j]), True),
                            f" (k = {lab[k]}); було {fmt(X[i][j])}"], "formula", indent=1)
                tr.commit(f"L⁽{sup(mr)}⁾[{lab[i]}][{lab[j]}] = minₖ(L⁽{sup(ma)}⁾[{lab[i]}][k] + "
                          f"L⁽{sup(mb)}⁾[k][{lab[j]}]) = {fmt(X[i][k])} + {fmt(Y[k][j])} = {fmt(Z[i][j])} "
                          f"(k = {lab[k]}); було {fmt(X[i][j])}.",
                          title=f"L⁽{sup(mr)}⁾: клітинка ({lab[i]}, {lab[j]})", level="detail")
            A.set_cells(matrix_json(X))
            B.set_cells(matrix_json(Y))
            R.set_cells(matrix_json(Z), changed=changed)
            V.set(**{"i": "—", "j": "—", "k": "—"})
            neg = [i for i in range(n) if Z[i][i] < 0]
            for i in neg:
                R.mark(i, i, "negative")
            tr.explain(f"Змінено клітинок: {len(changed)}; у решти жодна сума не менша за попереднє значення "
                       f"(доданок k = j дає L⁽{sup(ma)}⁾ᵢⱼ + 0) — без змін.", indent=1)
            if neg:
                tr.explain("Від'ємний елемент діагоналі: " + ", ".join(
                    f"L[{lab[i]}][{lab[i]}] = {fmt(Z[i][i])}" for i in neg) + " ⇒ цикл від'ємної ваги.", "result")
            if mr >= n - 1:
                tr.explain(f"m = {mr} ≥ V − 1 = {n - 1}: L⁽{sup(mr)}⁾ — відповідь (довжини найкоротших шляхів); "
                           "самі шляхи цей метод не відновлює [с.38].", "result")
            tail = (" Від'ємний елемент діагоналі: граф має цикл від'ємної ваги." if neg else "")
            ch = f"змінилось клітинок: {len(changed)}" if changed else "жодна клітинка не змінилась"
            last = mr >= n - 1
            res = (f" Це L⁽{sup(mr)}⁾ — відповідь (довжини найкоротших шляхів з ≤ {n - 1} дуг; "
                   f"шляхи цей метод не відновлює, с.38)." if last else "")
            tr.commit(f"L⁽{sup(mr)}⁾ = L⁽{sup(ma)}⁾ ∘ L⁽{sup(mb)}⁾: найкоротші шляхи з не більше ніж {mr} дуг; "
                      f"{ch}.{tail}{res}", title=f"L⁽{sup(mr)}⁾",
                      lecture="лк01-06 с.37" if p["variant"] == "plain" else "лк01-06 с.38")
        final = max(mats)
        lab_rows = lab
        return {"matrix": {"rows": lab_rows, "cols": lab, "cells": matrix_json(mats[final])},
                "power": final, "variant": p["variant"],
                "matrices": {str(m): matrix_json(M) for m, M in sorted(mats.items())}}
