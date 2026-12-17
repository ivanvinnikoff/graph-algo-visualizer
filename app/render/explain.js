// Пояснення кроку (поле explain знімка, ARCHITECTURE §4.6) → HTML. Спільне для сторінки й документа експорту.
import {esc, segs} from "./util.js";

const KIND = {text: "", formula: "", check: "Перевірка", result: "Результат", heading: ""};

export function richHtml(rich) {
  return segs(rich).map(s => s.state.includes("changed") ? `<b class="chg">${esc(s.text)}</b>`
    : s.state.includes("emph") ? `<b>${esc(s.text)}</b>` : esc(s.text)).join("");
}

// lines: [{text: rich, kind?, indent?}] → <ol class="explain">…</ol>; порожньо → ""
export function explainHtml(lines) {
  if (!lines || !lines.length) return "";
  return `<ol class="explain">` + lines.map(l => {
    const k = l.kind || "text", ind = l.indent || 0;
    const tag = KIND[k] ? `<span class="xk">${KIND[k]}</span>` : "";
    return `<li class="x-${k}" style="margin-left:${ind * 1.4}em">${tag}${richHtml(l.text)}</li>`;
  }).join("") + `</ol>`;
}

export const EXPLAIN_CSS = `.explain{list-style:none;margin:0;padding:0;display:grid;gap:3px;font-size:14px;line-height:1.45}
.explain li{overflow-wrap:anywhere}.explain .x-heading{font-weight:700;margin-top:6px}
.explain .x-formula{font-family:ui-monospace,Consolas,monospace;font-size:13px}
.explain .x-result{font-weight:600}.explain .chg{color:#d2382c}
.explain .xk{font:600 11px system-ui,sans-serif;text-transform:none;border-radius:4px;padding:0 5px;margin-right:6px;background:#e3eefa;color:#234b75}
.explain .x-check .xk{background:#fff1c9;color:#6b4e00}.explain .x-result .xk{background:#dff3e6;color:#1c5e36}`;
