// Спільна розкладка: позиція за (група розкладки, id вершини), координати 0..1.
// Перетягування в будь-якій панелі змінює позицію в групі; усі панелі групи перемальовуються.
// Збереження — localStorage під smgn.layout.<відбиток графа> (може бути недоступний).
import {circle} from "./auto.js";

export function fingerprint(graph) {
  const s = (graph.directed ? "D|" : "U|") + graph.vertices.join(",") + "|" +
    graph.edges.map(e => e.u + (graph.directed ? ">" : "-") + e.v).sort().join(",");
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return (h >>> 0).toString(36);
}

function findPanel(panels, id) {
  for (const p of panels || []) {
    if (p.id === id) return p;
    const r = p.children && findPanel(p.children, id);
    if (r) return r;
  }
  return null;
}

export class LayoutStore {
  constructor() { this.groups = {}; this.key = null; this.subs = []; this.preset = null; }
  on(fn) { this.subs.push(fn); }
  emit() { for (const fn of this.subs) fn(); }

  // Початкові позиції: збережені користувачем → позиції прикладу → автоматичні.
  // extra — позиції прикладу для інших груп розкладки ({"johnson.tree": {...}}).
  load(graph, preset, extra) {
    this.key = "smgn.layout." + fingerprint(graph);
    this.preset = preset && graph.vertices.every(v => preset[v]) ? preset : null;
    this.extra = this.preset && extra ? extra : null;
    let saved = null;
    try { saved = JSON.parse(localStorage.getItem(this.key) || "null"); } catch { saved = null; }
    this.groups = this.initial(graph);
    if (saved) for (const [g, pos] of Object.entries(saved)) this.groups[g] = {...(this.groups[g] || {}), ...pos};
    this.emit();
  }
  initial(graph) {
    const groups = {main: {...(this.preset || circle(graph.vertices))}};
    for (const [g, pos] of Object.entries(this.extra || {})) groups[g] = {...pos};
    return groups;
  }
  // Вершини, що з'являються під час траси (події add_vertex з hint, ARCHITECTURE §6):
  // centroid(near) + (dx, dy) у координатах розкладки 0..1. Збережені/прикладні позиції не чіпає.
  place(trace) {
    for (const step of trace.steps) for (const ev of step.events || []) {
      if (ev.op === "merge_vertices" && ev.into) {
        // злиття (A11): нова вершина — у центроїді from; ланцюжок злиттів — центроїд центроїдів
        const panel = findPanel(step.panels, ev.panel);
        const grp = panel ? panel.layout : "main";
        const g = this.groups[grp] || (this.groups[grp] = {});
        if (g[ev.into]) continue;
        const pts = (Array.isArray(ev.from) ? ev.from : [ev.from]).map(v => g[v] || (grp !== "main" && this.groups.main && this.groups.main[v])).filter(Boolean);
        if (pts.length) g[ev.into] = [pts.reduce((a, p) => a + p[0], 0) / pts.length, pts.reduce((a, p) => a + p[1], 0) / pts.length];
        continue;
      }
      if (ev.op !== "add_vertex" || !ev.id) continue;
      const panel = findPanel(step.panels, ev.panel);
      const g = this.groups[panel ? panel.layout : "main"] || (this.groups[panel ? panel.layout : "main"] = {});
      if (g[ev.id]) continue;
      const near = (ev.hint && ev.hint.near || []).map(v => g[v]).filter(Boolean);
      const pts = near.length ? near : Object.values(g);
      const c = pts.length ? [pts.reduce((a, p) => a + p[0], 0) / pts.length, pts.reduce((a, p) => a + p[1], 0) / pts.length] : [0.5, 0.5];
      const dx = (ev.hint && ev.hint.dx) || 0, dy = (ev.hint && ev.hint.dy) || 0;
      g[ev.id] = [Math.min(1.08, Math.max(-0.08, c[0] + dx)), Math.min(1.08, Math.max(-0.08, c[1] + dy))];
    }
  }
  get(group, id) {
    const g = this.groups[group] || (this.groups[group] = {});
    if (!g[id] && group !== "main" && this.groups.main && this.groups.main[id]) g[id] = [...this.groups.main[id]];  // inherit: main
    if (!g[id]) {   // вершина, якої не було на старті: біля центру (без подій merge/split)
      const pts = Object.values(g);
      const c = pts.length ? [pts.reduce((a, p) => a + p[0], 0) / pts.length, pts.reduce((a, p) => a + p[1], 0) / pts.length] : [0.5, 0.5];
      g[id] = [c[0] + 0.05 * (pts.length % 3), c[1] + 0.05];
    }
    return g[id];
  }
  set(group, id, xy) {
    (this.groups[group] || (this.groups[group] = {}))[id] = [Math.min(1.08, Math.max(-0.08, xy[0])), Math.min(1.08, Math.max(-0.08, xy[1]))];
    this.emit();
  }
  save() { try { localStorage.setItem(this.key, JSON.stringify(this.groups)); } catch { /* недоступний */ } }
  reset(graph) {
    try { localStorage.removeItem(this.key); } catch { /* */ }
    this.groups = this.initial(graph);
    this.emit();
  }
  toJSON() { return this.groups; }
}
