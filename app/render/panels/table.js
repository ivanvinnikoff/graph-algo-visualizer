// Панель table (і matrix): клітинки зі станами; ∞ — «inf» у даних.
import {esc, num, richSpans, textW, panelTitle, shown} from "../util.js";

const RH = 26, TITLE = 22, FS = 14;
const cellV = (c) => c !== null && typeof c === "object" && !Array.isArray(c) ? c : {v: c};

function grid(p) {
  const header = p.type === "matrix" ? ["", ...p.cols] : p.columns;
  const rows = p.type === "matrix" ? p.rows.map((r, i) => [r, ...p.cells[i]]) : p.rows;
  const ncol = Math.max(header.length, ...rows.map(r => r.length));
  const widths = Array.from({length: ncol}, (_, j) => Math.max(28,
    textW(typeof header[j] === "string" ? header[j] : "", FS) + 14,
    ...rows.map(r => textW(shown(cellV(r[j]).v), FS) + 14)));
  return {header, rows, widths};
}

export const tableRenderer = {
  measure(p) { const g = grid(p); return {w: g.widths.reduce((a, b) => a + b, 0) + 2, h: TITLE + RH * (g.rows.length + 1) + 4}; },
  draw(p, ctx, x0, y0) {
    const {theme} = ctx;
    const g = grid(p);
    const out = [panelTitle(p.title, x0, y0, theme)];
    const line = esc(theme.color("line")), ink = esc(theme.color("ink"));
    let y = y0 + TITLE, x = x0;
    const totalW = g.widths.reduce((a, b) => a + b, 0);
    out.push(`<rect x="${num(x0)}" y="${num(y)}" width="${num(totalW)}" height="${RH}" fill="#eef3f8"/>`);
    g.widths.forEach((w, j) => {
      out.push(`<text x="${num(x + w / 2)}" y="${num(y + 18)}" font-size="${FS}" font-weight="600" text-anchor="middle" fill="${ink}">${richSpans(g.header[j] ?? "", theme)}</text>`);
      x += w;
    });
    for (const r of g.rows) {
      y += RH; x = x0;
      g.widths.forEach((w, j) => {
        const c = cellV(r[j]);
        const st = theme.style("cell", c.state);
        if (st.bg && st.bg !== theme.color("paper")) out.push(`<rect x="${num(x)}" y="${num(y)}" width="${num(w)}" height="${RH}" fill="${esc(st.bg)}"/>`);
        const head = j === 0;
        out.push(`<text x="${num(x + w / 2)}" y="${num(y + 18)}" font-size="${FS}" text-anchor="middle" fill="${esc(st.fill)}" font-weight="${head ? 600 : st.weight}">${esc(shown(c.v))}${c.tip ? `<title>${esc(c.tip)}</title>` : ""}</text>`);
        x += w;
      });
    }
    // сітка
    x = x0;
    for (const w of [0, ...g.widths]) { x += w; out.push(`<line x1="${num(x)}" y1="${num(y0 + TITLE)}" x2="${num(x)}" y2="${num(y + RH)}" stroke="${line}"/>`); }
    for (let i = 0; i <= g.rows.length + 1; i++) out.push(`<line x1="${num(x0)}" y1="${num(y0 + TITLE + i * RH)}" x2="${num(x0 + totalW)}" y2="${num(y0 + TITLE + i * RH)}" stroke="${line}"/>`);
    return out.join("");
  },
};
