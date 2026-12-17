// Спільне для рендерерів: екранування, оцінка ширини тексту, rich-текст → <tspan>.
export const esc = (s) => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
export const textW = (s, size) => [...String(s)].length * size * 0.58;
export const shown = (v) => v === "inf" ? "∞" : v === null || v === undefined ? "" : String(v);
export const segs = (rich) => rich == null ? [] : typeof rich === "string" || typeof rich === "number" ? [{text: shown(rich), state: []}] : rich.map(s => ({text: shown(s.text), state: s.state || []}));
export const plain = (rich) => segs(rich).map(s => s.text).join("");
export const num = (x) => Math.round(x * 10) / 10;

// rich → <tspan>…; baseFill — колір за замовчуванням (напр. колір мітки вершини)
export function richSpans(rich, theme, baseFill) {
  return segs(rich).map(s => {
    const st = theme.style("text", s.state);
    const fill = s.state.length ? st.fill : (baseFill || st.fill);
    const w = st.weight && st.weight !== 400 ? ` font-weight="${st.weight}"` : "";
    const o = st.opacity != null && st.opacity !== 1 ? ` opacity="${st.opacity}"` : "";
    return `<tspan fill="${esc(fill)}"${w}${o}>${esc(s.text)}</tspan>`;
  }).join("");
}

// Перенесення рядка за шириною (для підпису кроку)
export function wrap(text, maxW, size) {
  const words = String(text).split(/\s+/), lines = [];
  let cur = "";
  for (const w of words) {
    const t = cur ? cur + " " + w : w;
    if (textW(t, size) > maxW && cur) { lines.push(cur); cur = w; } else cur = t;
  }
  if (cur) lines.push(cur);
  return lines;
}

export function panelTitle(title, x, y, theme) {
  return title ? `<text x="${num(x)}" y="${num(y + 13)}" font-size="13" fill="${esc(theme.color("muted"))}">${esc(title)}</text>` : "";
}
