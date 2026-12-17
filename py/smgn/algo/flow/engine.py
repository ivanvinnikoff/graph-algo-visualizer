"""Каркас «шлях, який збільшує» (Форд–Фалкерсон і Едмондс–Карп, лк11-12 с.5, 10).

1. f = 0, G_f = G.  2. Знайти s-t-шлях P у G_f (гачок find_path); немає → п.5.
3. c_min = min c_f на P; c_f(u,v) −= c_min (нуль — дуга зникає), c_f(v,u) += c_min (нема — створюється).
4. До п.2.  5. f(u,v) = max{0, c(u,v) − c_f(u,v)}.
Нащадок визначає find_path, кадр «шляху немає» і фінальний кадр.
"""
from ..base import Algorithm
from .common import (Residual, residual_panel, network_panel, path_items, resolve_st, fmt,
                     cf_snapshot, explain_augment, explain_flows)


class AugmentingPaths(Algorithm):
    lecture = ""
    none_level = "detail"              # рівень кадру «s-t-шляху немає»

    # --- гачки ---
    def prepare(self, graph, p, tr):
        """Може змінити мережу (A15: розщеплення вершин). Повертає (граф, s, t)."""
        return graph, p["source"], p["target"]

    def find_path(self, R, k, p, tr):
        """Повертає (шлях | None, підпис способу)."""
        raise NotImplementedError

    def draw_no_path(self, R, k, p, tr):
        pass

    def final(self, R, flows, value, tr):
        raise NotImplementedError

    # --- спільне ---
    def run(self, graph, params, tr):
        p = resolve_st(self, graph, params)
        graph, s, t = self.prepare(graph, p, tr)
        R = Residual(graph, s, t)
        tr.warnings.extend(w for w in R.warnings if w not in tr.warnings)
        self.R, self.p = R, p
        dash = bool(p.get("dash_reverse"))
        V = tr.vars("vars", title="Змінні")
        P = tr.list("P", title="Шляхи, що збільшують потік", kind="sequence")
        paths, cmins = [], []
        value = 0

        network_panel(tr, "It", "Transport network, G", R, label="c")
        residual_panel(tr, "Gf", "Residual network, G_f", R, dash)
        tr.layout(("column", [("row", ["It", "Gf"]), ("row", ["vars", "P"])]))
        V.set(s=R.name(s), t=R.name(t), ітерація=0, потік=0)
        notes = [{"text": w} for w in getattr(self, "pre_notes", []) + R.warnings] or None
        tr.explain(self.explain_intro())
        tr.explain(f"п.1: f(u,v) = 0 для всіх дуг; G_f(V, E_f, c_f) = G(V, E, c), тобто c_f(u,v) = c(u,v) "
                   f"({len(R.orig)} дуг). s = {R.name(s)}, t = {R.name(t)}.", "formula")
        tr.commit(f"Усі потоки нульові: G_f збігається з мережею G ({len(R.orig)} дуг).",
                  title="Початкова мережа", lecture=self.lecture, notes=notes)

        k = 0
        while True:
            path, how = self.find_path(R, k + 1, p, tr)
            if path is None:
                tr.explain(f"п.2: у залишковій мережі G_f немає s-t-шляху ({R.name(s)} ⇝ {R.name(t)}) ⇒ п.5.",
                           "check")
                self.draw_no_path(R, k + 1, p, tr)
                break
            k += 1
            arcs = list(zip(path, path[1:]))
            cmin = min(R.cf[a] for a in arcs)
            cf_txt = ", ".join(fmt(R.cf[a]) for a in arcs)
            residual_panel(tr, "It", f"Iteration {k}. c_min={fmt(cmin)}", R, dash, path=path, cmin=cmin)
            before = cf_snapshot(R, path)
            changed, removed, added = R.augment(path, cmin)
            tr.explain(f"Ітерація {k}. п.2: {how} P = {R.path_text(path)}.", "heading")
            tr.explain(["п.3: c_min = min{c_f(u,v) : (u,v) ∈ P} = min(" + cf_txt + ") = ", (fmt(cmin), True)],
                       "formula", indent=1)
            explain_augment(tr, R, path, cmin, before, added)
            tr.explain(["Потік |f| = " + fmt(value) + " + " + fmt(cmin) + " = ", (fmt(value + cmin), True),
                        ". п.4: повертаємось до п.2."])
            residual_panel(tr, "Gf", "Residual network", R, dash, changed=changed, removed=removed)
            for a in removed:
                tr.event("remove_edge", "Gf", id=f"{a[0]}>{a[1]}", reason="насичена")
            for a in added:
                tr.event("add_edge", "Gf", id=f"{a[0]}>{a[1]}")
            value += cmin
            paths.append(path)
            cmins.append(cmin)
            P.set_items(path_items(R, paths, cmins))
            V.set(ітерація=k, c_min=cmin, потік=value)
            tr.layout(("column", [("row", ["It", "Gf"]), ("row", ["vars", "P"])]))
            sat = ", ".join(f"{R.name(u)}→{R.name(v)}" for u, v in removed)
            new = ", ".join(f"{R.name(u)}→{R.name(v)}" for u, v in added)
            text = (f"{how} P = {R.path_text(path)}; c_min = min({cf_txt}) = {fmt(cmin)}. "
                    + (f"Насичено й вилучено з G_f: {sat}. " if sat else "")
                    + (f"Створено зворотні дуги: {new}. " if new else "")
                    + f"Потік = {fmt(value)}.")
            tr.commit(text, title=f"Ітерація {k}: c_min = {fmt(cmin)}", lecture=self.lecture)

        flows = R.flows()
        total = R.value(flows)
        self.explain_flows(R, flows, total, tr)
        self.final(R, flows, total, tr)
        return {"max_flow": total, "iterations": k,
                "paths": [[R.name(v) for v in pth] for pth in paths], "c_min": cmins,
                "flows": {f"{u}>{v}": f for (u, v), f in flows.items() if f > 0},
                "source": s, "target": t}

    def explain_intro(self):
        return ("Метод «шляху, який збільшує» [лк11-12 с.5]: 1) потоки нульові, G_f = G; 2) у G_f шукаємо s-t-шлях P, "
                "немає — п.5; 3) c_min = мінімальна c_f на P; c_f(u,v) −= c_min (нуль — дуга зникає), "
                "c_f(v,u) += c_min (немає — створюємо); 4) до п.2; 5) f(u,v) = max{0; c(u,v) − c_f(u,v)}.")

    def explain_flows(self, R, flows, total, tr):
        """п.5: потоки з залишкових ємностей і величина потоку (рядки explain фінального кадру)."""
        explain_flows(tr, R, flows, total)

    def flow_caption(self, R, flows, total):
        parts = [f"{R.name(u)}→{R.name(v)} {fmt(f)}" for (u, v), f in flows.items() if f > 0]
        return (f"f(u,v) = max{{0; c(u,v) − c_f(u,v)}}. Максимальний потік {R.name(R.s)}→{R.name(R.t)} = "
                f"{fmt(total)}. Потоки: " + ", ".join(parts) + ".")
