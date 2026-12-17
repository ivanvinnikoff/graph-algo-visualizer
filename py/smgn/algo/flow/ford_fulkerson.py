"""A14. Форд–Фалкерсон (лк11-12 с.5–7, сл.86–88). SPEC.md §A14.

У лекції «деякий s-t-шлях» (Q-22): шляхи сл.87 не відтворюються жодним простим правилом, тому
правило вибору — параметр path_rule: dfs (DFS за порядком сусідів; типово), bfs (найкоротший за
кількістю дуг) або script — сценарій шляхів (так приклад G-Flow задає шляхи сл.87). Коли сценарій
вичерпано, а s-t-шлях ще є, далі діє DFS (з приміткою).
Кадри: «Початкова мережа»; «Ітерація k: c_min = …» (як пара графів сл.87); «Обчислення потоків» —
«Network capacities − Residual capacities = Network flow» (сл.88).
"""
from ..base import AlgoMeta, Param
from ..registry import register
from .engine import AugmentingPaths
from .common import flow_params, parse_paths, network_panel, residual_panel, Problem

LECTURE = "лк11-12 с.5–7 (сл.86–88)"


@register
class FordFulkerson(AugmentingPaths):
    meta = AlgoMeta(id="ford_fulkerson", spec="A14", title="Форд–Фалкерсон (максимальний потік)", lab=5,
                    lecture=LECTURE, variants=["усі (вручну)"],
                    requires={"directed": True, "weights": "nonneg", "source": True, "sink": True},
                    example="G-Flow")
    params = flow_params(False) + [
        Param("path_rule", "enum", "Вибір s-t-шляху", default="dfs", question="Q-22",
              options=[{"value": "dfs", "label": "DFS за порядком сусідів"},
                       {"value": "bfs", "label": "BFS — найкоротший за кількістю дуг"},
                       {"value": "script", "label": "сценарій: шляхи задано нижче"}]),
        Param("script", "text", "Сценарій шляхів", default="", optional=True, question="Q-22",
              help="Шляхи через «;», вершини через пробіл: «s a b c d t; s a c d b t; …». "
                   "Діє з правилом «сценарій»."),
    ]
    lecture = LECTURE

    def prepare(self, graph, p, tr):
        self._script = None
        return graph, p["source"], p["target"]

    def find_path(self, R, k, p, tr):
        rule = p.get("path_rule") or "dfs"
        mode = p.get("vertex_order") or "name"
        if rule == "script":
            if self._script is None:
                self._script = parse_paths(p.get("script"), R.g)
                if not self._script:
                    raise Problem("Правило «сценарій»: задайте шляхи в полі «Сценарій шляхів»")
            if k <= len(self._script):
                path = self._script[k - 1]
                R.check_path(path, k)
                tr.record_choice("augmenting_path", [], path, "script")
                return path, "Шлях зі сценарію:"
            path = R.dfs(mode)[0]
            if path is not None:
                tr.warnings.append(f"сценарій шляхів вичерпано на ітерації {k}; далі — DFS")
                tr.record_choice("augmenting_path", [], path, "rule")
                return path, "Сценарій вичерпано, DFS:"
            return None, ""
        if rule == "bfs":
            path = R.bfs(mode)[0]
            how = "BFS (найкоротший):"
        else:
            path = R.dfs(mode)[0]
            how = "DFS:"
        if path is not None:
            tr.record_choice("augmenting_path", [], path, "rule")
        return path, how

    def draw_no_path(self, R, k, p, tr):
        _, seen, _ = R.dfs(p.get("vertex_order") or "name")
        G = residual_panel(tr, "It", "Residual network", R, bool(p.get("dash_reverse")))
        for v in seen:
            G.vertex(v).state("reached")
        tr.layout(("column", [("row", ["It"]), ("row", ["vars", "P"])]))
        reach = ", ".join(R.name(v) for v in R.order if v in seen)
        tr.commit(f"У G_f з {R.name(R.s)} досяжні лише {{{reach}}} — s-t-шляху немає, переходимо до п.5.",
                  title=f"Ітерація {k}: шляху немає", level="detail", lecture=LECTURE)

    def final(self, R, flows, total, tr):
        network_panel(tr, "C", "Network capacities", R, label="c")
        network_panel(tr, "R", "Residual capacities", R, label="cf")
        network_panel(tr, "F", "Network flow", R, label="f", flows=flows, zero="hide")
        V = tr.vars("vars")
        V.items = [i for i in V.items if i["name"] != "c_min"]
        V.set(потік=total)
        tr.layout(("column", [("row", ["C", "R", "F"]), ("row", ["vars", "P"])]))
        tr.commit(self.flow_caption(R, flows, total) + " Штучні дуги G_f не показано: їхні ємності нульові (сл.88).",
                  title="Обчислення потоків", lecture="лк11-12 с.7 (сл.88)")
