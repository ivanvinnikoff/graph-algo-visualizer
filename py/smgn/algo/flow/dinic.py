"""A16. Алгоритм Дініца (лк11-12 с.12–15, сл.93–96). SPEC.md §A16.

1. G_f = G, f = 0.  2. Побудувати допоміжну мережу (level graph) G_L ⊂ G_f:
   E_L = {(u,v) ∈ E_f | dist(v) = dist(u) + 1}, dist — BFS з s у G_f (сл.93, 96).
3. Поки в G_L є s-t-шлях P: c_min = min c_f на P; насичені дуги вилучаються з G_L; G_f коригується
   як у Форда–Фалкерсона (с.5). 4. Якщо в п.3 не знайдено жодного шляху — кінець (п.6), інакше до п.2.
6. f(u,v) = max{0, c(u,v) − c_f(u,v)}.

Шлях у G_L — DFS з s за порядком сусідів (vertex_order) з поверненням із тупиків
[В: DFS за іменем дає P₁ = s,a,b,t і P₂ = s,c,d,t, як на сл.94]. Нові зворотні дуги в G_L не потрапляють
(вони ведуть на рівень нижче). Варіант «з розповсюдженням» (с.16) не реалізовано.

Кадри, як три графи сл.94: «Transport network, G» (підписи f/c), «Residual network, G_f»,
«Level graph, G_L» (вершини підписано рівнями, ім'я — у підказці; тупики — dead_end).
«Фаза k: G_L» → «Фаза k: Pᵢ, c_min = …» → (дрібний) «Фаза k: блокуючий потік» → … →
«Фаза k: G_L незв'язний» → «Network flow» (сл.94, праворуч унизу: f/c, дуги з f>0 червоні).
Розбіжність зі слайдом: фаза 2 на сл.94 «f=4», за правилами c_min = 7 (Q-25).
"""
from ..base import AlgoMeta, Algorithm
from ..registry import register
from .common import Residual, flow_params, terminals, arc, resolve_st, fmt, cf_snapshot, explain_augment, explain_flows

LECTURE = "лк11-12 с.13 (сл.94)"
SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def pname(i):
    return "P" + str(i).translate(SUB)


@register
class Dinic(Algorithm):
    meta = AlgoMeta(id="dinic", spec="A16", title="Алгоритм Дініца (максимальний потік)", lab=5,
                    lecture="лк11-12 с.12–15 (сл.93–96)", variants=[5, 10, 15, 20],
                    requires={"directed": True, "weights": "nonneg", "source": True, "sink": True},
                    example="G-Flow")
    params = flow_params(False)

    # --- допоміжна мережа ---
    @staticmethod
    def levels(R, mode):
        """Повний BFS з s у G_f: dist(v) для досяжних вершин (сл.96: G_L будується пошуком у ширину)."""
        dist, queue, i = {R.s: 0}, [R.s], 0
        while i < len(queue):
            u = queue[i]
            i += 1
            for v in R.neighbors(u, mode):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    queue.append(v)
        return dist

    @staticmethod
    def level_arcs(R, dist):
        """E_L = {(u,v) ∈ E_f | dist(v) = dist(u) + 1} у порядку малювання G_f."""
        return [p for p in R.drawn if R.cf.get(p, 0) > 0 and p[0] in dist and p[1] in dist
                and dist[p[1]] == dist[p[0]] + 1]

    def find_path(self, R, EL, mode):
        """DFS з s по дугах G_L з c_f > 0, сусіди за vertex_order; з тупиків — повернення."""
        key = R.sort_key(mode)
        out = {}
        for (u, v) in EL:
            out.setdefault(u, []).append(v)
        for u in out:
            out[u].sort(key=key)
        seen, prev = {R.s}, {}
        stack = [(R.s, iter(out.get(R.s, [])))]
        while stack:
            u, it = stack[-1]
            nxt = next((v for v in it if v not in seen and R.cf.get((u, v), 0) > 0), None)
            if nxt is None:
                stack.pop()
                continue
            seen.add(nxt)
            prev[nxt] = u
            if nxt == R.t:
                return R._path(prev), seen
            stack.append((nxt, iter(out.get(nxt, []))))
        return None, seen

    # --- малювання ---
    def draw_G(self, tr, R, path=(), cmin=None, before=None):
        """Мережа G з підписами f/c (сл.94). Дуги шляху — augmenting, з c_min — bottleneck."""
        G = tr.graph("G", title="Transport network, G", directed=True, layout="main")
        self._vertices(G, R)
        flows = R.flows()
        on = set(zip(path, path[1:]))
        old = before or {}
        for p in R.orig:
            f, c = flows[p], R.cap[p]
            e = G.add_edge(arc(*p), *p).attr(f=f, c=c)
            e.label(f"{fmt(f)}/{fmt(c)}", changed=bool(before) and f != old.get(p, f))
            if p in on:
                e.state("augmenting")
                if p in self._bottleneck:
                    e.state("bottleneck")
            if (p[1], p[0]) in on and f != old.get(p, f):
                e.state("examined")             # потік скорочено зустрічною дугою шляху
        return G, flows

    def draw_Gf(self, tr, R, dash, path=(), cmin=None, changed=(), removed=()):
        G = tr.graph("Gf", title="Residual network, G_f", directed=True, layout="main")
        self._vertices(G, R)
        on = set(zip(path, path[1:]))
        for p in R.drawn:
            cf = R.cf.get(p, 0)
            if cf <= 0 and p not in removed:
                continue
            e = G.add_edge(arc(*p), *p).attr(cf=cf)
            e.label(fmt(cf), changed=p in changed)
            if dash and R.is_artificial(p):
                e.state("reverse")
            if p in on:
                e.state("augmenting")
                if cmin is not None and p in self._bottleneck:
                    e.state("bottleneck")
            elif p in changed:
                e.state("examined")
            if p in self._added:
                e.state("added")
            if p in removed:
                e.state("saturated", "removed")
        return G

    def draw_GL(self, tr, R, dist, EL, path=(), removed=(), reached=None, fresh=False):
        G = tr.graph("GL", title="Level graph, G_L", directed=True, layout="main")
        live = [p for p in EL if R.cf.get(p, 0) > 0]
        has_out = {u for u, _ in live}
        for v in R.g.vertices.values():
            ref = G.add_vertex(v.id)
            if v.id in dist:
                ref.label(str(dist[v.id]), changed=fresh).attr(level=dist[v.id])
                ref.tip = v.label
                if fresh:
                    ref.state("reached")
                if v.id != R.t and v.id not in has_out:
                    ref.state("dead_end")
                    ref.tip = f"{v.label}: немає дуги на рівень {dist[v.id] + 1}"
            else:
                ref.label("∞").state("dim")
                ref.tip = f"{v.label}: недосяжна з {R.name(R.s)}"
            if reached is not None and v.id in reached:
                ref.state("reached")
        terminals(G, R)
        on = set(zip(path, path[1:]))
        for p in EL:
            cf = R.cf.get(p, 0)
            if cf <= 0 and p not in removed:
                continue
            e = G.add_edge(arc(*p), *p).attr(cf=cf)
            if p in on:
                e.state("augmenting")
                if p in self._bottleneck:
                    e.state("bottleneck")
            if p in removed:
                e.state("saturated", "removed")
        return G

    @staticmethod
    def _vertices(G, R):
        for v in R.g.vertices.values():
            ref = G.add_vertex(v.id)
            if v.label != v.id:
                ref.label(v.label)
        terminals(G, R)

    def items(self, R, paths, k):
        out = []
        for i, (p, c) in enumerate(paths, 1):
            it = {"text": f"{pname(i)} = {{{R.path_text(p)}}}, f = {fmt(c)}",
                  "ref": {"panel": "G", "path": list(p)}}
            if i == len(paths):
                it["state"] = ["added"]
            out.append(it)
        return out

    def layout(self, tr):
        tr.layout(("column", [("row", ["G", "Gf", "GL"]), ("row", ["vars", "paths"])]))

    @staticmethod
    def layers_text(R, dist):
        return ", ".join(f"{R.name(v)}{d}" for v, d in sorted(dist.items(), key=lambda x: x[1]))

    # --- алгоритм ---
    def run(self, graph, params, tr):
        p = resolve_st(self, graph, params)
        s, t = p["source"], p["target"]
        R = Residual(graph, s, t)
        tr.warnings.extend(w for w in R.warnings if w not in tr.warnings)
        mode = p.get("vertex_order") or "name"
        dash = bool(p.get("dash_reverse"))
        self._bottleneck, self._added = set(), set()
        V = tr.vars("vars", title="Змінні")
        L = tr.list("paths", title="Блокуючий потік", kind="sequence")
        value, phase, total_paths = 0, 0, 0
        phases = []
        notes = [{"text": w} for w in R.warnings] or None

        tr.explain("Алгоритм Дініца [лк11-12 с.13–14]: 1) G_f = G, f = 0; 2) за G_f будуємо допоміжну мережу G_L "
                   "(BFS): E_L = {(u,v) ∈ E_f | dist(v) = dist(u) + 1}; 3) шукаємо s-t-шлях P у G_L, c_min — мінімальна "
                   "c_f на P, насичені дуги видаляємо з G_L, у G_f віднімаємо/додаємо c_min; повторюємо п.3; "
                   "4) якщо п.3 не виконувався жодного разу — п.6; 5) інакше до п.2; 6) обчислюємо потік.")
        while True:
            phase += 1
            dist = self.levels(R, mode)
            EL = self.level_arcs(R, dist)
            tr.explain(f"Фаза {phase}. п.2: BFS з {R.name(s)} у G_f — рівні {self.layers_text(R, dist)}.", "heading")
            self.draw_G(tr, R)
            self.draw_Gf(tr, R, dash)
            self.draw_GL(tr, R, dist, EL, fresh=True, reached=None)
            L.set_items([])
            V.items = [i for i in V.items if i["name"] != "c_min"]
            V.set(s=R.name(s), t=R.name(t), фаза=phase, потік=value)
            self.layout(tr)
            if t not in dist:
                tr.explain(f"{R.name(t)} не має рівня ⇒ у G_L немає s-t-шляху, тіло п.3 не виконується жодного разу "
                           "⇒ п.4 → п.6: максимальний потік знайдено.", "check", indent=1)
                tr.commit(f"BFS з {R.name(s)} у G_f: рівні {self.layers_text(R, dist)}. {R.name(t)} недосяжна — "
                          f"G_L незв'язний, шляхів немає: максимальний потік знайдено (п.4 → п.6).",
                          title=f"Фаза {phase}: G_L незв'язний", lecture=LECTURE, notes=notes)
                phases.append({"levels": {R.name(v): d for v, d in dist.items()}, "paths": []})
                break
            tr.explain(f"E_L = {{(u,v) ∈ E_f | dist(v) = dist(u) + 1}} — {len(EL)} дуг: "
                       + ", ".join(f"{R.name(u)}→{R.name(v)} ({dist[u]}→{dist[v]})" for u, v in EL) + ".",
                       "formula", indent=1)
            skipped = [(u, v) for (u, v) in R.cf if R.cf[(u, v)] > 0 and u in dist and v in dist
                       and (u, v) not in EL and (u, v) in R.cf]
            if skipped:
                tr.explain("Не входять у G_L (dist(v) ≠ dist(u) + 1): " + ", ".join(
                    f"{R.name(u)}→{R.name(v)} ({dist[u]}→{dist[v]})" for u, v in skipped) + ".", indent=1)
            dead = [R.name(v) for v in R.order if v in dist and v != t and not any(a[0] == v for a in EL)]
            if dead:
                tr.explain(f"Тупик: з {', '.join(dead)} немає дуги на наступний рівень — шлях через них не пройде.",
                           indent=1)
            tr.commit(f"BFS з {R.name(s)} у G_f: рівні {self.layers_text(R, dist)}. G_L містить {len(EL)} дуг "
                      f"(u,v) ∈ E_f, для яких dist(v) = dist(u) + 1."
                      + (f" Тупик (немає дуги на наступний рівень): {', '.join(dead)}." if dead else ""),
                      title=f"Фаза {phase}: G_L", lecture=LECTURE, notes=notes)
            notes = None
            paths = []
            while True:
                path, seen = self.find_path(R, EL, mode)
                if path is None:
                    break
                arcs = list(zip(path, path[1:]))
                cfs = [R.cf[a] for a in arcs]
                cmin = min(cfs)
                self._bottleneck = {a for a in arcs if R.cf[a] == cmin}
                before = R.flows()
                cf0 = cf_snapshot(R, path)
                changed, removed, added = R.augment(path, cmin)
                tr.explain(f"Фаза {phase}, п.3: DFS у G_L знайшов {pname(len(paths) + 1)} = {{{R.path_text(path)}}}.",
                           "heading")
                tr.explain(["c_min = min(" + ", ".join(fmt(c) for c in cfs) + ") = ", (fmt(cmin), True)],
                           "formula", indent=1)
                explain_augment(tr, R, path, cmin, cf0, added, extra_removed="G_L і G_f")
                tr.explain(["Потік |f| = " + fmt(value) + " + " + fmt(cmin) + " = ", (fmt(value + cmin), True),
                            ". Повертаємось до п.3."])
                self._added = set(added)
                value += cmin
                total_paths += 1
                paths.append((path, cmin))
                tr.record_choice("level_path", [], path, "rule")
                self.draw_G(tr, R, path, cmin, before=before)
                self.draw_Gf(tr, R, dash, path, cmin, changed, removed)
                self.draw_GL(tr, R, dist, EL, path, removed=[a for a in removed if a in EL])
                for a in removed:
                    tr.event("remove_edge", "Gf", id=arc(*a), reason="насичена")
                    if a in EL:
                        tr.event("remove_edge", "GL", id=arc(*a), reason="насичена")
                for a in added:
                    tr.event("add_edge", "Gf", id=arc(*a))
                L.set_items(self.items(R, paths, phase))
                V.set(фаза=phase, c_min=cmin, потік=value)
                self.layout(tr)
                sat = ", ".join(f"{R.name(u)}→{R.name(v)}" for u, v in removed)
                new = ", ".join(f"{R.name(u)}→{R.name(v)}" for u, v in added)
                i = len(paths)
                tr.commit(f"DFS у G_L: {pname(i)} = {{{R.path_text(path)}}}; c_min = min({', '.join(fmt(c) for c in cfs)}) "
                          f"= {fmt(cmin)}."
                          + (f" Насичено й вилучено з G_L і G_f: {sat}." if sat else "")
                          + (f" Створено зворотні дуги G_f: {new}." if new else "")
                          + f" Потік = {fmt(value)}.",
                          title=f"Фаза {phase}: {pname(i)}, c_min = {fmt(cmin)}", lecture=LECTURE)
                self._bottleneck, self._added = set(), set()
            phases.append({"levels": {R.name(v): d for v, d in dist.items()},
                           "paths": [([R.name(v) for v in pth], c) for pth, c in paths]})
            # кінець фази: у G_L більше немає s-t-шляху (блокуючий потік)
            self.draw_GL(tr, R, dist, EL, reached=seen)
            self.layout(tr)
            tr.explain(f"У G_L з {R.name(s)} досяжні лише {{{', '.join(R.name(v) for v in R.order if v in seen)}}} — "
                       f"s-t-шляху немає: блокуючий потік фази {phase} знайдено ⇒ п.5 → п.2.", "check")
            bl = "; ".join(f"{pname(i)} = {{{R.path_text(pth)}}}, f = {fmt(c)}" for i, (pth, c) in enumerate(paths, 1))
            tr.commit(f"У G_L з {R.name(s)} досяжні лише {{{', '.join(R.name(v) for v in R.order if v in seen)}}} — "
                      f"s-t-шляху немає. Блокуючий потік фази {phase}: {bl}. Будуємо G_L заново (п.5 → п.2).",
                      title=f"Фаза {phase}: блокуючий потік", level="detail", lecture=LECTURE)

        flows = R.flows()
        total = R.value(flows)
        explain_flows(tr, R, flows, total, step="п.6")
        tr.explain(f"Фаз (блокуючих потоків): {phase - 1}, шляхів: {total_paths}.", "result", indent=1)
        F = tr.graph("F", title="Network flow", directed=True, layout="main")
        self._vertices(F, R)
        for pr in R.orig:
            f, c = flows[pr], R.cap[pr]
            e = F.add_edge(arc(*pr), *pr).label(f"{fmt(f)}/{fmt(c)}").attr(f=f, c=c)
            if f > 0:
                e.state("flow")
        V = tr.vars("vars")
        V.items = [i for i in V.items if i["name"] != "c_min"]
        V.set(потік=total)
        tr.layout(("column", [("row", ["F"]), ("row", ["vars"])]))
        parts = [f"{R.name(u)}→{R.name(v)} {fmt(f)}/{fmt(R.cap[(u, v)])}" for (u, v), f in flows.items() if f > 0]
        tr.commit(f"f(u,v) = max{{0; c(u,v) − c_f(u,v)}}. Максимальний потік {R.name(s)}→{R.name(t)} = {fmt(total)} "
                  f"за {phase - 1} фаз(и), {total_paths} шлях(ів). Потоки: " + ", ".join(parts)
                  + ". Дуги з потоком — червоні (сл.94).", title="Network flow", lecture=LECTURE)
        return {"max_flow": total, "phases": phase - 1, "phase_log": phases,
                "paths": [pp for ph in phases for pp, _ in ph["paths"]],
                "c_min": [c for ph in phases for _, c in ph["paths"]],
                "flows": {arc(u, v): f for (u, v), f in flows.items() if f > 0},
                "source": s, "target": t}
