// Обхід Composite-дерева панелей → один <svg> (і для екрана, і для експорту).
import {RENDERERS} from "./registry.js";
import {esc, num, wrap, richSpans, plain} from "./util.js";

const GAP = 28, MARGIN = 20;

function measure(node, ctx) {
  if (node.children) {
    const kids = node.children.map(c => measure(c, ctx));
    const row = node.type === "row" && !ctx.stack;   // вузький екран: рядки стають стовпцями
    const w = row ? kids.reduce((a, k) => a + k.w, 0) + GAP * (kids.length - 1) : Math.max(0, ...kids.map(k => k.w));
    const h = row ? Math.max(0, ...kids.map(k => k.h)) : kids.reduce((a, k) => a + k.h, 0) + GAP * (kids.length - 1);
    return {node, w, h, kids, row};
  }
  const r = RENDERERS[node.type];
  if (!r) return {node, w: 220, h: 24, missing: true};
  return {node, ...r.measure(node, ctx)};
}

function draw(m, ctx, x, y, boxes) {
  if (m.kids) {
    let cx = x, cy = y;
    return m.kids.map(k => {
      const s = draw(k, ctx, cx, cy, boxes);
      if (m.row) cx += k.w + GAP; else cy += k.h + GAP;
      return s;
    }).join("");
  }
  if (m.missing) return `<text x="${x}" y="${y + 16}" font-size="13" fill="red">Невідомий тип панелі: ${esc(m.node.type)}</text>`;
  boxes.push({panel: m.node.id, type: m.node.type, x, y, w: m.w, h: m.h});
  return `<g data-box="${esc(m.node.id)}">${RENDERERS[m.node.type].draw(m.node, ctx, x, y)}</g>`;
}

// step — повний знімок (§4.4); повертає {svg, w, h, boxes}
export function renderStep(step, ctx, {caption = true} = {}) {
  const root = step.panels.length === 1 ? step.panels[0] : {type: "row", children: step.panels};
  const m = measure(root, ctx);
  const W = Math.max(m.w + 2 * MARGIN, 520);
  let head = "", top = MARGIN;
  if (caption) {
    const title = step.caption.title || `Крок ${step.i}`;
    const lines = wrap(plain(step.caption.text), W - 2 * MARGIN, 15);
    head = `<text x="${MARGIN}" y="${top + 18}" font-size="18" font-weight="700" fill="${esc(ctx.theme.color("ink"))}">${esc(title)}</text>` +
      lines.map((l, i) => `<text x="${MARGIN}" y="${top + 44 + i * 21}" font-size="15" fill="${esc(ctx.theme.color("ink"))}">${esc(l)}</text>`).join("");
    top += 44 + lines.length * 21;
  }
  const boxes = [];
  const body = draw(m, ctx, MARGIN, top, boxes);
  const H = top + m.h + MARGIN;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${num(W)} ${num(H)}" width="${num(W)}" height="${num(H)}" font-family="${esc(ctx.theme.font)}">` +
    `<rect width="100%" height="100%" fill="#ffffff"/>${head}${body}</svg>`;
  return {svg, w: W, h: H, boxes};
}
