// Форма параметрів зі схеми алгоритму (ARCHITECTURE §3.3). Новий алгоритм не потребує змін тут.
const el = (tag, attrs = {}, kids = []) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== undefined && v !== null) (k === "text" ? e.textContent = v : e.setAttribute(k, v));
  for (const k of kids) e.append(k);
  return e;
};

export function buildParamsForm(container, algo, vertices, values) {
  container.replaceChildren();
  for (const p of algo.params) {
    const id = "param-" + p.key;
    let input;
    if (p.type === "vertex") {
      input = el("select", {id});
      if (p.optional) input.append(el("option", {value: "", text: "—"}));
      for (const v of vertices) input.append(el("option", {value: v, text: v}));
      const want = values[p.key] ?? p.default;
      input.value = want != null && vertices.includes(String(want)) ? String(want) : (p.optional ? "" : vertices[0] || "");
    } else if (p.type === "rule" || p.type === "enum") {
      input = el("select", {id});
      for (const o of p.options || []) input.append(el("option", {value: o.value, text: o.label}));
      input.value = values[p.key] ?? p.default;
    } else if (p.type === "bool") {
      input = el("input", {id, type: "checkbox"}); input.checked = !!(values[p.key] ?? p.default);
    } else {
      input = el("input", {id, type: p.type === "int" || p.type === "float" ? "number" : "text"});
      input.value = values[p.key] ?? p.default ?? "";
    }
    input.dataset.key = p.key; input.dataset.type = p.type;
    const note = p.question ? el("span", {class: "q", title: "Відкрите питання в SPEC.md: значення за замовчуванням — припущення", text: p.question}) : null;
    const lab = el("label", {for: id}, [p.label, ...(note ? [" ", note] : [])]);
    const row = el("div", {class: "field"}, [lab, input]);
    if (p.help) row.append(el("small", {text: p.help}));
    container.append(row);
  }
}

export function readParams(container) {
  const out = {};
  for (const i of container.querySelectorAll("[data-key]")) {
    const t = i.dataset.type;
    out[i.dataset.key] = t === "bool" ? i.checked : t === "int" ? parseInt(i.value, 10) : t === "float" ? parseFloat(i.value) : (i.value === "" ? null : i.value);
  }
  return out;
}
