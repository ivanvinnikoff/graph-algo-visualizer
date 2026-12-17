"""Спільне для push-relabel (A17–A19, лк11-12 с.18–31, сл.99–112): передпотік, push, relabel, кадри.

Ініціалізація [Л с.19, сл.100]: h(s) = V, решта 0; усі дуги з s насичуються (f(s,u) = c(s,u)),
тож дочірні для s вершини переповнені (e > 0).
push(u,v) [Л с.20, сл.101]: δ = min(e_u, c_f(u,v)); c_f(u,v) −= δ, e_u −= δ, c_f(v,u) += δ, e_v += δ
(дуга зникає / створюється). Насичувальний — якщо δ = c_f(u,v), інакше дезактивуючий (δ = e_u) [сл.102].
relabel(u) [сл.102]: h_u = min{h_v : (u,v) ∈ G_f} + 1.

Умови допустимості задає нащадок: базовий алгоритм (A17) — h_u > h_v і «жоден нащадок не нижчий»;
A18/A19 — припустимі дуги h_u = h_v + 1 і «жодної припустимої дуги» (с.27, сл.108).

Кадр — «прохід» вершини, як на сл.103: [Relabel u] + усі push з u цього проходу («Relabel a» +
«Push ab, Push ac»). Кожна операція — дрібний крок (detail), прохід завершується кадром (frame),
де підсвічено все, що змінилося за прохід. Панелі, як на сл.103: «Transport network, G» і
«Residual capacities» (у вершинах — h і e; переповнені — overflow, синя заливка; решта — idle, біла;
змінена висота — червона; змінені дуги — examined з червоним підписом).
"""
from ..base import Algorithm, Param, Problem
from .common import Residual, flow_params, terminals, arc, network_panel, resolve_st, fmt, explain_flows

LECTURE = "лк11-12 с.22 (сл.103)"


def pr_params(dash_default=False):
    return flow_params(dash_default)


def ename(R, u, v):
    a, b = R.name(u), R.name(v)
    return a + b if len(a) == 1 and len(b) == 1 else f"{a}–{b}"


class Preflow:
    """Стан push-relabel поверх залишкової мережі Residual (спільної з A14–A16)."""

    def __init__(self, graph, s, t, mode):
        self.R = R = Residual(graph, s, t)
        self.s, self.t, self.mode = s, t, mode
        self.V = len(graph.vertices)
        self.h = {v: 0 for v in R.order}
        self.h[s] = self.V
        self.e = {v: 0 for v in R.order}
        key = R.sort_key(mode)
        nb = {v: set() for v in R.order}
        for (u, v) in R.cap:
            nb[u].add(v)
            nb[v].add(u)
        # списки сусідів фіксовані (с.29, сл.110): усі вершини, з якими є дуга мережі в будь-який бік
        self.nbrs = {v: sorted(nb[v], key=key) for v in R.order}
        self.sat = self.nonsat = self.relabels = 0
        self.ops = []                       # журнал операцій: ("push", u, v, δ, sat) / ("relabel", u, old, new)

    # --- запити ---
    def cf(self, u, v):
        return self.R.cf.get((u, v), 0)

    def overflowing(self, v):
        return v not in (self.s, self.t) and self.e[v] > 0

    def active(self):
        return [v for v in self.R.order if self.overflowing(v)]

    def children(self, u):
        """Нащадки u у G_f (дуги з c_f > 0) у порядку списку сусідів."""
        return [v for v in self.nbrs[u] if self.cf(u, v) > 0]

    # --- операції ---
    def preflow(self):
        """Початковий насичувальний передпотік з s. Повертає змінені дуги (s,v) і (v,s)."""
        changed = []
        for v in self.nbrs[self.s]:
            c = self.cf(self.s, v)
            if c <= 0:
                continue
            self._move(self.s, v, c)
            changed += [(self.s, v), (v, self.s)]
        return changed

    def _move(self, u, v, d):
        R = self.R
        R.cf[(u, v)] -= d
        removed = R.cf[(u, v)] == 0
        if removed:
            del R.cf[(u, v)]
        added = (v, u) not in R.cf
        if added:
            R.cf[(v, u)] = 0
            if (v, u) not in R.drawn:
                R.drawn.append((v, u))
        R.cf[(v, u)] += d
        self.e[u] -= d
        self.e[v] += d
        return removed, added

    def push(self, u, v):
        cf = self.cf(u, v)
        before = {"e_u": self.e[u], "e_v": self.e[v], "cf": cf, "back": self.cf(v, u),
                  "h_u": self.h[u], "h_v": self.h[v]}
        d = min(self.e[u], cf)
        sat = d == cf                       # δ = c_f → насичувальний, інакше δ = e_u → дезактивуючий [сл.102]
        removed, added = self._move(u, v, d)
        if sat:
            self.sat += 1
        else:
            self.nonsat += 1
        op = {"kind": "push", "u": u, "v": v, "delta": d, "sat": sat, "removed": removed, "added": added,
              "arcs": [(u, v), (v, u)], "before": before}
        self.ops.append(("push", u, v, d, sat))
        return op

    def relabel(self, u):
        ch = self.children(u)
        if not ch:
            raise Problem(f"relabel {self.R.name(u)}: у G_f немає жодної дуги з вершини")
        old = self.h[u]
        e_u = self.e[u]
        hs = [(v, self.h[v]) for v in ch]
        low = min(self.h[v] for v in ch)
        self.h[u] = low + 1
        self.relabels += 1
        self.ops.append(("relabel", u, old, self.h[u]))
        return {"kind": "relabel", "u": u, "old": old, "new": self.h[u], "min": low,
                "argmin": [v for v in ch if self.h[v] == low], "children": hs, "e_u": e_u}

    # --- результат ---
    def flows(self):
        return self.R.flows()

    def counters(self):
        return {"насичувальні push": self.sat, "дезактивуючі push": self.nonsat, "relabel": self.relabels,
                "операцій": self.sat + self.nonsat + self.relabels}


class PushRelabelBase(Algorithm):
    """Каркас A17–A19: малювання, проходи (кадри), фінал. Нащадок задає select() і pass_ops()."""
    side_panel = None                       # id панелі черги / списку / корзин
    lecture = LECTURE
    cond_lower = False                      # A17: push при h_u > h_v; A18/A19: припустима дуга h_u = h_v + 1
    pass_why = ""                           # чому обрано вершину проходу (рядок explain, ставить loop)

    # --- гачки ---
    def setup(self, P, p, tr):
        pass

    def loop(self, P, p, tr):
        raise NotImplementedError

    def draw_side(self, P, tr, current=None):
        pass

    def extra_result(self, P):
        return {}

    # --- малювання ---
    def draw_Gf(self, tr, P, current=None, arcs=(), removed=(), relabeled=()):
        R = P.R
        G = tr.graph("Gf", title="Residual capacities", directed=True, layout="main")
        for v in R.order:
            ref = G.add_vertex(v)
            if R.name(v) != v:
                ref.label(R.name(v))
            hch = v in relabeled
            if v in (P.s, P.t):
                ref.badge([(f"h={P.h[v]}", hch)])
            else:
                ref.badge([(f"h={P.h[v]}", hch), f", e={fmt(P.e[v])}"])
                ref.state("overflow" if P.e[v] > 0 else "idle")
            ref.attr(h=P.h[v], e=P.e[v])
            if v == current:
                ref.state("current")
        terminals(G, R)
        changed = set(arcs)
        for pr in R.drawn:
            cf = R.cf.get(pr, 0)
            if cf <= 0 and pr not in removed:
                continue
            e = G.add_edge(arc(*pr), *pr).attr(cf=cf)
            e.label(fmt(cf), changed=pr in changed and pr not in removed)
            if self.dash and R.is_artificial(pr):
                e.state("reverse")
            if pr in changed:
                e.state("examined")
            if pr in removed:
                e.state("saturated", "removed")
        return G

    def draw_vars(self, tr, P, current=None):
        V = tr.vars("vars", title="Змінні")
        V.items = []
        V.set(s=P.R.name(P.s), t=P.R.name(P.t), V=P.V)
        if current is not None:
            V.set(вершина=P.R.name(current))
        V.set(**P.counters())
        V.set(**{"e(t)": P.e[P.t]})
        return V

    def layout(self, tr):
        below = ["vars"] + ([self.side_panel] if self.side_panel else [])
        tr.layout(("column", [("row", ["G", "Gf"]), ("row", below)]))

    def frame(self, tr, P, text, title, level="frame", current=None, arcs=(), removed=(), relabeled=(),
              notes=None):
        self.draw_Gf(tr, P, current, arcs, removed, relabeled)
        self.draw_vars(tr, P, current)
        self.draw_side(P, tr, current)
        self.layout(tr)
        tr.commit(text, title=title, level=level, lecture=self.lecture, notes=notes)

    # --- опис операцій ---
    def op_short(self, P, op):
        if op["kind"] == "relabel":
            return f"Relabel {P.R.name(op['u'])}"
        return f"Push {ename(P.R, op['u'], op['v'])}"

    def op_text(self, P, op):
        R = P.R
        if op["kind"] == "relabel":
            mins = ", ".join(R.name(v) for v in op["argmin"])
            return (f"Relabel {R.name(op['u'])}: h = min h нащадків у G_f + 1 = {op['min']} + 1 = {op['new']} "
                    f"(було {op['old']}; мінімум — {mins}).")
        u, v, d = op["u"], op["v"], op["delta"]
        kind = "насичувальний (δ = c_f)" if op["sat"] else f"дезактивуючий (δ = e_{R.name(u)})"
        s = (f"Push {ename(R, u, v)}: δ = {fmt(d)}, {kind}. e_{R.name(u)} = {fmt(P.e[u])}, "
             f"e_{R.name(v)} = {fmt(P.e[v])}.")
        if op["removed"]:
            s += f" Дуга {R.name(u)}→{R.name(v)} зникає з G_f."
        if op["added"]:
            s += f" З'являється дуга {R.name(v)}→{R.name(u)}."
        return s

    def op_explain(self, tr, P, op):
        """Рядки explain однієї операції: умова, формула, оновлення c_f / e / h [сл.101–102]."""
        R = P.R
        if op["kind"] == "relabel":
            u = R.name(op["u"])
            kids = ", ".join(f"{R.name(v)} (h={h})" for v, h in op["children"])
            tr.explain(f"Relabel {u}", "heading", 1)
            if self.cond_lower:
                cond = f"жоден з нащадків {u} у G_f не нижчий за {u} (h_{u} = {op['old']})"
            else:
                cond = f"з {u} не виходить жодної припустимої дуги (c_f > 0, h_{u} = h_v + 1; h_{u} = {op['old']})"
            tr.explain(f"Умова: {u} переповнена (e_{u} = {fmt(op['e_u'])} > 0) і {cond}. Нащадки: {kids}.",
                       "check", 2)
            tr.explain([f"h_{u} = min{{h_v : (u,v) ∈ G_f}} + 1 = min(" + ", ".join(str(h) for _, h in op["children"])
                        + f") + 1 = {op['min']} + 1 = ", (str(op["new"]), True)], "formula", 2)
            return
        b = op["before"]
        u, v, d = R.name(op["u"]), R.name(op["v"]), op["delta"]
        tr.explain(f"Push {ename(R, op['u'], op['v'])}", "heading", 1)
        hcond = (f"h_{u} = {b['h_u']} > h_{v} = {b['h_v']}" if self.cond_lower
                 else f"h_{u} = {b['h_u']} = h_{v} + 1 = {b['h_v']} + 1")
        tr.explain(f"Умова: e_{u} = {fmt(b['e_u'])} > 0, c_f({u},{v}) = {fmt(b['cf'])} > 0, {hcond}.", "check", 2)
        kind = ("= c_f — насичувальний, дуга виключається з G_f" if op["sat"]
                else f"= e_{u} — дезактивуючий, {u} стає непереповненою")
        tr.explain([f"δf = min(e_{u}, c_f({u},{v})) = min({fmt(b['e_u'])}, {fmt(b['cf'])}) = ", (fmt(d), True),
                    f" {kind}"], "formula", 2)
        tr.explain([f"c_f({u},{v}) = {fmt(b['cf'])} − {fmt(d)} = ", (fmt(b["cf"] - d), True),
                    f"; c_f({v},{u}) = {fmt(b['back'])} + {fmt(d)} = ", (fmt(b["back"] + d), True)]
                   + ([" (дугу створено)"] if op["added"] else []), "formula", 2)
        tr.explain([f"e_{u} = {fmt(b['e_u'])} − {fmt(d)} = ", (fmt(b["e_u"] - d), True),
                    f"; e_{v} = {fmt(b['e_v'])} + {fmt(d)} = ", (fmt(b["e_v"] + d), True)], "formula", 2)

    def run_pass(self, tr, P, u, decide, title_prefix, tail=None, lead=""):
        """Прохід вершини u. decide() повертає наступну операцію як функцію без аргументів
        (виконує й повертає op) або None. Кожна операція, крім останньої, — дрібний крок (знімок
        одразу після неї); останню записує кадр з усіма змінами проходу. tail() — текст у кінці
        кадру (викликається після проходу). Повертає список операцій."""
        ops, arcs, removed, relabeled = [], [], [], set()
        pending = None
        nu = P.R.name(u)
        tr.explain(f"Вершина {nu}: h_{nu} = {P.h[u]}, e_{nu} = {fmt(P.e[u])} > 0 — переповнена."
                   + (f" {self.pass_why}" if self.pass_why else ""), "heading")
        if lead:
            tr.explain(lead, indent=1)
        while True:
            act = decide()
            if act is None:
                break
            if pending is not None:
                self._detail(tr, P, u, pending, title_prefix)
            op = act()
            ops.append(op)
            pending = op
            if op["kind"] == "relabel":
                relabeled.add(u)
            else:
                arcs += op["arcs"]
                if op["removed"]:
                    removed.append((op["u"], op["v"]))
        if not ops:
            return ops
        title = self.pass_title(P, ops)
        body = (lead + " " if lead else "") + " ".join(self.op_text(P, op) for op in ops)
        tail_text = tail() if tail else ""
        self.op_explain(tr, P, ops[-1])
        if tail_text:
            tr.explain(tail_text)
        self.frame(tr, P, body + (" " + tail_text if tail_text else ""), f"{title_prefix}{title}",
                   current=u, arcs=arcs, removed=removed, relabeled=relabeled)
        return ops

    def _detail(self, tr, P, u, op, title_prefix):
        """Дрібний крок однієї операції. Стан уже після op, тож малюємо його зміни."""
        arcs = op.get("arcs", [])
        removed = [(op["u"], op["v"])] if op["kind"] == "push" and op["removed"] else []
        rel = {u} if op["kind"] == "relabel" else set()
        self.op_explain(tr, P, op)
        self.frame(tr, P, self.op_text(P, op), f"{title_prefix}{self.op_short(P, op)}", level="detail",
                   current=u, arcs=arcs, removed=removed, relabeled=rel)

    def pass_title(self, P, ops):
        parts = []
        # порядок як у проході: relabel-и й push-і чергуються (A18/A19), тож групуємо послідовності
        cur_kind, cur = None, []
        for o in ops:
            k = o["kind"]
            if k != cur_kind and cur:
                parts.append(", ".join(cur))
                cur = []
            cur_kind = k
            cur.append(self.op_short(P, o))
        if cur:
            parts.append(", ".join(cur))
        return "; ".join(parts)

    # --- розрядка (A18, A19; с.28, сл.109) ---
    def discharge_decider(self, P, u, on_push=None):
        """Один прохід розрядки u: якщо з u не виходить жодної припустимої дуги (c_f > 0, h_u = h_v + 1) —
        Relabel u (припустимий підйом, сл.108); далі перебір усіх сусідів і Push по припустимих дугах,
        поки u переповнена. «Перебір без жодного Push → підйом» (сл.109) — те саме, бо Push нових
        припустимих дуг не створює (сл.108), тож порожній перебір окремим кадром не пишеться."""
        state = {"first": True, "i": 0}

        def admissible(v):
            return P.cf(u, v) > 0 and P.h[u] == P.h[v] + 1

        def decide():
            if not P.overflowing(u):
                return None
            if state["first"]:
                state["first"] = False
                if not any(admissible(v) for v in P.nbrs[u]):
                    return lambda: P.relabel(u)
            nb = P.nbrs[u]
            while state["i"] < len(nb):
                v = nb[state["i"]]
                state["i"] += 1
                if admissible(v):
                    def act(v=v):
                        was = P.overflowing(v)
                        op = P.push(u, v)
                        if on_push and not was and P.overflowing(v):
                            on_push(v)
                        return op
                    return act
            return None
        return decide

    def discharge(self, tr, P, u, prefix, on_push=None, finish=None, lead=""):
        """Розрядка u (сл.109): проходи, доки u переповнена. finish(h0) — текст у кінці останнього кадру."""
        h0, ops = P.h[u], []
        while P.overflowing(u):
            def tail():
                return finish(h0) if (finish and not P.overflowing(u)) else ""
            got = self.run_pass(tr, P, u, self.discharge_decider(P, u, on_push), prefix, tail=tail,
                                lead=lead if not ops else "")
            if not got:
                raise Problem(f"Розрядка {P.R.name(u)}: жодної операції не виконано")
            ops += got
        return ops

    # --- алгоритм ---
    def run(self, graph, params, tr):
        p = resolve_st(self, graph, params)
        s, t = p["source"], p["target"]
        mode = p.get("vertex_order") or "name"
        self.dash = bool(p.get("dash_reverse"))
        P = Preflow(graph, s, t, mode)
        R = P.R
        tr.warnings.extend(w for w in R.warnings if w not in tr.warnings)
        self.P = P
        network_panel(tr, "G", "Transport network, G", R, label="c")
        self.setup(P, p, tr)
        changed = P.preflow()
        notes = [{"text": w} for w in R.warnings] or None
        sat = ", ".join(f"{R.name(u)}→{R.name(v)} {fmt(R.cap[(u, v)])}" for (u, v) in changed[::2])
        tr.explain("Push-relabel (Голдберг–Тар'ян) [лк11-12 с.19–21]: кожна вершина має висоту h_u, передпотік тече "
                   "лише згори вниз. Поки можна — виконуємо push (переповнена u, дуга (u,v) у G_f, v нижче) або "
                   "relabel (переповнена u, жоден нащадок не нижчий — h_u = min h_v + 1).")
        tr.explain(f"Ініціалізація [сл.100]: h_{R.name(s)} = V = {P.V}, h_v = 0 для решти; f(s,u) = c(s,u) — дуги з "
                   f"{R.name(s)} насичуються:", "formula")
        for (u, v) in changed[::2]:
            tr.explain([f"f({R.name(u)},{R.name(v)}) = c = {fmt(R.cap[(u, v)])} ⇒ c_f({R.name(u)},{R.name(v)}) = 0, "
                        f"c_f({R.name(v)},{R.name(u)}) = {fmt(R.cap[(u, v)])}, e_{R.name(v)} = ", (fmt(P.e[v]), True)],
                       "formula", 1)
        tr.explain("Переповнені (e > 0): " + (", ".join(f"{R.name(v)} (e={fmt(P.e[v])})" for v in P.active()) or "немає")
                   + ".")
        self.frame(tr, P, f"h({R.name(s)}) = V = {P.V}, решта висот 0. Насичуємо всі дуги з {R.name(s)}: {sat}. "
                          f"Переповнені: {', '.join(R.name(v) for v in P.active()) or 'немає'}.",
                   "Initial saturating preflow from " + R.name(s), arcs=changed, notes=notes,
                   relabeled=())
        self.loop(P, p, tr)

        # кінець: переповнених вершин немає — передпотік є потоком (сл.105, п.9)
        flows = P.flows()
        total = R.value(flows)
        tr.explain("Переповнених вершин немає ⇒ передпотік є потоком [сл.99, сл.105 п.9].", "check")
        explain_flows(tr, R, flows, total, step="Потоки")
        c0 = P.counters()
        tr.explain(f"Операцій: {c0['операцій']} — {c0['насичувальні push']} насичувальних push, "
                   f"{c0['дезактивуючі push']} дезактивуючих, {c0['relabel']} relabel.", "result", 1)
        F = tr.graph("F", title="Network flow", directed=True, layout="main")
        for v in R.order:
            ref = F.add_vertex(v)
            if R.name(v) != v:
                ref.label(R.name(v))
        terminals(F, R)
        for pr in R.orig:
            f = flows[pr]
            if f > 0:
                F.add_edge(arc(*pr), *pr).label(fmt(f)).attr(f=f, c=R.cap[pr]).state("flow")
        self.draw_Gf(tr, P)
        self.draw_vars(tr, P)
        tr.vars("vars").set(потік=total)
        tr.layout(("column", [("row", ["Gf", "F"]), ("row", ["vars"])]))
        parts = [f"{R.name(u)}→{R.name(v)} {fmt(f)}" for (u, v), f in flows.items() if f > 0]
        c = P.counters()
        tr.commit(f"Переповнених вершин немає — передпотік є потоком (сл.105, п.9). f(u,v) = max{{0; c(u,v) − c_f(u,v)}}. "
                  f"Максимальний потік {R.name(s)}→{R.name(t)} = {fmt(total)}. Операцій: {c['операцій']} "
                  f"({c['насичувальні push']} насичувальних push, {c['дезактивуючі push']} дезактивуючих, "
                  f"{c['relabel']} relabel; початкове насичення дуг з {R.name(s)} не лічиться). Потоки: "
                  + ", ".join(parts) + ".", title="Network flow", lecture="лк11-12 с.23 (сл.104)")
        res = {"max_flow": total, "flows": {arc(u, v): f for (u, v), f in flows.items() if f > 0},
               "heights": {R.name(v): h for v, h in P.h.items()},
               "counts": {"saturating": P.sat, "nonsaturating": P.nonsat, "relabels": P.relabels},
               "ops": [self._op_str(P, o) for o in P.ops], "source": s, "target": t}
        res.update(self.extra_result(P))
        return res

    @staticmethod
    def _op_str(P, o):
        R = P.R
        if o[0] == "relabel":
            return f"relabel {R.name(o[1])} {o[3]}"
        return f"push {R.name(o[1])} {R.name(o[2])} {fmt(o[3])}"


__all__ = ["Preflow", "PushRelabelBase", "pr_params", "ename", "Param", "Problem", "LECTURE", "fmt"]
