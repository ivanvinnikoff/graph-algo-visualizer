// Панелі vars (змінні кроку) і text.
import {esc, num, richSpans, textW, panelTitle, shown, plain} from "../util.js";

const LH = 22, TITLE = 22;
const valText = (v) => typeof v === "object" && v !== null ? plain(v) : shown(v);

export const varsRenderer = {
  measure(p) { return {w: Math.max(160, ...p.items.map(i => textW(i.name + " = " + valText(i.value), 14) + 10)), h: TITLE + LH * Math.max(1, p.items.length)}; },
  draw(p, ctx, x0, y0) {
    const {theme} = ctx;
    const out = [panelTitle(p.title, x0, y0, theme)];
    p.items.forEach((it, k) => {
      const v = typeof it.value === "object" && it.value !== null ? it.value : shown(it.value);
      out.push(`<text x="${num(x0)}" y="${num(y0 + TITLE + 16 + k * LH)}" font-size="14">${richSpans([{text: it.name + " = ", state: []}], theme)}${richSpans(v, theme)}</text>`);
    });
    return out.join("");
  },
};

export const textRenderer = {
  measure(p) { return {w: Math.min(520, textW(plain(p.text), 14) + 10), h: LH + 4}; },
  draw(p, ctx, x0, y0) { return `<text x="${num(x0)}" y="${num(y0 + 16)}" font-size="14">${richSpans(p.text, ctx.theme)}</text>`; },
};
