// «Експорт ітерацій»: один HTML-документ для друку / PDF (ARCHITECTURE §8.2).
// На початку — граф, алгоритм і параметри; далі для кожного вибраного кроку — номер, caption,
// SVG і explain; наприкінці — результат. Документ самодостатній: стилі й SVG усередині.
import {esc, plain} from "../render/util.js";
import {explainHtml, richHtml, EXPLAIN_CSS} from "../render/explain.js";
import {svgForExport} from "./svg.js";

const shown = (v) => v === "inf" ? "∞" : v === null || v === undefined || v === "" ? "—" : String(v).replace(/^-/, "−");

function paramsRows(trace, algoMeta) {
  const defs = (algoMeta && algoMeta.params) || [];
  const keys = Object.keys(trace.params || {});
  return keys.map(k => {
    const d = defs.find(p => p.key === k);
    let v = trace.params[k];
    const opt = d && d.options && d.options.find(o => String(o.value) === String(v));
    if (opt) v = opt.label; else if (typeof v === "boolean") v = v ? "так" : "ні";
    return `<tr><th>${esc(d ? d.label : k)}</th><td>${esc(shown(v))}</td></tr>`;
  }).join("");
}

function graphText(input) {
  if (!input || !input.edges) return "";
  const arrow = input.directed ? "→" : "–";
  const lab = (v) => (input.labels && input.labels[v]) || v;
  return input.edges.map(e => `${lab(e.u)} ${arrow} ${lab(e.v)}: ${shown(e.attrs && e.attrs.w)}`).join("\n");
}

// opts: {trace, indices, svgOf(step) → svg, algoMeta, resultText, firstSvg}
export function buildIterationsDoc({trace, indices, svgOf, algoMeta, resultText}) {
  const t = trace, a = t.algorithm;
  const frames = t.steps.filter(s => s.level === "frame").map(s => s.i);
  const nV = (t.input && t.input.vertices || []).length, nE = (t.input && t.input.edges || []).length;
  const first = t.steps[0];
  const steps = indices.map(i => t.steps[i]).map(s => {
    const k = frames.indexOf(s.i);
    const num = k >= 0 ? `Кадр ${k + 1} · крок ${s.i}` : `Крок ${s.i} (дрібний)`;
    const notes = (s.notes || []).map(n => `<p class="note">${n.q ? `<b>${esc(n.q)}</b> ` : ""}${esc(n.text)}</p>`).join("");
    const ex = explainHtml(s.explain) || `<p class="muted">Пояснення для цього кроку немає.</p>`;
    return `<section class="step"><header><span class="num">${esc(num)}</span>` +
      `<h2>${esc(s.caption.title || "Крок " + s.i)}</h2>${s.lecture ? `<span class="lec">Слайд: ${esc(s.lecture)}</span>` : ""}</header>` +
      `<p class="cap">${richHtml(s.caption.text)}</p>` +
      `<figure>${svgForExport(svgOf(s, {caption: false})).replace(/^<\?xml[^>]*>\s*/, "")}</figure>` +
      `<div class="ex"><h3>Пояснення</h3>${ex}${notes}</div></section>`;
  }).join("");
  const last = t.steps[t.steps.length - 1];
  const resLines = (last.explain || []).filter(l => l.kind === "result");
  const today = new Date();
  const date = `${String(today.getDate()).padStart(2, "0")}.${String(today.getMonth() + 1).padStart(2, "0")}.${today.getFullYear()}`;
  return `<!DOCTYPE html>
<html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(a.spec)}. ${esc(a.title)} — ітерації</title>
<style>
body{margin:0;background:#fff;color:#18222d;font:15px/1.5 system-ui,"Segoe UI",sans-serif}
main{max-width:1000px;margin:0 auto;padding:24px 20px 40px}
h1{font-size:26px;line-height:1.15;margin:0 0 4px}.sub{color:#5d6b79;margin:0 0 18px}
h2{font-size:18px;margin:0}h3{font-size:13px;color:#5d6b79;margin:10px 0 4px;font-weight:600}
table{border-collapse:collapse;font-size:14px}th,td{border:1px solid #d6dee7;padding:4px 10px;text-align:left;vertical-align:top}th{background:#f3f6f9;font-weight:600}
pre{font:13px/1.4 ui-monospace,Consolas,monospace;background:#f6f8fa;border:1px solid #d6dee7;border-radius:6px;padding:8px 10px;white-space:pre-wrap;columns:2 14em;margin:6px 0}
.intro{display:grid;gap:14px;grid-template-columns:minmax(0,1fr) minmax(0,1fr);align-items:start}
@media(max-width:700px){.intro{grid-template-columns:minmax(0,1fr)}}
figure{margin:8px 0;text-align:center}figure svg{max-width:100%;height:auto}
.step{border-top:2px solid #2F6FB0;padding-top:12px;margin-top:26px}
.step header{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:baseline}
.num{font-weight:700;color:#2F6FB0}.lec{color:#5d6b79;font-size:13px}
.cap{margin:6px 0}.muted{color:#5d6b79}.note{font-size:13px;background:#fff8e1;border-left:3px solid #e0a800;padding:4px 8px;margin:6px 0}
.result{border-top:2px solid #1c7a43;margin-top:30px;padding-top:12px}
.bar{position:sticky;top:0;background:#fff;border-bottom:1px solid #d6dee7;padding:8px 20px;display:flex;gap:10px;align-items:center}
.bar button{font:inherit;min-height:40px;padding:6px 14px;border:1px solid #2F6FB0;background:#2F6FB0;color:#fff;border-radius:8px;cursor:pointer}
${EXPLAIN_CSS}
@media print{.bar{display:none}main{padding:0;max-width:none}.step{break-before:page;border-top:0;margin-top:0}
 .step header,.cap{break-after:avoid}figure{break-inside:avoid}.result{break-before:page}figure svg{max-height:62vh;width:auto}
 .ex li{break-inside:avoid}@page{size:A4;margin:14mm}}
</style></head><body>
<div class="bar"><button type="button" onclick="window.print()">Друк / зберегти як PDF</button><span>${indices.length} кроків · ${esc(date)}</span></div>
<main>
<h1>${esc(a.spec)}. ${esc(a.title)}</h1>
<p class="sub">Ітерації алгоритму: ${indices.length} вибраних кроків з ${t.steps.length} (кадрів лекції — ${frames.length}). SMGN · ${esc(date)}</p>
<div class="intro">
 <div><h3>Алгоритм і параметри</h3><table><tr><th>Алгоритм</th><td>${esc(a.spec)}. ${esc(a.title)}</td></tr>${algoMeta && algoMeta.lecture ? `<tr><th>Лекція</th><td>${esc(algoMeta.lecture)}</td></tr>` : ""}${paramsRows(t, algoMeta)}</table>
 ${t.warnings && t.warnings.length ? `<p class="note">${esc(t.warnings.join("; "))}</p>` : ""}</div>
 <div><h3>Граф: ${nV} вершин, ${nE} ${t.input && t.input.directed ? "дуг (орієнтований)" : "ребер (неорієнтований)"}</h3><pre>${esc(graphText(t.input))}</pre></div>
</div>
<figure>${svgForExport(svgOf(first, {caption: false})).replace(/^<\?xml[^>]*>\s*/, "")}</figure>
${steps}
<section class="result"><h2>Результат</h2>
${resLines.length ? explainHtml(resLines) : ""}
<p>${esc(resultText || "")}</p></section>
</main></body></html>`;
}

export const stepTitle = (s) => (s.caption.title || "Крок " + s.i) + ": " + plain(s.caption.text);
