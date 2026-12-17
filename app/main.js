// Збирає застосунок: воркер (Python) → траса → плеєр → рендер панелей → експорт.
import {PyClient} from "./bridge/py-client.js";
import {Store} from "./store/store.js";
import {Player} from "./player/player.js";
import {Theme} from "./theme/theme.js";
import {LayoutStore} from "./layout/layout-store.js";
import {renderStep} from "./render/compose.js";
import {RENDERERS} from "./render/registry.js";
import {svgForExport, svgToPng} from "./export/svg.js";
import {save, copyText} from "./export/deliver.js";
import {buildParamsForm, readParams} from "./ui/params-form.js";
import {explainHtml} from "./render/explain.js";
import {buildIterationsDoc} from "./export/iterations.js";
import {makeZip} from "./export/zip.js";

const $ = (s) => document.querySelector(s);
const store = new Store({trace: null, hover: "", status: "", busy: false});
const player = new Player(store);
const layout = new LayoutStore();
let theme, api, meta = null, lastRender = null, currentExample = null, paramValues = {};

const say = (msg, kind = "") => { const s = $("#status"); s.textContent = msg; s.className = "status " + kind; };

// ---------- рендер кроку ----------
function render() {
  const t = store.get("trace"), stage = $("#stage");
  if (!t) return;
  const step = t.steps[store.get("stepIndex")];
  const [hp, hv, he] = store.get("hover").split("|");
  const ctx = {theme, layout, stack: stage.clientWidth < 640, hover: hp ? {panel: hp, vertex: hv || null, edge: he || null} : null};
  lastRender = renderStep(step, ctx);
  stage.innerHTML = lastRender.svg;
  const svg = stage.querySelector("svg");
  svg.removeAttribute("width"); svg.removeAttribute("height");
  svg.style.maxWidth = lastRender.w + "px";
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", (step.caption.title || "") + ". " + (typeof step.caption.text === "string" ? step.caption.text : ""));
  $("#explain").innerHTML = explainHtml(step.explain) || '<p class="muted">Для цього кроку пояснення немає.</p>';
  renderPlayerBar(); renderTimeline();
}

// ---------- вибір кроків для експорту (галочки на стрічці) ----------
let sel = new Set(), selTrace = null;
function selection() {
  const t = store.get("trace"); if (!t) return sel;
  if (selTrace !== t.id) { sel = new Set(t.steps.filter(s => s.level === "frame").map(s => s.i)); selTrace = t.id; }
  return sel;
}
function renderSelCount() {
  const t = store.get("trace"); if (!t) return;
  const n = selection().size;
  $("#selcount").textContent = `Вибрано для експорту: ${n} з ${t.steps.length}`;
  $("#exportdoc").disabled = $("#exportpng").disabled = n === 0;
}

function renderPlayerBar() {
  const t = store.get("trace"); if (!t) return;
  const {v, k} = player.pos();
  const i = store.get("stepIndex"), step = t.steps[i];
  const frames = t.steps.filter(s => s.level === "frame");
  const fk = frames.filter(s => s.i <= i).length - 1;
  $("#counter").textContent = store.get("mode") === "frame"
    ? `Кадр ${k + 1} з ${v.length}`
    : `Крок ${i} з ${t.steps.length - 1}` + (step.level === "frame" ? " · кадр" : "");
  const sl = $("#slider"); sl.max = Math.max(0, v.length - 1); sl.value = Math.max(0, k);
  $("#play").textContent = store.get("playerState") === "Playing" ? "⏸" : "▶";
  $("#play").setAttribute("aria-label", store.get("playerState") === "Playing" ? "Пауза" : "Відтворити");
  $("#lecture").textContent = step.lecture ? "Слайд: " + step.lecture : "";
  void fk;
}

function renderTimeline() {
  const t = store.get("trace"), ol = $("#timeline");
  const vis = new Set(player.visible()), cur = store.get("stepIndex");
  if (ol.dataset.trace !== t.id || ol.dataset.view !== store.get("mode")) {
    ol.replaceChildren(...t.steps.filter(s => vis.has(s.i)).map(s => {
      const li = document.createElement("li"), b = document.createElement("button");
      const cb = Object.assign(document.createElement("input"), {type: "checkbox", className: "pick"});
      cb.dataset.i = s.i; cb.setAttribute("aria-label", `Включити в експорт: ${s.caption.title || "крок " + s.i}`);
      cb.title = "Включити в експорт";
      li.append(cb);
      b.type = "button"; b.dataset.i = s.i; b.className = s.level;
      const strong = document.createElement("strong"); strong.textContent = s.caption.title || `Крок ${s.i}`;
      const span = document.createElement("span"); span.textContent = typeof s.caption.text === "string" ? s.caption.text : s.caption.text.map(x => x.text).join("");
      b.append(strong, span); li.append(b); return li;
    }));
    ol.dataset.trace = t.id; ol.dataset.view = store.get("mode");
  }
  const S = selection();
  for (const c of ol.querySelectorAll("input.pick")) c.checked = S.has(+c.dataset.i);
  renderSelCount();
  for (const b of ol.querySelectorAll("button")) {
    const on = +b.dataset.i === cur; b.classList.toggle("on", on);
    if (on) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
  }
  const on = ol.querySelector("button.on");
  if (on) { const r = on.getBoundingClientRect(), R = ol.getBoundingClientRect(); if (r.top < R.top || r.bottom > R.bottom) ol.scrollTop += r.top - R.top - 40; }
}

function renderResult() {
  const t = store.get("trace");
  $("#result").textContent = t && t.result ? resultText(t) : "";
}

function resultText(t) {
  const r = t.result; if (!r) return "";
  const el = {set textContent(v) { this.v = v; }, v: ""};
  const cell = (x) => x === "inf" ? "∞" : x === null || x === undefined ? "—" : String(x).replace("-", "−");
  if (r.negative_cycle) {
    el.textContent = "Граф має цикл від'ємної ваги" + (r.cycle ? ": " + r.cycle.join("→") : "") + " — найкоротших шляхів не існує.";
  } else if (r.matrix) {
    const m = r.matrix;
    el.textContent = "Матриця відстаней: " + m.rows.map((name, i) => `${name}: (${m.cells[i].map(cell).join(", ")})`).join("; ") + "." +
      (r.h ? " h: " + Object.entries(r.h).map(([v, x]) => `${v}=${cell(x)}`).join(", ") + "." : "");
  } else if (r.dist) {
    const parts = Object.entries(r.dist).map(([v, d]) => `${v}=${d === "inf" ? "∞" : d}`);
    const paths = r.paths ? Object.entries(r.paths).filter(([v]) => v !== r.source).map(([v, p]) => `${v}: ${p.join("→")}`) : [];
    el.textContent = `Відстані від ${r.source}: ${parts.join(", ")}.` + (paths.length ? ` Шляхи: ${paths.join("; ")}.` : "");
  } else if (r.max_flow !== undefined) {
    el.textContent = `Максимальний потік = ${r.max_flow}.` + (r.flows ? " Потоки: " + Object.entries(r.flows).map(([k, f]) => `${k.replace(">", "→")} ${f}`).join(", ") + "." : "");
  } else if (r.width !== undefined && typeof r.width !== "object") {
    el.textContent = `Ширина найширшого шляху = ${r.width ?? "—"}.`;
  } else el.textContent = JSON.stringify(r);
  return el.v;
}

store.on(["trace", "stepIndex", "hover", "mode"], render);
store.on(["playerState"], renderPlayerBar);
store.on(["trace"], renderResult);
layout.on(render);
let narrow = null;
new ResizeObserver(() => { const n = $("#stage").clientWidth < 640; if (n !== narrow) { narrow = n; render(); } }).observe($("#stage"));

// ---------- перетягування вершин (спільна розкладка) ----------
let drag = null;
$("#stage").addEventListener("pointerdown", (ev) => {
  const g = ev.target.closest("[data-vertex]"); if (!g || !lastRender) return;
  const box = lastRender.boxes.find(b => b.panel === g.dataset.panel); if (!box) return;
  drag = {id: g.dataset.vertex, group: g.dataset.layout, box};
  ev.preventDefault();
});
window.addEventListener("pointermove", (ev) => {
  if (!drag) return;
  const svg = $("#stage svg"); if (!svg) return;
  const pt = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(svg.getScreenCTM().inverse());
  layout.set(drag.group, drag.id, RENDERERS.graph.toLayout(pt.x, pt.y, drag.box.x, drag.box.y));
});
window.addEventListener("pointerup", () => { if (drag) { drag = null; layout.save(); } });

// наведення на елемент списку з ref → підсвітка вершини
$("#stage").addEventListener("pointerover", (ev) => {
  if (drag) return;
  const r = ev.target.closest("[data-ref-panel]");
  const key = r ? `${r.dataset.refPanel}|${r.dataset.refVertex || ""}|${r.dataset.refEdge || ""}` : "";
  store.set({hover: key});
});
$("#stage").addEventListener("pointerleave", () => store.set({hover: ""}));

// ---------- керування плеєром ----------
$("#first").onclick = () => player.first();
$("#prev").onclick = () => player.prev();
$("#play").onclick = () => player.toggle();
$("#next").onclick = () => player.next();
$("#last").onclick = () => player.last();
$("#slider").oninput = (e) => { const v = player.visible(); player.goto(v[+e.target.value]); };
for (const b of document.querySelectorAll("[data-mode]")) b.onclick = () => player.setMode(b.dataset.mode);
store.on(["mode"], (s) => { for (const b of document.querySelectorAll("[data-mode]")) b.setAttribute("aria-pressed", String(b.dataset.mode === s.mode)); });
$("#timeline").addEventListener("change", (e) => {
  const c = e.target.closest("input.pick"); if (!c) return;
  const S = selection(); c.checked ? S.add(+c.dataset.i) : S.delete(+c.dataset.i); renderSelCount();
});
function selectSteps(pred) {
  const t = store.get("trace"); if (!t) return;
  selection(); sel = new Set(t.steps.filter(pred).map(s => s.i)); renderTimeline();
}
$("#selframes").onclick = () => selectSteps(s => s.level === "frame");
$("#selall").onclick = () => selectSteps(() => true);
$("#selnone").onclick = () => selectSteps(() => false);
$("#timeline").onclick = (e) => { const b = e.target.closest("button[data-i]"); if (b) { if (!player.visible().includes(+b.dataset.i)) return; player.goto(+b.dataset.i); } };
document.addEventListener("keydown", (e) => {
  if (e.target.closest?.("input:not([type=checkbox]), textarea, select") || e.altKey || e.ctrlKey || e.metaKey) return;
  const act = {ArrowRight: () => player.next(), ArrowLeft: () => player.prev(), Home: () => player.first(), End: () => player.last(), " ": () => player.toggle()}[e.key];
  if (act && store.get("trace")) { e.preventDefault(); act(); }
});

// ---------- ввід, параметри, запуск ----------
const algo = () => meta.algorithms.find(a => a.id === $("#algo").value);
const directedValue = () => ({auto: null, "0": false, "1": true})[$("#directed").value];
let vertices = [];

async function parseInput() {
  try {
    const r = await api.call("parse", {text: $("#text").value, format: $("#format").value, directed: directedValue()});
    vertices = r.graph.vertices;
    const kind = r.graph.directed ? "орієнтований" : "неорієнтований";
    $("#inputinfo").textContent = `${({matrix_compact: "Матриця методички", matrix: "Матриця", labeled: "Матриця з підписами" + (r.input.variant ? " (" + r.input.variant + ")" : "")})[r.input.origin.format] || "Список ребер"}: ${vertices.length} вершин, ${r.graph.edges.length} ребер, ${kind}.`;
    $("#warnings").textContent = r.warnings.join("\n");
    $("#inputinfo").classList.remove("bad");
    paramValues = {...paramValues, ...readParams($("#params"))};
    buildParamsForm($("#params"), algo(), vertices, paramValues);
    return true;
  } catch (e) {
    $("#inputinfo").textContent = "Помилка вводу: " + e.message; $("#inputinfo").classList.add("bad");
    vertices = []; return false;
  }
}

async function runAlgo() {
  if (!(await parseInput())) return;
  paramValues = readParams($("#params"));
  player.loading(); say("Будую трасу…");
  try {
    const r = await api.call("run", {algo: algo().id, text: $("#text").value, format: $("#format").value, directed: directedValue(), params: paramValues});
    const t = r.trace; t.id = String(Date.now());
    layout.load(t.input, currentExample && currentExample.positions, currentExample && currentExample.layouts);
    layout.place(t);
    player.load(t);
    if (store.get("mode") === "frame") player.first();
    say(`${t.algorithm.title}: ${t.steps.length} кроків, ${t.steps.filter(s => s.level === "frame").length} кадрів.` + (t.warnings.length ? " Попередження: " + t.warnings.join("; ") : ""), "ok");
  } catch (e) { player.failed(); say("Не вдалося: " + e.message, "bad"); }
}

function loadExample(key) {
  const ex = meta.examples[key]; currentExample = ex;
  $("#text").value = ex.text; $("#format").value = ex.format;
  $("#directed").value = ex.directed === null ? "auto" : ex.directed ? "1" : "0";
  paramValues = {...(ex.params[$("#algo").value] || {})};
  for (const b of document.querySelectorAll("#examples button")) b.setAttribute("aria-pressed", b.dataset.ex === key);
  return runAlgo();
}

let parseTimer = null;
$("#text").addEventListener("input", () => { currentExample = null; for (const b of document.querySelectorAll("#examples button")) b.setAttribute("aria-pressed", "false"); clearTimeout(parseTimer); parseTimer = setTimeout(parseInput, 350); });
for (const id of ["#format", "#directed"]) $(id).addEventListener("change", parseInput);
// інший алгоритм: якщо ввід — приклад з лекції, береться еталонний приклад цього алгоритму
$("#algo").addEventListener("change", () => {
  paramValues = {};
  const a = algo();
  if (currentExample && a.example && meta.examples[a.example]) { loadExample(a.example); return; }
  if (currentExample) paramValues = {...((currentExample.params || {})[a.id] || {})};
  parseInput();
});
$("#run").onclick = runAlgo;
$("#retry").onclick = () => location.reload();
$("#resetlayout").onclick = () => { const t = store.get("trace"); if (t) { layout.reset(t.input); layout.place(t); layout.emit(); } };

// ---------- експорт ----------
const baseName = () => { const t = store.get("trace"); return `smgn-${t.algorithm.id}-krok-${store.get("stepIndex")}`; };
async function doSave(name, data) {
  try { await save(name, data); say(`Завантажено: ${name}`, "ok"); return true; }
  catch (e) { say("Не вдалося зберегти: " + e.message, "bad"); return false; }
}
$("#savesvg").onclick = () => lastRender && doSave(baseName() + ".svg", svgForExport(lastRender.svg));
$("#savepng").onclick = async () => { if (!lastRender) return; try { doSave(baseName() + ".png", await svgToPng(svgForExport(lastRender.svg), lastRender.w, lastRender.h)); } catch (e) { say(e.message, "bad"); } };
$("#savejson").onclick = () => { const t = store.get("trace"); if (t) { const {id, ...rest} = t; void id; doSave(`smgn-${t.algorithm.id}-trace.json`, JSON.stringify(rest)); } };
// ---------- експорт ітерацій: документ для друку / PDF і PNG вибраних кроків ----------
function exportCtx() { return {theme, layout, stack: false, hover: null}; }
const picked = () => { const t = store.get("trace"); return t ? [...selection()].filter(i => i < t.steps.length).sort((a, b) => a - b) : []; };
let lastDoc = "";
$("#exportdoc").onclick = async () => {
  const t = store.get("trace"), idx = picked(); if (!t || !idx.length) return;
  const ctx = exportCtx();
  lastDoc = buildIterationsDoc({trace: t, indices: idx, svgOf: (s, o) => renderStep(s, ctx, o).svg,
    algoMeta: meta && meta.algorithms.find(a => a.id === t.algorithm.id), resultText: resultText(t)});
  const name = `smgn-${t.algorithm.id}-iteracii.html`;
  if (await doSave(name, new Blob([lastDoc], {type: "text/html;charset=utf-8"})))
    say(`Завантажено: ${name}. Відкрийте файл у браузері й натисніть «Друк / зберегти як PDF».`, "ok");
};
$("#exportpng").onclick = async () => {
  const t = store.get("trace"), idx = picked(); if (!t || !idx.length) return;
  const ctx = exportCtx(), files = [], pad = String(t.steps.length - 1).length;
  try {
    for (const [n, i] of idx.entries()) {
      say(`PNG: ${n + 1} з ${idx.length}…`);
      const r = renderStep(t.steps[i], ctx);
      const blob = await svgToPng(svgForExport(r.svg), r.w, r.h);
      files.push({name: `krok-${String(i).padStart(pad, "0")}.png`, data: new Uint8Array(await blob.arrayBuffer())});
    }
  } catch (e) { say("PNG не створено: " + e.message, "bad"); return; }
  if (files.length === 1) return doSave(`smgn-${t.algorithm.id}-${files[0].name}`, new Blob([files[0].data], {type: "image/png"}));
  doSave(`smgn-${t.algorithm.id}-png.zip`, makeZip(files));
};
$("#copysvg").onclick = async () => { if (!lastRender) return; try { await copyText(svgForExport(lastRender.svg)); say("SVG скопійовано в буфер обміну.", "ok"); } catch { say("Буфер обміну недоступний.", "bad"); } };
$("#openjson").onchange = async (e) => {
  const f = e.target.files[0]; if (!f) return;
  try {
    const t = JSON.parse(await f.text());
    if (t.format !== "smgn-trace" || !Array.isArray(t.steps)) throw new Error("це не файл траси smgn-trace");
    t.id = String(Date.now()); currentExample = null;
    layout.load(t.input, null); layout.place(t); player.load(t); say(`Відкрито трасу: ${t.algorithm.title}, ${t.steps.length} кроків.`, "ok");
  } catch (err) { say("Не вдалося відкрити: " + err.message, "bad"); }
  e.target.value = "";
};

// ---------- старт ----------
(async function start() {
  const base = new URL("../", import.meta.url).href;
  theme = new Theme(await (await fetch(base + "app/theme/lecture.json")).json());
  api = new PyClient(new URL("./bridge/", import.meta.url), (p) => { $("#loadmsg").textContent = p.detail; });
  const t0 = performance.now();
  try {
    meta = await api.start(base + "py/");
  } catch (e) {
    $("#loading").classList.add("bad");
    $("#loading .spin").hidden = true;
    $("#loadmsg").textContent = "Python не запустився. " + e.message;
    $("#engine").textContent = "Python не запустився";
    $("#retry").hidden = false;
    return;
  }
  $("#engine").textContent = `Python ${meta.python} · Pyodide ${meta.pyodide.version} (локально, ${meta.pyodide.where}) · ${((performance.now() - t0) / 1000).toFixed(1)} с`;
  $("#run").disabled = false;
  $("#algo").replaceChildren(...meta.algorithms.map(a => Object.assign(document.createElement("option"), {value: a.id, textContent: `${a.spec}. ${a.title}`})));
  $("#examples").replaceChildren(...Object.entries(meta.examples).map(([k, ex]) => {
    const b = Object.assign(document.createElement("button"), {type: "button", textContent: ex.title, className: "chip", onclick: () => loadExample(k)});
    b.dataset.ex = k; b.setAttribute("aria-pressed", "false"); return b;
  }));
  $("#loading").hidden = true;
  document.body.classList.add("ready");
  await loadExample("G5");
})();
