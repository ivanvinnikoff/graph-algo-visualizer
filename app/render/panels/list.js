// Панель list: множина / черга / стек / купа / послідовність. Елемент може посилатися на вершину (ref).
import {esc, num, richSpans, textW, panelTitle, plain, shown} from "../util.js";

const MAXW = 320, CH = 44, GAP = 6, TITLE = 22;
const BRACKETS = {set: ["{", "}"], queue: ["⟨", "⟩"], stack: ["[", "]"], heap: ["[", "]"], sequence: ["", ""]};

function chips(p) {
  let x = 14, y = 0; const res = [];
  for (const it of p.items) {
    const t = plain(it.text), k = it.key != null ? shown(it.key) : "";
    const w = Math.max(textW(t, 15), textW(k, 11)) + 18;
    if (x + w > MAXW - 14 && x > 14) { x = 14; y += CH + GAP; }
    res.push({it, x, y, w, t, k}); x += w + GAP;
  }
  return {res, h: (p.items.length ? y + CH : CH)};
}

export const listRenderer = {
  measure(p) { return {w: MAXW, h: TITLE + chips(p).h + 8}; },
  draw(p, ctx, x0, y0) {
    const {theme} = ctx;
    const [l, r] = BRACKETS[p.kind] || ["", ""];
    const {res, h} = chips(p);
    const out = [panelTitle(p.title, x0, y0, theme)];
    const top = y0 + TITLE;
    out.push(`<text x="${num(x0)}" y="${num(top + 28)}" font-size="26" fill="${esc(theme.color("ink"))}">${esc(l)}</text>`);
    if (!p.items.length) out.push(`<text x="${num(x0 + 22)}" y="${num(top + 27)}" font-size="14" fill="${esc(theme.color("muted"))}">порожньо</text>`);
    for (const c of res) {
      const st = theme.style("item", c.it.state);
      const ref = c.it.ref ? ` data-ref-panel="${esc(c.it.ref.panel)}"${c.it.ref.vertex ? ` data-ref-vertex="${esc(c.it.ref.vertex)}"` : ""}${c.it.ref.edge ? ` data-ref-edge="${esc(c.it.ref.edge)}"` : ""}` : "";
      const x = x0 + c.x, y = top + c.y;
      out.push(`<g${ref}><rect x="${num(x)}" y="${num(y)}" width="${num(c.w)}" height="${CH - 4}" rx="6" fill="${esc(st.bg)}" stroke="${esc(st.stroke)}" stroke-width="1.5"/>` +
        `<text x="${num(x + c.w / 2)}" y="${num(y + 19)}" font-size="15" text-anchor="middle" font-weight="${st.weight}" fill="${esc(st.fill)}"${st.deco ? ` text-decoration="${st.deco}"` : ""}>${richSpans(c.it.text, theme, st.fill)}</text>` +
        (c.k !== "" ? `<text x="${num(x + c.w / 2)}" y="${num(y + 34)}" font-size="11" text-anchor="middle" fill="${esc(theme.color("muted"))}">${esc(c.k)}</text>` : "") + `</g>`);
    }
    const last = res[res.length - 1];
    const rx = last ? x0 + last.x + last.w + 4 : x0 + 90;
    out.push(`<text x="${num(rx)}" y="${num(top + (last ? last.y : 0) + 28)}" font-size="26" fill="${esc(theme.color("ink"))}">${esc(r)}</text>`);
    return out.join("");
  },
};
