// Панель graph: вершини, ребра/дуги, мітки (badge), зустрічні дуги — дугами. Позиції — зі спільної розкладки.
import {esc, num, richSpans, textW, panelTitle, plain} from "../util.js";

const W = 440, H = 360, PAD = 46, TITLE = 22;

export const graphRenderer = {
  measure() { return {w: W, h: H + TITLE}; },
  draw(p, ctx, x0, y0) {
    const {theme, layout, hover} = ctx;
    const ids = Object.keys(p.vertices);
    const pos = {};
    for (const id of ids) {
      const [nx, ny] = layout.get(p.layout, id);
      pos[id] = [x0 + PAD + nx * (W - 2 * PAD), y0 + TITLE + PAD + ny * (H - 2 * PAD)];
    }
    const cx = ids.reduce((a, id) => a + pos[id][0], 0) / Math.max(ids.length, 1);
    const cy = ids.reduce((a, id) => a + pos[id][1], 0) / Math.max(ids.length, 1);
    const out = [panelTitle(p.title, x0, y0, theme)];
    const hasPair = (u, v) => Object.values(p.edges).some(e => e.u === v && e.v === u);
    const R = theme.style("vertex", []).r || 17;

    // ребра
    const labels = [];
    for (const [eid, e] of Object.entries(p.edges)) {
      if (!pos[e.u] || !pos[e.v]) continue;
      const hl = hover && hover.panel === p.id && hover.edge === eid;
      const st = theme.style("edge", hl ? [...(e.state || []), "selected"] : e.state);
      const [x1, y1] = pos[e.u], [x2, y2] = pos[e.v];
      const dash = st.dash ? ` stroke-dasharray="${st.dash}"` : "";
      const op = st.opacity != null && st.opacity !== 1 ? ` opacity="${st.opacity}"` : "";
      let path, lx, ly, ang, anchor = "middle";
      if (e.u === e.v) {   // петля
        path = `M${num(x1 - 8)},${num(y1 - R + 2)} C${num(x1 - 30)},${num(y1 - R - 40)} ${num(x1 + 30)},${num(y1 - R - 40)} ${num(x1 + 8)},${num(y1 - R + 2)}`;
        lx = x1; ly = y1 - R - 34; ang = null;
      } else {
        const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1, ux = dx / len, uy = dy / len;
        const bend = p.directed && hasPair(e.u, e.v) ? 22 : 0;    // зустрічні дуги розводимо
        const mx = (x1 + x2) / 2 - uy * bend, my = (y1 + y2) / 2 + ux * bend;
        const sx = x1 + ux * R, sy = y1 + uy * R;
        // кінець з урахуванням вигину
        const tx = x2 - mx, ty = y2 - my, tl = Math.hypot(tx, ty) || 1;
        const ex = x2 - (tx / tl) * (R + 1), ey = y2 - (ty / tl) * (R + 1);
        path = bend ? `M${num(sx)},${num(sy)} Q${num(mx)},${num(my)} ${num(ex)},${num(ey)}` : `M${num(sx)},${num(sy)} L${num(ex)},${num(ey)}`;
        lx = bend ? (x1 + x2) / 2 - uy * bend * 0.55 : (x1 + x2) / 2; ly = bend ? (y1 + y2) / 2 + ux * bend * 0.55 : (y1 + y2) / 2;
        // підписи пари зустрічних дуг, що йдуть майже вертикально, — по різні боки (як «0/4 | 0/10» на сл.94)
        if (bend && Math.abs(uy) > 0.7) { anchor = -uy > 0 ? "start" : "end"; lx = (x1 + x2) / 2 - uy * (bend * 0.5 + 3); }
        ang = p.directed ? Math.atan2(ty, tx) : null;
        if (ang !== null) {
          const a = 10, b = 5, bx = ex - Math.cos(ang) * a, by = ey - Math.sin(ang) * a;
          path += ` M${num(ex)},${num(ey)} L${num(bx - Math.sin(ang) * b)},${num(by + Math.cos(ang) * b)} M${num(ex)},${num(ey)} L${num(bx + Math.sin(ang) * b)},${num(by - Math.cos(ang) * b)}`;
        }
      }
      out.push(`<path d="${path}" fill="none" stroke="${esc(st.stroke)}" stroke-width="${st.width}" stroke-linecap="round"${dash}${op} data-edge="${esc(eid)}" data-panel="${esc(p.id)}"><title>${esc(eid)}${e.attrs ? " " + esc(JSON.stringify(e.attrs)) : ""}</title></path>`);
      if (e.label != null && plain(e.label) !== "")
        labels.push(`<text x="${num(lx)}" y="${num(ly + 4)}" font-size="13" text-anchor="${anchor}" paint-order="stroke" stroke="#fff" stroke-width="4" stroke-linejoin="round"${op}>${richSpans(e.label, theme, st.labelFill)}</text>`);
    }
    out.push(...labels);

    // вершини
    for (const id of ids) {
      const v = p.vertices[id], [x, y] = pos[id];
      const hl = hover && hover.panel === p.id && hover.vertex === id;
      const st = theme.style("vertex", hl ? [...(v.state || []), "selected"] : v.state);
      const dash = st.dash ? ` stroke-dasharray="${st.dash}"` : "";
      const op = st.opacity != null && st.opacity !== 1 ? ` opacity="${st.opacity}"` : "";
      const label = v.label != null ? plain(v.label) : id;
      const tip = id + (v.attrs ? " " + JSON.stringify(v.attrs) : "") + (v.tip ? " — " + v.tip : "");
      out.push(`<g data-vertex="${esc(id)}" data-panel="${esc(p.id)}" data-layout="${esc(p.layout)}" style="cursor:grab"${op}>` +
        `<title>${esc(tip)}</title>` +
        `<circle cx="${num(x)}" cy="${num(y)}" r="${st.r}" fill="${esc(st.fill)}" stroke="${esc(st.stroke)}" stroke-width="${st.strokeWidth}"${dash}/>` +
        `<text x="${num(x)}" y="${num(y + 5)}" font-size="${label.length > 2 ? 11 : 15}" text-anchor="middle" fill="${esc(st.text)}">${esc(label)}</text></g>`);
      if (v.badge != null) {
        // мітка — з боку, протилежного центру графа (як на слайдах)
        let dx = x - cx, dy = y - cy; const d = Math.hypot(dx, dy);
        if (d < 1) { dx = 0; dy = -1; } else { dx /= d; dy /= d; }
        const bx = x + dx * (R + 14), by = y + dy * (R + 12);
        const anchor = dx > 0.35 ? "start" : dx < -0.35 ? "end" : "middle";
        const ox = anchor === "start" ? -6 : anchor === "end" ? 6 : 0;
        out.push(`<text x="${num(bx + ox)}" y="${num(by + 5)}" font-size="15" font-weight="600" text-anchor="${anchor}"${op}>${richSpans(v.badge, theme, st.badgeFill)}</text>`);
      }
    }
    return out.join("");
  },
  // клієнтські координати → нормовані позиції розкладки
  toLayout(px, py, x0, y0) { return [(px - x0 - PAD) / (W - 2 * PAD), (py - y0 - TITLE - PAD) / (H - 2 * PAD)]; },
};
