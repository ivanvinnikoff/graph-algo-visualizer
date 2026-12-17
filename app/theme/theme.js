// Тема: смислові стани → стилі. Стиль = base + правила станів від нижчого пріоритету до вищого.
export class Theme {
  constructor(json) { this.t = json; }
  get name() { return this.t.name; }
  get font() { return this.t.font; }
  color(v) { return v != null && this.t.tokens[v] !== undefined ? this.t.tokens[v] : v; }
  style(kind, states) {
    const rules = this.t[kind] || {};
    const st = [...(states || [])];
    const pr = this.t.priority && this.t.priority[kind];
    if (pr) st.sort((a, b) => rank(pr, b) - rank(pr, a));   // нижчий пріоритет — раніше
    const out = {...(rules.base || {})};
    for (const s of st) Object.assign(out, rules[s] || {});
    for (const k of ["fill", "stroke", "text", "badgeFill", "labelFill", "bg"]) if (k in out) out[k] = this.color(out[k]);
    return out;
  }
}
function rank(list, s) { const i = list.indexOf(s); return i < 0 ? list.length : i; }
